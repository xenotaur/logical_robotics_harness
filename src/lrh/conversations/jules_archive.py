"""Ingest Jules session-export zips into the durable private session archive.

Jules export zip format (reverse-engineered 2026-12-21 from seven sample
exports; no official format documentation exists):

* The file is named ``jules_session_<id>.zip``; ``<id>`` is a decimal Jules
  session id (17-20 digits in the samples). The filename is the **only**
  place the session id appears.
* The zip is a *snapshot of the files the session changed*, not a transcript.
  Members are repo-relative paths (``src/...``, ``tests/...``,
  ``.github/workflows/...``, ``project/...``) and Jules' own notebook files
  (``.jules/bolt.md``, ``.jules/sentinel.md``). Directory entries for parent
  folders may be present and carry no content. Sampled zips held 1-4 file
  members.
* Members are stored (compression method 0), the zip carries no archive
  comment, and there is no manifest, session metadata, prompt, conversation
  turn or timestamp file. The only time information is each member's zip
  modification time, which is the session's export time.
* One zip holds exactly one session (no multi-session bundles were seen).

Consequences for this pipeline: the archive entry is a *snapshot store*. The
original zip is kept byte-for-byte (never extracted, so hostile member names
cannot escape the archive) next to an ``attempt.json`` that records the
member listing and content hashes.

Layout under the archive root (mirrors ``CODEX_ARCHIVE_SUBDIR``)::

    <archive-root>/jules/imports/<session-id>/jules_session_<session-id>.zip
    <archive-root>/jules/imports/<session-id>/attempt.json

Re-ingestion rule: the session id keys the destination and the zip sha256 is
the dedup key. Same id and same hash is skipped; same id with a different hash
is reported as a ``conflict`` and left untouched unless ``--force`` replaces it.

``attempt.json`` follows the Family 2 "Archive Ingestion Record" contract in
``archive_ingestion.py``.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import errno
import hashlib
import json
import lzma
import os
import pathlib
import re
import shutil
import stat
import sys
import tempfile
import typing
import zipfile
import zlib

from lrh import prompt_workflow_sessions
from lrh.conversations import archive_ingestion

try:
    from compression import zstd  # Python 3.14+
except ImportError:
    zstd = None

ATTEMPT_KIND = archive_ingestion.KIND_JULES_ATTEMPT
JULES_ARCHIVE_SUBDIR = "jules"
IMPORTS_SUBDIR = "imports"
SOURCE_ADAPTER = "jules_session_zip"
ZIP_NAME_RE = re.compile(r"^jules_session_(\d+)\.zip$")
_HASH_CHUNK = 1024 * 1024
_ZIP_ERRORS = (
    zipfile.BadZipFile,
    NotImplementedError,
    RuntimeError,
    EOFError,
    zlib.error,
    lzma.LZMAError,
    ValueError,  # includes UnicodeDecodeError from a member name
    OSError,
    *(() if zstd is None else (zstd.ZstdError,)),
)


class JulesArchiveError(ValueError):
    """Raised when a Jules export archive operation fails."""


@dataclasses.dataclass(frozen=True)
class JulesImportResult:
    """Result of importing or classifying one Jules export zip."""

    source: pathlib.Path
    destination: pathlib.Path | None
    status: str
    details: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class _ZipInspection:
    session_id: str
    sha256: str
    size: int
    members: tuple[dict[str, typing.Any], ...]


def resolve_jules_archive_root(
    archive_root: str | pathlib.Path | None = None,
) -> pathlib.Path:
    """Resolve the Jules archive root under the shared session archive."""

    root = prompt_workflow_sessions.resolve_archive_root(archive_root)
    jules_root = root / JULES_ARCHIVE_SUBDIR
    _reject_archive_root_inside_current_git_worktree(jules_root)
    return jules_root


def import_jules_exports(
    source: pathlib.Path,
    *,
    archive_root: str | pathlib.Path | None = None,
    dry_run: bool = False,
    force: bool = False,
    imported_at: datetime.datetime | None = None,
) -> list[JulesImportResult]:
    """Import one Jules export zip, or every ``jules_session_*.zip`` in a directory."""

    path = source.expanduser()
    if not path.exists():
        raise JulesArchiveError(f"source does not exist: {path}")
    candidates = _candidates(path)
    imported_at_iso = _iso(imported_at)
    return [
        _import_one(
            candidate,
            archive_root=archive_root,
            dry_run=dry_run,
            force=force,
            imported_at_iso=imported_at_iso,
        )
        for candidate in candidates
    ]


def run_import_jules_exports_cli(
    argv: typing.Sequence[str] | None = None,
    *,
    prog: str,
) -> int:
    """Run the Jules export import CLI."""

    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Import Jules session-export zips (jules_session_<id>.zip) into "
            "the durable private session archive without printing contents."
        ),
    )
    parser.add_argument(
        "source", help="a jules_session_<id>.zip file or a directory of them"
    )
    parser.add_argument(
        "--archive-root",
        default=None,
        help=(
            "session archive root (default: $LRH_SESSION_ARCHIVE_ROOT, else "
            "~/.local/share/lrh/session-archive)"
        ),
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "replace an already-archived session whose zip content differs "
            "or cannot be checked"
        ),
    )
    args = parser.parse_args(argv)

    try:
        results = import_jules_exports(
            pathlib.Path(args.source),
            archive_root=args.archive_root,
            dry_run=args.dry_run,
            force=args.force,
        )
    except (
        OSError,
        JulesArchiveError,
        prompt_workflow_sessions.ArchiveRootResolutionError,
    ) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    counts: dict[str, int] = {}
    for result in results:
        if result.destination is not None:
            destination = str(result.destination)
        elif result.status in ("invalid", "error"):
            destination = "(not archived)"
        else:
            destination = "(dry-run)"
        detail_text = f" ({'; '.join(result.details)})" if result.details else ""
        print(f"{result.status}: {result.source} -> {destination}{detail_text}")
        counts[result.status] = counts.get(result.status, 0) + 1
    summary = ", ".join(f"{status}={counts[status]}" for status in sorted(counts))
    print(f"import summary: {summary or 'none'}")
    # invalid, error and conflict mean something was not archived.
    return 1 if any(counts.get(k) for k in ("invalid", "error", "conflict")) else 0


def _candidates(path: pathlib.Path) -> list[pathlib.Path]:
    if path.is_dir():
        return sorted(
            child
            for child in path.iterdir()
            if ZIP_NAME_RE.match(child.name) and _may_be_file(child)
        )
    return [path]


def _may_be_file(path: pathlib.Path) -> bool:
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except OSError as error:
        # Skip only a name that leads nowhere. Anything else is passed on so
        # inspection reports it instead of dropping it silently.
        return error.errno not in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP)


def _import_one(
    source: pathlib.Path,
    *,
    archive_root: str | pathlib.Path | None,
    dry_run: bool,
    force: bool,
    imported_at_iso: str,
) -> JulesImportResult:
    try:
        inspection = _inspect_zip(source)
    except (JulesArchiveError, OSError) as error:
        # An unreadable source must not stop the rest of a directory import.
        return JulesImportResult(source, None, "invalid", (str(error),))
    try:
        return _archive_inspected(
            source,
            inspection,
            archive_root=archive_root,
            dry_run=dry_run,
            force=force,
            imported_at_iso=imported_at_iso,
        )
    except OSError as error:
        return JulesImportResult(source, None, "error", (str(error),))


def _archive_inspected(
    source: pathlib.Path,
    inspection: _ZipInspection,
    *,
    archive_root: str | pathlib.Path | None,
    dry_run: bool,
    force: bool,
    imported_at_iso: str,
) -> JulesImportResult:

    jules_root = resolve_jules_archive_root(archive_root)
    dest = jules_root / IMPORTS_SUBDIR / inspection.session_id
    attempt_path = dest / "attempt.json"
    existing_dir = dest.exists()
    replacing = False
    repairing = False
    if existing_dir:
        existing = _existing_hash(attempt_path)
        archived_zip_ok = _sha256_or_none(dest / source.name) == inspection.sha256
        if existing == inspection.sha256 and archived_zip_ok:
            return JulesImportResult(
                source,
                None if dry_run else dest,
                "skipped_existing",
                (f"sha256 {inspection.sha256[:12]} already archived",),
            )
        unverifiable = existing is None and _exists_but_unreadable(dest / source.name)
        if unverifiable or (
            existing is None
            and _intact_different_zip(dest / source.name, inspection.sha256)
        ):
            # attempt.json is unreadable and the archived zip is either intact
            # and different, or unreadable too: never overwrite without --force.
            if not force:
                reason = (
                    "archived zip and record cannot be read"
                    if unverifiable
                    else "session already archived with different content"
                )
                return JulesImportResult(
                    source,
                    None if dry_run else dest,
                    "conflict",
                    (f"{reason}; use --force",),
                )
            replacing = True
        elif existing is None or existing == inspection.sha256:
            # No readable attempt.json, or the archived zip is missing or
            # damaged although its record survives: repair from the source.
            repairing = True
        elif not force:
            return JulesImportResult(
                source,
                None if dry_run else dest,
                "conflict",
                ("session already archived with different content; use --force",),
            )
        else:
            replacing = True
    status = "updated" if replacing else "imported"
    details = (f"members={len(inspection.members)}",)
    if repairing:
        details += ("repaired incomplete destination",)
    if dry_run:
        return JulesImportResult(source, None, status, details)

    parent = dest.parent
    parent.mkdir(parents=True, exist_ok=True)
    stage = pathlib.Path(tempfile.mkdtemp(dir=parent, prefix=f".{dest.name}."))
    backup: pathlib.Path | None = None
    try:
        _chmod(stage, 0o700)
        staged_zip = stage / source.name
        _copy_private(source, staged_zip)
        if _sha256_file(staged_zip) != inspection.sha256:
            raise JulesArchiveError("source changed while being archived")
        zip_path = dest / source.name
        attempt_path = dest / "attempt.json"
        _write_attempt(
            stage / "attempt.json",
            {
                "status": status,
                "operation": "import",
                "started_at": imported_at_iso,
                "updated_at": imported_at_iso,
                "attempt_key": inspection.session_id,
                "imported_at": imported_at_iso,
                "source_adapter": SOURCE_ADAPTER,
                "source_file": str(source),
                "session_id": inspection.session_id,
                "zip_sha256": inspection.sha256,
                "zip_size": inspection.size,
                "members": list(inspection.members),
                "ephemeral": False,
                "output_paths": {
                    "directory": str(dest),
                    "zip": str(zip_path),
                    "attempt_json": str(attempt_path),
                },
                "validation": {"status": status, "details": list(details)},
            },
        )
        if existing_dir:
            backup = stage.with_name(stage.name + "old")
            os.replace(dest, backup)
        os.replace(stage, dest)
    except JulesArchiveError as error:
        shutil.rmtree(stage, ignore_errors=True)
        return JulesImportResult(source, None, "error", (str(error),))
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        if backup is not None and not dest.exists():
            os.replace(backup, dest)
        raise
    if backup is not None:
        shutil.rmtree(backup, ignore_errors=True)
    return JulesImportResult(source, dest, status, details)


def _inspect_zip(source: pathlib.Path) -> _ZipInspection:
    match = ZIP_NAME_RE.match(source.name)
    if not match:
        raise JulesArchiveError(
            f"not a Jules export name (expected jules_session_<id>.zip): {source.name}"
        )
    if not source.is_file():
        raise JulesArchiveError(f"source is not a file: {source}")
    members: list[dict[str, typing.Any]] = []
    try:
        with zipfile.ZipFile(source) as archive:
            if archive.testzip() is not None:
                raise JulesArchiveError("zip failed its integrity check")
            for info in archive.infolist():
                if info.is_dir():
                    continue
                _check_member_name(info.filename)
                digest = hashlib.sha256()
                with archive.open(info) as handle:
                    for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
                        digest.update(chunk)
                members.append(
                    {
                        "name": info.filename,
                        "size": info.file_size,
                        "sha256": digest.hexdigest(),
                    }
                )
    except JulesArchiveError:
        raise  # already a ValueError; keep its own message
    except _ZIP_ERRORS as error:
        raise JulesArchiveError(f"not a readable zip: {error}") from error
    if not members:
        raise JulesArchiveError("zip contains no file members")
    return _ZipInspection(
        session_id=match.group(1),
        sha256=_sha256_file(source),
        size=source.stat().st_size,
        members=tuple(members),
    )


def _check_member_name(name: str) -> None:
    parts = pathlib.PurePosixPath(name).parts
    if name.startswith(("/", "\\")) or ".." in parts or "\\" in name:
        raise JulesArchiveError(f"unsafe member name: {name!r}")


def _existing_hash(attempt_path: pathlib.Path) -> str | None:
    try:
        payload = json.loads(attempt_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = payload.get("zip_sha256") if isinstance(payload, dict) else None
    return value if isinstance(value, str) else None


def _intact_different_zip(path: pathlib.Path, source_sha256: str) -> bool:
    """True when ``path`` is a readable Jules zip whose hash differs from the source."""

    archived = _sha256_or_none(path)
    if archived is None or archived == source_sha256:
        return False
    try:
        _inspect_zip(path)
    except (JulesArchiveError, OSError):
        return False
    return True


def _exists_but_unreadable(path: pathlib.Path) -> bool:
    """True when something is at ``path`` but its content cannot be read."""

    try:
        _sha256_file(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def _sha256_or_none(path: pathlib.Path) -> str | None:
    try:
        return _sha256_file(path)
    except OSError:
        return None


def _sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy_private(source: pathlib.Path, dest: pathlib.Path) -> None:
    shutil.copy2(source, dest)
    _chmod(dest, 0o600)


def _chmod(path: pathlib.Path, mode: int) -> None:
    try:
        path.chmod(mode)
    except OSError:
        pass


def _write_attempt(path: pathlib.Path, fields: dict[str, typing.Any]) -> None:
    payload = archive_ingestion.build_record(ATTEMPT_KIND, fields)
    content = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    tmp_fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
        _chmod(path, 0o600)
    except BaseException:
        try:
            os.remove(tmp_name)
        except FileNotFoundError:
            pass
        raise


def _reject_archive_root_inside_current_git_worktree(path: pathlib.Path) -> None:
    try:
        current = pathlib.Path.cwd().resolve(strict=False)
    except OSError:
        current = pathlib.Path.cwd().absolute()
    git_root = next(
        (c for c in (current, *current.parents) if (c / ".git").exists()), None
    )
    if git_root is None:
        return
    try:
        archive_path = path.resolve(strict=False)
    except OSError:
        archive_path = path.absolute()
    if archive_path == git_root or git_root in archive_path.parents:
        raise JulesArchiveError("archive root must be outside the current Git worktree")


def _iso(value: datetime.datetime | None = None) -> str:
    timestamp = value or datetime.datetime.now(datetime.timezone.utc)
    if timestamp.tzinfo is None:
        raise JulesArchiveError("timestamp must be timezone-aware")
    return timestamp.isoformat(timespec="seconds")

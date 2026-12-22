"""Shared read-side logic for per-file backlog entries.

Implements the parts of ``PROP-LRH-PER-FILE-BACKLOG`` that both
``lrh validate`` and ``lrh backlog list``/``search`` need, so each rule has
one implementation:

- the entry schema checks (Decision 4, checked per Decision 7);
- the ``related:`` bare check and shape classifier (Decision 4);
- the entry-file layout under ``project/backlog/{open,closed}/`` (Decision 2);
- the legacy candidate walk, pointer-stub test, and exempt marker
  (Decision 7).

Entries live in ``<project>/backlog/open/<id>.md`` and
``<project>/backlog/closed/<id>.md``. Nothing here writes files.
"""

from __future__ import annotations

import dataclasses
import datetime
import fnmatch
import os
import re
from pathlib import Path
from typing import Any

from lrh.control.parser import parse_frontmatter_mapping, split_frontmatter_and_body

BACKLOG_DIRNAME = "backlog"
OPEN_BUCKET = "open"
CLOSED_BUCKET = "closed"
BUCKETS = (OPEN_BUCKET, CLOSED_BUCKET)

STATUSES = ("open", "deferred", "promoted", "resolved", "dropped")
OPEN_BUCKET_STATUSES = frozenset({"open", "deferred"})
PRIORITIES = ("P0", "P1", "P2", "P3")

POINTER_STUB_TYPE = "backlog_pointer"
EXEMPT_FIELD = "backlog_exempt"
STUB_MAX_NONBLANK_LINES = 20
LEGACY_NAME_PATTERN = "*backlog*.md"

# Decision 4 pattern pieces. ``_SEG`` is one path segment: an optional
# leading dot, then dot-separated words, so ``.``, ``..`` and a trailing
# ``.`` are excluded.
_KEBAB = r"[a-z0-9]+(?:-[a-z0-9]+)*"
_SEG = r"\.?[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*"
_N = r"[0-9]+"

_ID_RE = re.compile(_KEBAB)
_HEX_ID_RE = re.compile(r"[0-9a-f]{7,40}")
_PR_SPACE_RE = re.compile(rf"PR #{_N}")
_ORDERED_LIST_RE = re.compile(r"[0-9]+\. ")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

# Shapes in Decision 4 order; the first whole-value match wins.
RELATED_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("url", re.compile(r"[a-z][a-z0-9+.-]*://.+")),
    ("slash_command", re.compile(rf"/{_KEBAB}(?::{_KEBAB})?")),
    ("pull_request", re.compile(rf"PR #{_N}|{_SEG}/{_SEG}#{_N}")),
    (
        "path",
        re.compile(
            rf"(?:\./{_SEG}(?:/{_SEG})*|{_SEG}(?:/{_SEG})+)(?:/|:{_N}(?:-{_N})?)?"
        ),
    ),
    ("artifact_id", re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+")),
    ("commit", re.compile(r"[0-9a-f]{7,40}")),
    ("backlog_entry", re.compile(rf"(?=[a-z0-9-]*[a-z]){_KEBAB}")),
)
UNRECOGNIZED = "unrecognized"


@dataclasses.dataclass(frozen=True)
class Finding:
    """One backlog check result, before it becomes a validation issue."""

    path: Path
    severity: str
    code: str
    message: str


@dataclasses.dataclass(frozen=True)
class EntryFile:
    """An entry file directly inside ``open/`` or ``closed/``."""

    path: Path
    bucket: str


@dataclasses.dataclass(frozen=True)
class BacklogLayout:
    entries: list[EntryFile]
    misplaced: list[Path]


@dataclasses.dataclass(frozen=True)
class LegacyFile:
    """A Decision 7 legacy candidate, read for the stub and exempt tests."""

    path: Path
    frontmatter: dict[str, Any]
    body: str
    raw: str
    stub_problem: str | None
    exempt: bool
    read_error: str | None = None

    @property
    def is_stub(self) -> bool:
        return self.stub_problem is None


# ---------------------------------------------------------------------------
# Field helpers
# ---------------------------------------------------------------------------


def is_absent(value: Any) -> bool:
    """Decision 4: ``null``, ``""`` and ``[]`` count as absent."""

    return value is None or value == "" or value == []


def is_valid_id(value: Any) -> bool:
    """Decision 3: lowercase-kebab with at least one letter."""

    return (
        isinstance(value, str)
        and _ID_RE.fullmatch(value) is not None
        and any("a" <= ch <= "z" for ch in value)
    )


def is_hex_like_id(value: str) -> bool:
    """Decision 3: 7 to 40 hex characters with no hyphen reads as a commit."""

    return _HEX_ID_RE.fullmatch(value) is not None


def parses_as_date(value: Any) -> bool:
    """A YAML date, or a string in exactly ``YYYY-MM-DD`` form that is a real
    date (``fromisoformat`` alone also accepts ``20260817`` and week dates).
    A timestamp is not a date, quoted or not: YAML loads an unquoted one as
    ``datetime``, which subclasses ``date``."""

    if isinstance(value, datetime.datetime):
        return False
    if isinstance(value, datetime.date):
        return True
    if isinstance(value, str):
        if _DATE_RE.fullmatch(value) is None:
            return False
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            return False
        return True
    return False


def expected_bucket(status: str) -> str:
    return OPEN_BUCKET if status in OPEN_BUCKET_STATUSES else CLOSED_BUCKET


# ---------------------------------------------------------------------------
# related: rule (Decision 4)
# ---------------------------------------------------------------------------


def is_bare(item: str) -> bool:
    """One reference with no note: no ``;`` and no whitespace, apart from
    the single space in ``PR #<n>``."""

    if ";" in item:
        return False
    if any(ch.isspace() for ch in item):
        return _PR_SPACE_RE.fullmatch(item) is not None
    return True


def classify_related(item: str) -> str:
    """Return the Decision 4 shape name of a ``related:`` item, or
    ``"unrecognized"`` when it is not bare or matches no shape."""

    if not is_bare(item):
        return UNRECOGNIZED
    for name, pattern in RELATED_SHAPES:
        if pattern.fullmatch(item) is not None:
            return name
    return UNRECOGNIZED


# ---------------------------------------------------------------------------
# Layout and parsing
# ---------------------------------------------------------------------------


def backlog_dir(project_dir: Path) -> Path:
    return project_dir / BACKLOG_DIRNAME


def scan_layout(project_dir: Path) -> BacklogLayout:
    """Split every ``.md`` under ``project/backlog/`` into entries (directly
    inside ``open/`` or ``closed/``) and misplaced files (anywhere else)."""

    root = backlog_dir(project_dir)
    entries: list[EntryFile] = []
    misplaced: list[Path] = []
    for path in _walk_markdown(root):
        rel = path.relative_to(root)
        if len(rel.parts) == 2 and rel.parts[0] in BUCKETS:
            entries.append(EntryFile(path=path, bucket=rel.parts[0]))
        else:
            misplaced.append(path)
    return BacklogLayout(entries=entries, misplaced=misplaced)


def parse_markdown(raw: str) -> tuple[dict[str, Any], str]:
    """Parse frontmatter and body; raise ``ValueError`` when malformed."""

    if not raw.startswith("---\n"):
        raise ValueError("markdown file must begin with YAML frontmatter")
    frontmatter_text, body = split_frontmatter_and_body(raw)
    return parse_frontmatter_mapping(frontmatter_text), body


def legacy_candidates(project_dir: Path) -> list[Path]:
    """Decision 7 candidates: ``.md`` files in the project directory, outside
    ``project/backlog/``, whose basename matches ``*backlog*.md``
    (case-sensitive) or that sit under a directory named ``backlog``.

    Walks the directory itself rather than asking git, so it behaves the
    same in a fixture directory.
    """

    candidates: list[Path] = []
    for path in _walk_markdown(project_dir, skip_top=BACKLOG_DIRNAME):
        rel_dirs = path.relative_to(project_dir).parts[:-1]
        if (
            fnmatch.fnmatchcase(path.name, LEGACY_NAME_PATTERN)
            or BACKLOG_DIRNAME in rel_dirs
        ):
            candidates.append(path)
    return candidates


def stub_problem(frontmatter: dict[str, Any], body: str) -> str | None:
    """Return why a legacy file is not a pointer stub, or ``None`` if it is.

    A stub has ``type: backlog_pointer`` and a prose-only body: at most one
    heading, which must be the first non-blank line and start with ``# ``;
    no other line starting with ``#``; no table rows or list items; and at
    most 20 non-blank lines.
    """

    if frontmatter.get("type") != POINTER_STUB_TYPE:
        return f"frontmatter lacks type: {POINTER_STUB_TYPE}"
    nonblank = [line for line in body.splitlines() if line.strip()]
    if len(nonblank) > STUB_MAX_NONBLANK_LINES:
        return (
            f"body has {len(nonblank)} non-blank lines "
            f"(a stub has at most {STUB_MAX_NONBLANK_LINES})"
        )
    for index, line in enumerate(nonblank):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            if index == 0 and line.startswith("# "):
                continue
            return (
                f"body has a heading other than a leading '# ' title: {line.strip()!r}"
            )
        if stripped.startswith("|"):
            return f"body has a table row: {line.strip()!r}"
        if stripped.startswith(("- ", "* ", "+ ")) or _ORDERED_LIST_RE.match(stripped):
            return f"body has a list item: {line.strip()!r}"
    return None


def is_exempt(frontmatter: dict[str, Any]) -> bool:
    value = frontmatter.get(EXEMPT_FIELD)
    return isinstance(value, str) and bool(value.strip())


def read_legacy(path: Path) -> LegacyFile:
    """Read a legacy candidate. Unparseable frontmatter is treated as no
    frontmatter, so the file is neither a stub nor exempt."""

    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return LegacyFile(
            path=path,
            frontmatter={},
            body="",
            raw="",
            stub_problem=f"unreadable: {exc}",
            exempt=False,
            read_error=str(exc),
        )
    try:
        frontmatter, body = parse_markdown(raw)
    except ValueError:
        frontmatter, body = {}, raw
    return LegacyFile(
        path=path,
        frontmatter=frontmatter,
        body=body,
        raw=raw,
        stub_problem=stub_problem(frontmatter, body),
        exempt=is_exempt(frontmatter),
    )


# ---------------------------------------------------------------------------
# Checks (Decision 7)
# ---------------------------------------------------------------------------


def check_entries(records: list[tuple[EntryFile, dict[str, Any]]]) -> list[Finding]:
    """Run every Decision 7 per-entry and cross-entry check on parsed entries."""

    findings: list[Finding] = []
    seen_ids: dict[str, Path] = {}
    seen_keys: dict[tuple[str, str], Path] = {}
    for entry, data in records:
        findings.extend(_check_entry(entry, data))
        entry_id = data.get("id")
        if is_valid_id(entry_id):
            if entry_id in seen_ids:
                findings.append(
                    Finding(
                        entry.path,
                        "error",
                        "BACKLOG_DUPLICATE_ID",
                        f"backlog id '{entry_id}' is also used by "
                        f"{seen_ids[entry_id].name} in "
                        f"{seen_ids[entry_id].parent.name}/",
                    )
                )
            else:
                seen_ids[entry_id] = entry.path
        kind, subject = data.get("kind"), data.get("subject")
        status = data.get("status")
        if (
            isinstance(status, str)
            and status in OPEN_BUCKET_STATUSES
            and not is_absent(kind)
            and not is_absent(subject)
        ):
            key = (str(kind), str(subject))
            if key in seen_keys:
                findings.append(
                    Finding(
                        entry.path,
                        "error",
                        "BACKLOG_DUPLICATE_KIND_SUBJECT",
                        f"(kind, subject) ('{key[0]}', '{key[1]}') is already "
                        f"used by open or deferred entry {seen_keys[key].name}",
                    )
                )
            else:
                seen_keys[key] = entry.path
    return findings


def check_misplaced(paths: list[Path]) -> list[Finding]:
    return [
        Finding(
            path,
            "warning",
            "BACKLOG_MISPLACED_FILE",
            "file under backlog/ is not directly inside open/ or closed/, "
            "so it gets no backlog checks",
        )
        for path in paths
    ]


def check_stray_legacy(project_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in legacy_candidates(project_dir):
        legacy = read_legacy(path)
        if legacy.exempt or legacy.is_stub:
            continue
        findings.append(
            Finding(
                path,
                "warning",
                "BACKLOG_STRAY_LEGACY_FILE",
                "legacy backlog file outside backlog/ "
                f"({legacy.stub_problem}); move its entries into "
                "backlog/open/ or backlog/closed/, reduce it to a "
                f"type: {POINTER_STUB_TYPE} stub, or mark it "
                f'{EXEMPT_FIELD}: "<reason>"',
            )
        )
    return findings


def _check_entry(entry: EntryFile, data: dict[str, Any]) -> list[Finding]:
    path = entry.path
    out: list[Finding] = []

    def add(severity: str, code: str, message: str) -> None:
        out.append(Finding(path, severity, code, message))

    entry_id = data.get("id")
    if is_absent(entry_id):
        add("error", "BACKLOG_ID_MISSING", "missing required field 'id'")
    elif not is_valid_id(entry_id):
        add(
            "error",
            "BACKLOG_ID_INVALID",
            f"id {entry_id!r} must be lowercase-kebab with at least one letter",
        )
    else:
        if entry_id != path.stem:
            add(
                "error",
                "BACKLOG_ID_FILENAME_MISMATCH",
                f"id '{entry_id}' does not match filename stem '{path.stem}'",
            )
        if is_hex_like_id(entry_id):
            add(
                "warning",
                "BACKLOG_ID_HEX_LIKE",
                f"id '{entry_id}' is all hexadecimal, so a related: reference "
                "to it reads as a commit; add a hyphen or a non-hex letter",
            )

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        add("error", "BACKLOG_TITLE_MISSING", "title must be a non-empty string")

    status = data.get("status")
    status_valid = isinstance(status, str) and status in STATUSES
    if not status_valid:
        add(
            "error",
            "BACKLOG_STATUS_INVALID",
            f"status {status!r} must be one of: {', '.join(STATUSES)}",
        )

    noted = data.get("noted")
    if is_absent(noted):
        add("error", "BACKLOG_NOTED_INVALID", "missing required field 'noted'")
    elif not parses_as_date(noted):
        add(
            "error",
            "BACKLOG_NOTED_INVALID",
            f"noted {noted!r} must be an ISO date (YYYY-MM-DD)",
        )

    if status == "promoted" and is_absent(data.get("promoted_to")):
        add(
            "error",
            "BACKLOG_PROMOTED_TO_MISSING",
            "status is promoted but promoted_to is not set",
        )
    if status == "deferred" and is_absent(data.get("revisit_when")):
        add(
            "error",
            "BACKLOG_REVISIT_WHEN_MISSING",
            "status is deferred but revisit_when is empty; name the trigger",
        )

    closed = data.get("closed")
    if not is_absent(closed) and not parses_as_date(closed):
        add(
            "error",
            "BACKLOG_CLOSED_INVALID",
            f"closed {closed!r} must be an ISO date (YYYY-MM-DD)",
        )

    if status_valid and expected_bucket(status) != entry.bucket:
        add(
            "warning",
            "BACKLOG_STATUS_BUCKET_MISMATCH",
            f"status '{status}' belongs in {expected_bucket(status)}/, "
            f"not {entry.bucket}/",
        )
    if entry.bucket == CLOSED_BUCKET and is_absent(closed):
        add(
            "warning",
            "BACKLOG_CLOSED_DATE_MISSING",
            "entry in closed/ has no closed date",
        )

    priority = data.get("priority")
    if not is_absent(priority) and priority not in PRIORITIES:
        add(
            "warning",
            "BACKLOG_PRIORITY_INVALID",
            f"priority {priority!r} is not one of {', '.join(PRIORITIES)}, so "
            "lrh backlog list --priority will not select it",
        )

    out.extend(_check_related(path, data.get("related")))
    return out


def _check_related(path: Path, related: Any) -> list[Finding]:
    if is_absent(related):
        return []
    if not isinstance(related, list):
        return [
            Finding(
                path,
                "warning",
                "BACKLOG_RELATED_NOT_LIST",
                "related must be a list of quoted references",
            )
        ]
    out: list[Finding] = []
    for item in related:
        if not isinstance(item, str):
            out.append(
                Finding(
                    path,
                    "warning",
                    "BACKLOG_RELATED_NOT_STRING",
                    f"related item {item!r} loaded as {type(item).__name__}, "
                    "not a string; quote it",
                )
            )
        elif not is_bare(item):
            out.append(
                Finding(
                    path,
                    "warning",
                    "BACKLOG_RELATED_NOT_BARE",
                    f"related item {item!r} is not one bare reference; "
                    "split it and move any note into the body",
                )
            )
        elif classify_related(item) == UNRECOGNIZED:
            out.append(
                Finding(
                    path,
                    "warning",
                    "BACKLOG_RELATED_UNRECOGNIZED",
                    f"related item {item!r} matches no reference shape",
                )
            )
    return out


def _walk_markdown(root: Path, skip_top: str | None = None) -> list[Path]:
    """Sorted ``.md`` files under ``root``; symlinks are not followed."""

    if not root.is_dir():
        return []
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        if skip_top is not None and current == root:
            dirnames[:] = [name for name in dirnames if name != skip_top]
        dirnames.sort()
        for name in sorted(filenames):
            path = current / name
            if name.endswith(".md") and not path.is_symlink() and path.is_file():
                found.append(path)
    return sorted(found)

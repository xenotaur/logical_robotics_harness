"""Session steward store, run records, leases, and shared-table appends.

The steward store lives at ``<archive-root>/claude/triage/`` (see
``PROP-LRH-SESSION-STEWARD`` Decision 6). This module owns everything about
it that is deterministic, so the steward skills never hand-edit it:

- ``init_store`` creates the layout, or adopts an existing store without
  changing any file already in it.
- Run records (``runs/<run-id>.md``) carry CLI-owned YAML frontmatter and a
  renewable lease (``heartbeat_at``). A run whose heartbeat is older than the
  stale threshold no longer owns sessions.
- ``resolve_owner`` applies the specificity rule (Decision 5): a single
  session beats a folder, a folder beats a repository, a repository beats the
  machine. A deeper folder beats a shallower one. Equal specificity is a
  conflict, and then no run owns the target.
- ``inbox_add`` and ``log_append`` append run-tagged rows to the shared
  ``inbox.md`` and the append-only ``session-close-log.md``, preserving the
  existing table shapes (adopt, don't migrate).

Every write goes through :func:`lrh.atomic_write.atomic_write`. Writes that
read-modify-write shared state also hold an advisory lock on
``.steward.lock`` in the store, where the platform supports one.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime
import json
import os
import pathlib
import re
import secrets
import typing

import yaml

from lrh import atomic_write

STORE_SUBPATH = ("claude", "triage")
STORE_DIRS = ("runs", "snapshots", "digests", "rescued")
INBOX_NAME = "inbox.md"
CLOSE_LOG_NAME = "session-close-log.md"
LOCK_NAME = ".steward.lock"
DEFAULT_STALE_HOURS = 24.0

# Higher is more specific. Folder ties are broken by path depth.
SCOPE_SPECIFICITY = {"session": 4, "folder": 3, "repository": 2, "machine": 1}
SCOPE_KINDS = tuple(SCOPE_SPECIFICITY)

RUN_STATUSES = ("active", "closed")
HANDOFF_HEADING = "## Handoff"
_OPEN_HANDOFF_PLACEHOLDER = "_Open run; `lrh steward handover` writes this section._"

_NEXT_ID_RE = re.compile(
    r"^(?P<prefix>next_id:\s*['\"]?INBOX-)(?P<num>\d+)(?P<suffix>['\"]?[ \t]*)\r?$",
    re.MULTILINE,
)
_FRONTMATTER_CLOSE_RE = re.compile(r"\n---\r?\n")
_SEPARATOR_RE = re.compile(r"^\s*\|(\s*:?-+:?\s*\|)+\s*$")
_CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")
_RUN_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{4,}$")

_INBOX_TEMPLATE = """\
---
kind: steward-inbox
started: {date}
authority: non-authoritative private work inbox; not the LRH backlog
next_id: INBOX-001
---

# Steward inbox

Work turned up by session triage that isn't tracked anywhere else yet.
Allocate IDs with `lrh steward inbox add`; never reuse one.

## Open and routed

| ID | Status | Destination | Item and evidence | Source | Where | Run |
|---|---|---|---|---|---|---|
"""

_CLOSE_LOG_TEMPLATE = """\
---
kind: session-close-log
started: {date}
authority: non-authoritative private log; append-only
---

# Session close log

One row per closed session. Append with `lrh steward log append`; never edit
or delete earlier rows.

## Closed sessions

| Date | Session (title / id) | Verdict source | Inbox items | Export \
| Worktree removed | Archived | Run |
|---|---|---|---|---|---|---|---|
"""


class StewardError(Exception):
    """A steward store operation failed; the message is user-facing."""


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _format_ts(value: datetime.datetime) -> str:
    return value.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(value: object, *, field: str, source: pathlib.Path) -> datetime.datetime:
    if isinstance(value, datetime.datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as err:
            raise StewardError(
                f"{source}: {field} is not a timestamp: {value!r}"
            ) from err
    else:
        raise StewardError(f"{source}: {field} is missing or not a timestamp")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed


# ---------------------------------------------------------------------------
# Store layout and init
# ---------------------------------------------------------------------------


def store_path(archive_root: pathlib.Path) -> pathlib.Path:
    return archive_root.joinpath(*STORE_SUBPATH)


@dataclasses.dataclass(frozen=True)
class InitResult:
    store: pathlib.Path
    created: tuple[str, ...]
    adopted: tuple[str, ...]
    other: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "store": str(self.store),
            "created": list(self.created),
            "adopted": list(self.adopted),
            "other": list(self.other),
        }


def init_store(archive_root: pathlib.Path, *, now: datetime.datetime) -> InitResult:
    """Create missing store pieces; never touch a file that already exists.

    Directory creation tolerates a concurrent ``init``. The file checks and
    template writes hold the store lock, the same one the append commands
    hold, so a slower ``init`` can't replace a file another writer has
    already created and filled.
    """

    store = store_path(archive_root)
    created: list[str] = []
    adopted: list[str] = []
    if _make_dir(store, parents=True):
        created.append(".")
    for name in STORE_DIRS:
        if _make_dir(store / name, parents=False):
            created.append(f"{name}/")
        else:
            adopted.append(f"{name}/")
    date = now.astimezone(datetime.timezone.utc).date().isoformat()
    with _store_lock(store):
        for name, template in (
            (INBOX_NAME, _INBOX_TEMPLATE),
            (CLOSE_LOG_NAME, _CLOSE_LOG_TEMPLATE),
        ):
            path = store / name
            if path.exists():
                adopted.append(name)
            else:
                atomic_write.atomic_write(path, template.format(date=date))
                created.append(name)
        known = set(STORE_DIRS) | {INBOX_NAME, CLOSE_LOG_NAME, LOCK_NAME}
        other = sorted(
            entry.name + ("/" if entry.is_dir() else "")
            for entry in store.iterdir()
            if entry.name not in known
        )
    return InitResult(
        store=store,
        created=tuple(created),
        adopted=tuple(adopted),
        other=tuple(other),
    )


def _make_dir(path: pathlib.Path, *, parents: bool) -> bool:
    """Create ``path``; return ``False`` if a directory was already there."""

    try:
        path.mkdir(parents=parents)
    except FileExistsError:
        if not path.is_dir():
            raise StewardError(f"expected a directory, found a file: {path}") from None
        return False
    return True


def _require_store(archive_root: pathlib.Path) -> pathlib.Path:
    store = store_path(archive_root)
    if not (store / "runs").is_dir():
        raise StewardError(
            f"no steward store at {store} (run `lrh steward init` first)"
        )
    return store


@contextlib.contextmanager
def _store_lock(store: pathlib.Path) -> typing.Iterator[None]:
    """Advisory exclusive lock for read-modify-write operations (POSIX only)."""

    try:
        import fcntl
    except ImportError:  # pragma: no cover - non-POSIX platforms
        yield
        return
    with open(store / LOCK_NAME, "a", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


# ---------------------------------------------------------------------------
# Scope
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class ScopeEntry:
    kind: str
    value: str

    def to_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "value": self.value}

    def label(self) -> str:
        return f"{self.kind}:{self.value}"


def _normalize_folder(value: str) -> str:
    return os.path.normpath(os.path.abspath(os.path.expanduser(value)))


def make_scope(kind: str, value: str) -> ScopeEntry:
    if kind not in SCOPE_SPECIFICITY:
        raise StewardError(
            f"unknown scope kind {kind!r} (expected one of: {', '.join(SCOPE_KINDS)})"
        )
    value = value.strip()
    if not value:
        raise StewardError(f"scope {kind!r} needs a value")
    if kind == "folder":
        value = _normalize_folder(value)
    return ScopeEntry(kind=kind, value=value)


def parse_scope(text: str) -> ScopeEntry:
    """Parse ``kind:value`` (only the first colon separates)."""

    kind, sep, value = text.partition(":")
    if not sep:
        raise StewardError(f"scope must be kind:value, got {text!r}")
    return make_scope(kind.strip(), value)


@dataclasses.dataclass(frozen=True)
class Target:
    """What a status query asks about: a session, its folder, its repository."""

    session: str | None = None
    folder: str | None = None
    repository: str | None = None

    def is_empty(self) -> bool:
        return not (self.session or self.folder or self.repository)

    def to_dict(self) -> dict[str, str | None]:
        return {
            "session": self.session,
            "folder": self.folder,
            "repository": self.repository,
        }


def make_target(
    *, session: str | None, folder: str | None, repository: str | None
) -> Target:
    return Target(
        session=session or None,
        folder=_normalize_folder(folder) if folder else None,
        repository=repository or None,
    )


def _entry_rank(entry: ScopeEntry, target: Target) -> tuple[int, int] | None:
    """Specificity of ``entry`` for ``target``, or ``None`` if it doesn't match."""

    if entry.kind == "session":
        matched = target.session is not None and target.session == entry.value
    elif entry.kind == "folder":
        matched = target.folder is not None and (
            target.folder == entry.value
            or target.folder.startswith(entry.value.rstrip(os.sep) + os.sep)
        )
    elif entry.kind == "repository":
        matched = target.repository is not None and target.repository == entry.value
    else:  # machine: covers every session on this machine
        matched = True
    if not matched:
        return None
    depth = len(pathlib.PurePath(entry.value).parts) if entry.kind == "folder" else 0
    return (SCOPE_SPECIFICITY[entry.kind], depth)


# ---------------------------------------------------------------------------
# Run records
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class RunRecord:
    run_id: str
    steward_session: str
    scope: tuple[ScopeEntry, ...]
    status: str
    started_at: datetime.datetime
    heartbeat_at: datetime.datetime
    closed_at: datetime.datetime | None
    predecessor: str | None
    successor: str | None
    body: str
    path: pathlib.Path

    def state(self, *, now: datetime.datetime, stale_hours: float) -> str:
        """``closed``, ``stale`` (lease expired) or ``active``."""

        if self.status == "closed":
            return "closed"
        if now - self.heartbeat_at > datetime.timedelta(hours=stale_hours):
            return "stale"
        return "active"

    def frontmatter(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "steward_session": self.steward_session,
            "scope": [entry.to_dict() for entry in self.scope],
            "status": self.status,
            "started_at": _format_ts(self.started_at),
            "heartbeat_at": _format_ts(self.heartbeat_at),
            "closed_at": _format_ts(self.closed_at) if self.closed_at else None,
            "predecessor": self.predecessor,
            "successor": self.successor,
        }

    def to_dict(self, *, now: datetime.datetime, stale_hours: float) -> dict:
        data = self.frontmatter()
        data["state"] = self.state(now=now, stale_hours=stale_hours)
        data["path"] = str(self.path)
        return data

    def render(self) -> str:
        header = yaml.safe_dump(
            self.frontmatter(), sort_keys=False, default_flow_style=False
        )
        return f"---\n{header}---\n\n{self.body.lstrip()}"


def new_run_id(now: datetime.datetime, *, suffix: str | None = None) -> str:
    stamp = now.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{suffix or secrets.token_hex(2)}"


def _run_path(store: pathlib.Path, run_id: str) -> pathlib.Path:
    if not _RUN_ID_RE.fullmatch(run_id):
        raise StewardError(f"not a run id: {run_id!r}")
    return store / "runs" / f"{run_id}.md"


def _split_frontmatter(text: str, *, source: pathlib.Path) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise StewardError(f"{source}: missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise StewardError(f"{source}: unterminated YAML frontmatter")
    try:
        data = yaml.safe_load(text[4 : end + 1]) or {}
    except yaml.YAMLError as err:
        raise StewardError(f"{source}: invalid YAML frontmatter: {err}") from err
    if not isinstance(data, dict):
        raise StewardError(f"{source}: frontmatter is not a mapping")
    return data, text[end + 5 :]


def _load_run_file(path: pathlib.Path) -> RunRecord:
    data, body = _split_frontmatter(path.read_text(encoding="utf-8"), source=path)
    run_id = data.get("run_id")
    if run_id != path.stem:
        raise StewardError(f"{path}: run_id {run_id!r} does not match the file name")
    status = data.get("status")
    if status not in RUN_STATUSES:
        raise StewardError(f"{path}: status must be one of {RUN_STATUSES}")
    raw_scope = data.get("scope") or []
    if not isinstance(raw_scope, list):
        raise StewardError(f"{path}: scope must be a list")
    scope = []
    for item in raw_scope:
        if not isinstance(item, dict):
            raise StewardError(f"{path}: each scope entry needs kind and value")
        kind = str(item.get("kind", ""))
        value = str(item.get("value", ""))
        if kind not in SCOPE_SPECIFICITY or not value:
            raise StewardError(f"{path}: invalid scope entry {item!r}")
        scope.append(ScopeEntry(kind=kind, value=value))
    closed_raw = data.get("closed_at")
    return RunRecord(
        run_id=run_id,
        steward_session=str(data.get("steward_session") or ""),
        scope=tuple(scope),
        status=status,
        started_at=_parse_ts(data.get("started_at"), field="started_at", source=path),
        heartbeat_at=_parse_ts(
            data.get("heartbeat_at"), field="heartbeat_at", source=path
        ),
        closed_at=(
            _parse_ts(closed_raw, field="closed_at", source=path)
            if closed_raw
            else None
        ),
        predecessor=data.get("predecessor") or None,
        successor=data.get("successor") or None,
        body=body,
        path=path,
    )


def load_run(store: pathlib.Path, run_id: str) -> RunRecord:
    path = _run_path(store, run_id)
    if not path.is_file():
        raise StewardError(f"no run {run_id} in {store / 'runs'}")
    return _load_run_file(path)


def load_runs(store: pathlib.Path) -> list[RunRecord]:
    return [
        _load_run_file(path)
        for path in sorted((store / "runs").glob("*.md"))
        if _RUN_ID_RE.fullmatch(path.stem)
    ]


def _write_run(record: RunRecord) -> None:
    atomic_write.atomic_write(record.path, record.render())


def _live_runs(
    runs: typing.Iterable[RunRecord], *, now: datetime.datetime, stale_hours: float
) -> list[RunRecord]:
    return [r for r in runs if r.state(now=now, stale_hours=stale_hours) == "active"]


def find_overlaps(
    runs: typing.Iterable[RunRecord],
    scope: typing.Iterable[ScopeEntry],
    *,
    now: datetime.datetime,
    stale_hours: float,
    exclude: typing.Collection[str] = (),
) -> list[dict[str, str]]:
    """Active runs that already hold one of ``scope``'s exact targets.

    Every ``machine`` entry is the same target whatever its value: the store
    is local to one machine, and a machine scope covers every session on it.
    """

    wanted = {_overlap_key(entry) for entry in scope}
    overlaps = []
    for run in _live_runs(runs, now=now, stale_hours=stale_hours):
        if run.run_id in exclude:
            continue
        for entry in run.scope:
            if _overlap_key(entry) in wanted:
                overlaps.append({"run_id": run.run_id, "scope": entry.label()})
    return overlaps


def _overlap_key(entry: ScopeEntry) -> tuple[str, str]:
    return (entry.kind, "" if entry.kind == "machine" else entry.value)


def _check_stale_hours(stale_hours: float) -> None:
    if not stale_hours > 0:
        raise StewardError(f"stale hours must be positive, got {stale_hours:g}")


class OverlapError(StewardError):
    def __init__(self, message: str, *, overlaps: list[dict[str, str]]) -> None:
        super().__init__(message)
        self.overlaps = overlaps


@dataclasses.dataclass(frozen=True)
class StartResult:
    run: RunRecord
    overlaps: tuple[dict[str, str], ...]


def start_run(
    archive_root: pathlib.Path,
    *,
    scope: typing.Sequence[ScopeEntry],
    steward_session: str,
    now: datetime.datetime,
    predecessor: str | None = None,
    allow_overlap: bool = False,
    stale_hours: float = DEFAULT_STALE_HOURS,
    suffix: str | None = None,
) -> StartResult:
    """Open a run. Refuse an equal-specificity overlap unless allowed."""

    if not scope:
        raise StewardError("a run needs at least one --scope")
    if not steward_session.strip():
        raise StewardError("--steward-session is required")
    _check_stale_hours(stale_hours)
    store = _require_store(archive_root)
    with _store_lock(store):
        runs = load_runs(store)
        overlaps = find_overlaps(runs, scope, now=now, stale_hours=stale_hours)
        if overlaps and not allow_overlap:
            held = ", ".join(f"{o['scope']} ({o['run_id']})" for o in overlaps)
            raise OverlapError(
                f"an active run already holds the same scope: {held} "
                "(pass --allow-overlap to open it anyway)",
                overlaps=overlaps,
            )
        previous = None
        if predecessor:
            previous = load_run(store, predecessor)
            if previous.successor:
                raise StewardError(
                    f"run {predecessor} already has successor {previous.successor}"
                )
            claimed = [r.run_id for r in runs if r.predecessor == predecessor]
            if claimed:
                raise StewardError(
                    f"run {claimed[0]} already continues run {predecessor}"
                )
        run_id = new_run_id(now, suffix=suffix)
        path = _run_path(store, run_id)
        while path.exists():
            if suffix is not None:
                raise StewardError(f"run {run_id} already exists")
            run_id = new_run_id(now)
            path = _run_path(store, run_id)
        record = RunRecord(
            run_id=run_id,
            steward_session=steward_session.strip(),
            scope=tuple(scope),
            status="active",
            started_at=now,
            heartbeat_at=now,
            closed_at=None,
            predecessor=predecessor or None,
            successor=None,
            body=(
                f"# Steward run {run_id}\n\n## Notes\n\n"
                f"{HANDOFF_HEADING}\n\n{_OPEN_HANDOFF_PLACEHOLDER}\n"
            ),
            path=path,
        )
        _write_run(record)
        if previous is not None and previous.status == "closed":
            previous.successor = run_id
            _write_run(previous)
    return StartResult(run=record, overlaps=tuple(overlaps))


def renew_run(
    archive_root: pathlib.Path,
    run_id: str,
    *,
    now: datetime.datetime,
    stale_hours: float = DEFAULT_STALE_HOURS,
) -> RunRecord:
    """Renew an open run's lease (``heartbeat_at``).

    A stale run whose scope another active run has since taken over can't be
    renewed: reviving it would tie with the run that took over.
    """

    _check_stale_hours(stale_hours)
    store = _require_store(archive_root)
    with _store_lock(store):
        record = load_run(store, run_id)
        if record.status == "closed":
            raise StewardError(f"run {run_id} is closed; its lease can't be renewed")
        if record.state(now=now, stale_hours=stale_hours) == "stale":
            taken = find_overlaps(
                load_runs(store),
                record.scope,
                now=now,
                stale_hours=stale_hours,
                exclude={run_id},
            )
            if taken:
                held = ", ".join(f"{o['scope']} ({o['run_id']})" for o in taken)
                raise OverlapError(
                    f"run {run_id} went stale and its scope was taken over: {held}",
                    overlaps=taken,
                )
        record.heartbeat_at = now
        _write_run(record)
    return record


def _ancestors(store: pathlib.Path, record: RunRecord) -> set[str]:
    """Run ids reachable through ``record``'s predecessor links."""

    seen: set[str] = set()
    current = record.predecessor
    while current and current not in seen:
        seen.add(current)
        try:
            current = load_run(store, current).predecessor
        except StewardError:
            break
    return seen


def handover_run(
    archive_root: pathlib.Path,
    run_id: str,
    *,
    handoff: str,
    now: datetime.datetime,
    successor: str | None = None,
) -> RunRecord:
    """Close a run, write its handoff, and link the successor both ways."""

    if not handoff.strip():
        raise StewardError("the handoff text is empty")
    store = _require_store(archive_root)
    with _store_lock(store):
        record = load_run(store, run_id)
        if record.status == "closed":
            raise StewardError(f"run {run_id} is already closed")
        next_run = None
        claimed = [r.run_id for r in load_runs(store) if r.predecessor == run_id]
        if not successor:
            successor = record.successor or (claimed[0] if claimed else None)
        elif claimed and successor not in claimed:
            raise StewardError(
                f"run {claimed[0]} already continues run {run_id}; "
                f"it can't also hand over to {successor}"
            )
        explicit = successor is not None
        if successor:
            if successor == run_id:
                raise StewardError("a run can't be its own successor")
            if successor in _ancestors(store, record):
                raise StewardError(
                    f"run {successor} comes before run {run_id} in its handover "
                    "chain and can't be its successor"
                )
            next_run = load_run(store, successor)
            if explicit and next_run.status == "closed":
                raise StewardError(
                    f"run {successor} is closed and can't take over run {run_id}"
                )
            if next_run.predecessor not in (None, run_id):
                raise StewardError(
                    f"run {successor} already has predecessor {next_run.predecessor}"
                )
        body = record.body
        index = body.find(HANDOFF_HEADING)
        head = body[:index] if index != -1 else body.rstrip("\n") + "\n\n"
        record.body = f"{head}{HANDOFF_HEADING}\n\n{handoff.strip()}\n"
        record.status = "closed"
        record.closed_at = now
        record.successor = successor or record.successor
        _write_run(record)
        if next_run is not None and next_run.predecessor != run_id:
            next_run.predecessor = run_id
            _write_run(next_run)
    return record


# ---------------------------------------------------------------------------
# Status and ownership
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Resolution:
    target: Target
    owner: str | None
    owner_scope: str | None
    conflict: tuple[str, ...]
    delegating: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "target": self.target.to_dict(),
            "owner": self.owner,
            "owner_scope": self.owner_scope,
            "conflict": list(self.conflict),
            "delegating": list(self.delegating),
        }


def resolve_owner(
    runs: typing.Iterable[RunRecord],
    target: Target,
    *,
    now: datetime.datetime,
    stale_hours: float,
) -> Resolution:
    """Most specific active run owns ``target``; ties own nothing."""

    ranked: list[tuple[tuple[int, int], RunRecord, ScopeEntry]] = []
    for run in _live_runs(runs, now=now, stale_hours=stale_hours):
        best: tuple[tuple[int, int], ScopeEntry] | None = None
        for entry in run.scope:
            rank = _entry_rank(entry, target)
            if rank is not None and (best is None or rank > best[0]):
                best = (rank, entry)
        if best is not None:
            ranked.append((best[0], run, best[1]))
    if not ranked:
        return Resolution(target, None, None, (), ())
    top = max(rank for rank, _, _ in ranked)
    winners = [(run, entry) for rank, run, entry in ranked if rank == top]
    broader = tuple(sorted(run.run_id for rank, run, _ in ranked if rank < top))
    if len(winners) > 1:
        conflict = tuple(sorted(run.run_id for run, _ in winners))
        return Resolution(target, None, None, conflict, broader)
    run, entry = winners[0]
    return Resolution(target, run.run_id, entry.label(), (), broader)


@dataclasses.dataclass(frozen=True)
class StatusReport:
    store: pathlib.Path
    stale_hours: float
    runs: tuple[RunRecord, ...]
    now: datetime.datetime
    resolution: Resolution | None

    def to_dict(self) -> dict[str, object]:
        counts = {"active": 0, "stale": 0, "closed": 0}
        runs = []
        for run in self.runs:
            data = run.to_dict(now=self.now, stale_hours=self.stale_hours)
            counts[str(data["state"])] += 1
            runs.append(data)
        return {
            "store": str(self.store),
            "now": _format_ts(self.now),
            "stale_hours": self.stale_hours,
            "counts": counts,
            "runs": runs,
            "resolution": self.resolution.to_dict() if self.resolution else None,
        }


def status(
    archive_root: pathlib.Path,
    *,
    now: datetime.datetime,
    stale_hours: float = DEFAULT_STALE_HOURS,
    target: Target | None = None,
) -> StatusReport:
    """Read-only report of runs and, optionally, who owns ``target``."""

    _check_stale_hours(stale_hours)
    store = _require_store(archive_root)
    runs = tuple(load_runs(store))
    resolution = None
    if target is not None and not target.is_empty():
        resolution = resolve_owner(runs, target, now=now, stale_hours=stale_hours)
    return StatusReport(store, stale_hours, runs, now, resolution)


# ---------------------------------------------------------------------------
# Markdown table appends (inbox and close log)
# ---------------------------------------------------------------------------


def _split_cells(line: str) -> list[str]:
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return [cell.strip() for cell in _CELL_SPLIT_RE.split(inner)]


def _escape_cell(value: str) -> str:
    return " ".join(value.replace("|", "\\|").split())


def _find_table(lines: list[str], first_header: str) -> tuple[list[str], int] | None:
    """Header cells and the insertion index of the first matching table."""

    found = _locate_table(lines, first_header)
    if found is None:
        return None
    header, _, end = found
    return header, end


def read_table(text: str, first_header: str) -> tuple[list[str], list[list[str]]]:
    """Header and data-row cells of the first table whose first column matches.

    Finds the table exactly as ``inbox add`` does (the first column header,
    ignoring case). Returns ``([], [])`` when there is no such table.
    """

    lines = text.splitlines()
    found = _locate_table(lines, first_header)
    if found is None:
        return [], []
    header, start, end = found
    return header, [_split_cells(line) for line in lines[start:end]]


def _locate_table(
    lines: list[str], first_header: str
) -> tuple[list[str], int, int] | None:
    """Header cells, first data-row index and end index of the matching table."""

    for index in range(len(lines) - 1):
        line = lines[index]
        if not line.lstrip().startswith("|") or not _SEPARATOR_RE.match(
            lines[index + 1]
        ):
            continue
        header = _split_cells(line)
        if not header or header[0].lower() != first_header:
            continue
        end = index + 2
        while end < len(lines) and lines[end].lstrip().startswith("|"):
            end += 1
        return header, index + 2, end
    return None


def _append_row(
    text: str,
    *,
    first_header: str,
    values: typing.Callable[[list[str]], list[str]],
    source: pathlib.Path,
) -> tuple[str, str]:
    lines = text.splitlines(keepends=True)
    found = _find_table(lines, first_header)
    if found is None:
        raise StewardError(f"{source}: no table whose first column is {first_header!r}")
    header, end = found
    newline = "\r\n" if lines[end - 1].endswith("\r\n") else "\n"
    if not lines[end - 1].endswith("\n"):
        newline = "\r\n" if "\r\n" in text else "\n"
        lines[end - 1] += newline
    cells = [_escape_cell(cell) for cell in values(header)]
    row = "| " + " | ".join(cells) + " |"
    lines.insert(end, row + newline)
    return "".join(lines), row


def column(header: list[str], prefix: str) -> int | None:
    """Index of the first header cell starting with ``prefix`` (any case)."""

    return _column(header, prefix)


def _column(header: list[str], prefix: str) -> int | None:
    for index, name in enumerate(header):
        if name.lower().startswith(prefix):
            return index
    return None


def _require_open_run(store: pathlib.Path, run_id: str) -> None:
    if load_run(store, run_id).status == "closed":
        raise StewardError(f"run {run_id} is closed; tag rows with an open run")


def _read_preserving_newlines(path: pathlib.Path) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def _rewrite_keeping_mode(path: pathlib.Path, text: str) -> None:
    """Atomic rewrite that keeps the file's permission bits."""

    mode = path.stat().st_mode & 0o777
    atomic_write.atomic_write(path, text)
    os.chmod(path, mode)


def _run_tag(run_id: str) -> str:
    return f"run `{run_id}`"


@dataclasses.dataclass(frozen=True)
class InboxAddResult:
    inbox_id: str
    next_id: str
    path: pathlib.Path

    def to_dict(self) -> dict[str, str]:
        return {
            "inbox_id": self.inbox_id,
            "next_id": self.next_id,
            "path": str(self.path),
        }


def inbox_add(
    archive_root: pathlib.Path,
    *,
    run_id: str,
    destination: str,
    summary: str,
    source: str,
    where: str = "",
    item_status: str = "open",
) -> InboxAddResult:
    """Allocate the next ``INBOX-NNN`` and append a run-tagged row."""

    if not summary.strip():
        raise StewardError("--summary is required")
    store = _require_store(archive_root)
    path = store / INBOX_NAME
    with _store_lock(store):
        _require_open_run(store, run_id)
        if not path.is_file():
            raise StewardError(f"no {INBOX_NAME} in {store}")
        text = _read_preserving_newlines(path)
        closing = _FRONTMATTER_CLOSE_RE.search(text, 3)
        if not re.match(r"---\r?\n", text) or closing is None:
            raise StewardError(f"{path}: missing YAML frontmatter with next_id")
        match = _NEXT_ID_RE.search(text, 0, closing.start() + 1)
        if match is None:
            raise StewardError(f"{path}: frontmatter has no next_id: INBOX-NNN")
        digits = match.group("num")
        inbox_id = f"INBOX-{digits}"
        next_id = f"INBOX-{int(digits) + 1:0{len(digits)}d}"
        text = (
            text[: match.start("num")]
            + next_id.removeprefix("INBOX-")
            + text[match.end("num") :]
        )

        def values(header: list[str]) -> list[str]:
            cells = [""] * len(header)
            run_col = _column(header, "run")
            fields = {
                "id": inbox_id,
                "status": item_status,
                "destination": destination,
                "item": summary,
                "source": source,
                "where": where,
            }
            for prefix, value in fields.items():
                col = _column(header, prefix)
                if col is not None:
                    cells[col] = value
            if run_col is not None:
                cells[run_col] = run_id
            else:
                tag_col = _column(header, "source")
                if tag_col is None:
                    tag_col = _column(header, "item")
                if tag_col is None:
                    tag_col = len(header) - 1
                existing = cells[tag_col]
                tag = _run_tag(run_id)
                cells[tag_col] = f"{existing} ({tag})" if existing else tag
            return cells

        text, _ = _append_row(text, first_header="id", values=values, source=path)
        _rewrite_keeping_mode(path, text)
    return InboxAddResult(inbox_id=inbox_id, next_id=next_id, path=path)


@dataclasses.dataclass(frozen=True)
class LogAppendResult:
    path: pathlib.Path
    row: str

    def to_dict(self) -> dict[str, str]:
        return {"path": str(self.path), "row": self.row}


def log_append(
    archive_root: pathlib.Path,
    *,
    run_id: str,
    session: str,
    now: datetime.datetime,
    date: str | None = None,
    verdict: str = "",
    inbox_items: str = "",
    export: str = "",
    worktree_removed: str = "",
    archived: str = "",
) -> LogAppendResult:
    """Append one run-tagged row to the close log; never edit earlier rows."""

    if not session.strip():
        raise StewardError("--session is required")
    store = _require_store(archive_root)
    path = store / CLOSE_LOG_NAME
    with _store_lock(store):
        _require_open_run(store, run_id)
        if not path.is_file():
            raise StewardError(f"no {CLOSE_LOG_NAME} in {store}")
        text = _read_preserving_newlines(path)
        row_date = date or now.astimezone(datetime.timezone.utc).date().isoformat()

        def values(header: list[str]) -> list[str]:
            cells = [""] * len(header)
            fields = {
                "date": row_date,
                "session": session,
                "verdict": verdict,
                "inbox": inbox_items,
                "export": export,
                "worktree": worktree_removed,
                "archived": archived,
            }
            for prefix, value in fields.items():
                col = _column(header, prefix)
                if col is not None:
                    cells[col] = value
            run_col = _column(header, "run")
            if run_col is not None:
                cells[run_col] = run_id
            else:
                tag_col = _column(header, "session")
                if tag_col is None:
                    tag_col = len(header) - 1
                existing = cells[tag_col]
                tag = _run_tag(run_id)
                cells[tag_col] = f"{existing} ({tag})" if existing else tag
            return cells

        new_text, row = _append_row(
            text, first_header="date", values=values, source=path
        )
        _rewrite_keeping_mode(path, new_text)
    return LogAppendResult(path=path, row=row)


# ---------------------------------------------------------------------------
# Output formatting
# ---------------------------------------------------------------------------


def format_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=False)


def format_init_text(result: InitResult) -> str:
    lines = [f"store: {result.store}"]
    lines.append("created: " + (", ".join(result.created) or "nothing"))
    lines.append("adopted: " + (", ".join(result.adopted) or "nothing"))
    if result.other:
        lines.append("left untouched: " + ", ".join(result.other))
    return "\n".join(lines)


def _run_line(run: RunRecord, *, now: datetime.datetime, stale_hours: float) -> str:
    scope = ", ".join(entry.label() for entry in run.scope)
    state = run.state(now=now, stale_hours=stale_hours)
    return (
        f"- {run.run_id} [{state}] steward={run.steward_session} "
        f"scope={scope} heartbeat={_format_ts(run.heartbeat_at)}"
    )


def format_status_text(report: StatusReport) -> str:
    data = report.to_dict()
    counts = typing.cast(dict, data["counts"])
    lines = [
        f"store: {report.store}",
        f"runs: {len(report.runs)} (active {counts['active']}, "
        f"stale {counts['stale']}, closed {counts['closed']}; "
        f"stale after {report.stale_hours:g}h)",
    ]
    lines.extend(
        _run_line(run, now=report.now, stale_hours=report.stale_hours)
        for run in report.runs
    )
    resolution = report.resolution
    if resolution is not None:
        if resolution.owner:
            lines.append(f"owner: {resolution.owner} ({resolution.owner_scope})")
        elif resolution.conflict:
            lines.append(
                "owner: none -- equal-specificity conflict between "
                + ", ".join(resolution.conflict)
            )
        else:
            lines.append("owner: none -- no active run covers this target")
        if resolution.delegating:
            lines.append("broader runs (delegate): " + ", ".join(resolution.delegating))
    return "\n".join(lines)


def format_run_text(run: RunRecord, *, verb: str) -> str:
    scope = ", ".join(entry.label() for entry in run.scope)
    lines = [f"{verb}: {run.run_id}", f"path: {run.path}", f"scope: {scope}"]
    if run.predecessor:
        lines.append(f"predecessor: {run.predecessor}")
    if run.successor:
        lines.append(f"successor: {run.successor}")
    return "\n".join(lines)

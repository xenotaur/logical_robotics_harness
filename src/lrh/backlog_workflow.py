"""``lrh backlog`` CLI: read-only ``list`` and ``search`` over per-file
backlog entries.

PROP-LRH-PER-FILE-BACKLOG Decision 6 (WI-LRH-BACKLOG-SCHEMA-AND-VIEWS).
Entries live in ``<project>/backlog/{open,closed}/<id>.md``. ``list``
selects by each entry's ``status`` field, not its bucket. ``search`` is a
deterministic substring search, modelled on ``lrh memory search``, that
also reads the Decision 7 legacy backlog files that are not pointer stubs.
The entry layout, candidate walk and stub test come from
``lrh.control.backlog``, which ``lrh validate`` shares.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any

from lrh.control import backlog

DEFAULT_STATUSES = ("open",)
_CONTEXT_LIMIT = {"entry": 3, "legacy": 10}
_SUMMARY_FIELDS = ("id", "title", "status", "priority", "kind", "subject")


@dataclasses.dataclass(frozen=True)
class ListedEntry:
    path: Path
    bucket: str
    frontmatter: dict[str, Any]

    @property
    def id(self) -> str:
        value = self.frontmatter.get("id")
        return value if isinstance(value, str) and value else self.path.stem

    def field(self, name: str) -> str:
        value = self.frontmatter.get(name)
        return "" if backlog.is_absent(value) else str(value)


@dataclasses.dataclass(frozen=True)
class ListResult:
    backlog_present: bool
    entries: list[ListedEntry]
    skipped: list[tuple[Path, str]]


@dataclasses.dataclass(frozen=True)
class SearchMatch:
    source: str  # "entry" or "legacy"
    id: str
    path: Path
    status: str
    title: str
    hits: int
    contexts: list[str]


@dataclasses.dataclass(frozen=True)
class SearchResult:
    query: str
    case_sensitive: bool
    backlog_present: bool
    matches: list[SearchMatch]
    skipped: list[tuple[Path, str]]

    @property
    def match_count(self) -> int:
        return len(self.matches)

    @property
    def exit_code(self) -> int:
        return 0 if self.matches else 1


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------


def load_entries(project_dir: Path) -> ListResult:
    """Parse every entry directly inside ``open/`` and ``closed/``.

    Unparseable entries are returned in ``skipped`` rather than raised, so
    one malformed file does not hide the rest; ``lrh validate`` reports them.
    """

    if not backlog.backlog_dir(project_dir).is_dir():
        return ListResult(backlog_present=False, entries=[], skipped=[])
    entries: list[ListedEntry] = []
    skipped: list[tuple[Path, str]] = []
    for entry in backlog.scan_layout(project_dir).entries:
        try:
            frontmatter, _ = backlog.parse_markdown(
                entry.path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            skipped.append((entry.path, str(exc)))
            continue
        entries.append(
            ListedEntry(path=entry.path, bucket=entry.bucket, frontmatter=frontmatter)
        )
    return ListResult(backlog_present=True, entries=entries, skipped=skipped)


def list_entries(
    project_dir: Path,
    *,
    statuses: tuple[str, ...] | None = DEFAULT_STATUSES,
    kind: str = "",
    priority: str = "",
) -> ListResult:
    """Select entries by status field (``None`` means every status), kind
    and priority, sorted by id."""

    loaded = load_entries(project_dir)
    selected = [
        entry
        for entry in loaded.entries
        if (statuses is None or entry.frontmatter.get("status") in statuses)
        and (not kind or entry.field("kind") == kind)
        and (not priority or entry.field("priority") == priority)
    ]
    selected.sort(key=lambda entry: (entry.id, str(entry.path)))
    return dataclasses.replace(loaded, entries=selected)


def search_backlog(
    project_dir: Path, query: str, *, case_sensitive: bool = False
) -> SearchResult:
    """Deterministic substring search over entry frontmatter and bodies,
    plus legacy candidate files that fail the stub test (exempt ones
    included), labelled ``legacy``. No semantic ranking. Files that cannot
    be read as UTF-8 text are returned in ``skipped``."""

    if query == "":
        raise ValueError("query must not be empty")
    needle = _comparable(query, case_sensitive)
    present = backlog.backlog_dir(project_dir).is_dir()
    matches: list[SearchMatch] = []
    skipped: list[tuple[Path, str]] = []

    if present:
        for entry in backlog.scan_layout(project_dir).entries:
            try:
                raw = entry.path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                skipped.append((entry.path, str(exc)))
                continue
            match = _search_entry(entry, raw, needle, case_sensitive)
            if match is not None:
                matches.append(match)

    for path in backlog.legacy_candidates(project_dir):
        legacy = backlog.read_legacy(path)
        if legacy.read_error is not None:
            skipped.append((path, legacy.read_error))
            continue
        if legacy.is_stub:
            continue
        match = _search_lines(
            "legacy",
            _relative_label(project_dir, path),
            path,
            [(f"line:{n}", line) for n, line in enumerate(legacy.raw.splitlines(), 1)],
            needle,
            case_sensitive,
        )
        if match is not None:
            matches.append(match)

    return SearchResult(
        query=query,
        case_sensitive=case_sensitive,
        backlog_present=present,
        matches=matches,
        skipped=skipped,
    )


def _search_entry(
    entry: backlog.EntryFile, raw: str, needle: str, case_sensitive: bool
) -> SearchMatch | None:
    try:
        frontmatter, body = backlog.parse_markdown(raw)
    except ValueError:
        # Still searchable text; there is just no metadata to show.
        return _search_lines(
            "entry",
            entry.path.stem,
            entry.path,
            [(f"line:{n}", line) for n, line in enumerate(raw.splitlines(), 1)],
            needle,
            case_sensitive,
        )
    segments = [
        (f"frontmatter.{key}", _stringify(frontmatter[key]))
        for key in sorted(frontmatter, key=str)
    ]
    segments.extend((f"body:{n}", line) for n, line in enumerate(body.splitlines(), 1))
    entry_id = frontmatter.get("id")
    return _search_lines(
        "entry",
        entry_id if isinstance(entry_id, str) and entry_id else entry.path.stem,
        entry.path,
        segments,
        needle,
        case_sensitive,
        status=_stringify(frontmatter.get("status")),
        title=_stringify(frontmatter.get("title")),
    )


def _search_lines(
    source: str,
    label: str,
    path: Path,
    segments: list[tuple[str, str]],
    needle: str,
    case_sensitive: bool,
    *,
    status: str = "",
    title: str = "",
) -> SearchMatch | None:
    hits = 0
    contexts: list[str] = []
    for where, text in segments:
        if not text.strip() or needle not in _comparable(text, case_sensitive):
            continue
        hits += 1
        if len(contexts) < _CONTEXT_LIMIT[source]:
            contexts.append(f"{where}: {_compact(text)}")
    if hits == 0:
        return None
    return SearchMatch(
        source=source,
        id=label,
        path=path,
        status=status,
        title=title,
        hits=hits,
        contexts=contexts,
    )


def _relative_label(project_dir: Path, path: Path) -> str:
    try:
        return str(path.relative_to(project_dir))
    except ValueError:
        return str(path)


def _comparable(value: str, case_sensitive: bool) -> str:
    return value if case_sensitive else value.casefold()


def _compact(value: str) -> str:
    compacted = " ".join(value.split())
    if len(compacted) <= 160:
        return compacted
    return compacted[:157].rstrip() + "..."


def _stringify(value: Any) -> str:
    """Flatten a YAML value to searchable text that reads like the file:
    ``key: value`` for mappings, and items separated by commas."""

    return _flatten(_plain(value))


def _flatten(value: Any) -> str:
    if backlog.is_absent(value):
        return ""
    if isinstance(value, dict):
        return ", ".join(f"{key}: {_flatten(item)}" for key, item in value.items())
    if isinstance(value, list):
        return ", ".join(_flatten(item) for item in value)
    return str(value)


def _plain(value: Any, parents: tuple[int, ...] = ()) -> Any:
    """Copy nested YAML data with every mapping key as a string, since YAML
    allows keys, such as dates, that json cannot encode or sort. An alias to
    a value that contains it becomes ``"..."``, so the copy has no cycles."""

    if not isinstance(value, (dict, list, tuple)):
        return value
    if id(value) in parents:
        return "..."
    parents = (*parents, id(value))
    if isinstance(value, dict):
        return {str(key): _plain(item, parents) for key, item in value.items()}
    return [_plain(item, parents) for item in value]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def run_backlog_cli(argv: list[str], *, prog: str = "lrh backlog") -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Read-only views of per-file backlog entries in "
            "<project-dir>/backlog/{open,closed}/."
        ),
    )
    subparsers = parser.add_subparsers(dest="backlog_command")

    list_parser = subparsers.add_parser(
        "list",
        help="List entries by status field (default: status open only).",
    )
    _add_project_dir(list_parser)
    selection = list_parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--status",
        action="append",
        choices=backlog.STATUSES,
        help="show entries with this status; repeat for several (default: open)",
    )
    selection.add_argument(
        "--all",
        action="store_true",
        help="show entries of every status, including invalid or missing ones",
    )
    list_parser.add_argument("--kind", default="", help="exact kind to select")
    list_parser.add_argument(
        "--priority", default="", help="exact priority to select, e.g. P2"
    )
    list_parser.add_argument(
        "--format", choices=("text", "table", "json"), default="text"
    )

    search_parser = subparsers.add_parser(
        "search",
        help=(
            "Deterministic substring search over entries and legacy backlog "
            "files -- no semantic ranking."
        ),
    )
    search_parser.add_argument("query")
    _add_project_dir(search_parser)
    search_parser.add_argument("--case-sensitive", action="store_true")
    search_parser.add_argument("--format", choices=("text", "json"), default="text")

    args = parser.parse_args(argv)
    if args.backlog_command is None:
        parser.error("backlog requires a subcommand (try: lrh backlog list)")

    project_dir = Path(args.project_dir)
    if not project_dir.is_dir():
        print(f"error: project directory not found: {project_dir}", file=sys.stderr)
        return 2
    if args.backlog_command == "list":
        return _run_list(args, project_dir)
    return _run_search(args, project_dir)


def _add_project_dir(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--project-dir",
        default="project",
        help="path to the project control directory (default: project)",
    )


def _warn_skipped(skipped: list[tuple[Path, str]]) -> None:
    for path, reason in skipped:
        print(f"warning: skipped {path}: {reason}", file=sys.stderr)


def _run_list(args: argparse.Namespace, project_dir: Path) -> int:
    statuses = None if args.all else tuple(args.status or DEFAULT_STATUSES)
    result = list_entries(
        project_dir, statuses=statuses, kind=args.kind, priority=args.priority
    )
    _warn_skipped(result.skipped)

    if args.format == "json":
        print(
            json.dumps(
                [
                    {
                        **{name: entry.field(name) for name in _SUMMARY_FIELDS},
                        "id": entry.id,
                        "bucket": entry.bucket,
                        "path": str(entry.path),
                        "frontmatter": _plain(entry.frontmatter),
                    }
                    for entry in result.entries
                ],
                indent=2,
                sort_keys=True,
                # YAML dates load as datetime.date, which json cannot encode.
                default=str,
            )
        )
        return 0

    if not result.backlog_present:
        print(
            f"no backlog directory at {backlog.backlog_dir(project_dir)}; "
            "nothing to list (lrh backlog search also reads legacy backlog files)"
        )
        return 0
    if not result.entries:
        print("No backlog entries matched.")
        return 0
    if args.format == "table":
        print("| ID | Status | Priority | Kind | Subject | Title |")
        print("|---|---|---|---|---|---|")
        for entry in result.entries:
            cells = [
                entry.id,
                *(entry.field(name) for name in ("status", "priority", "kind")),
                entry.field("subject"),
                entry.field("title"),
            ]
            print("| " + " | ".join(_table_cell(cell) for cell in cells) + " |")
        return 0

    rows = [
        (
            _one_line(entry.id),
            _one_line(entry.field("status")),
            _one_line(entry.field("priority")) or "-",
            _one_line(entry.field("title")),
        )
        for entry in result.entries
    ]
    id_width = max(len(row[0]) for row in rows)
    status_width = max(len(row[1]) for row in rows)
    for entry_id, status, priority, title in rows:
        print(
            f"{entry_id:<{id_width}}  {status:<{status_width}}  {priority:<2}  {title}"
        )
    return 0


def _one_line(value: str) -> str:
    return " ".join(value.split())


def _table_cell(value: str) -> str:
    return _one_line(value).replace("|", "\\|")


def _run_search(args: argparse.Namespace, project_dir: Path) -> int:
    try:
        result = search_backlog(
            project_dir, args.query, case_sensitive=args.case_sensitive
        )
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    _warn_skipped(result.skipped)

    if args.format == "json":
        print(
            json.dumps(
                {
                    "query": result.query,
                    "case_sensitive": result.case_sensitive,
                    "backlog_present": result.backlog_present,
                    "match_count": result.match_count,
                    "mode": "exploratory_substring_search",
                    "matches": [
                        {
                            "source": match.source,
                            "id": match.id,
                            "path": str(match.path),
                            "status": match.status,
                            "title": match.title,
                            "hits": match.hits,
                            "contexts": match.contexts,
                        }
                        for match in result.matches
                    ],
                },
                indent=2,
                sort_keys=True,
            )
        )
        return result.exit_code

    print(f"query: {result.query}")
    print(f"matches: {result.match_count}")
    print("mode: deterministic substring search; no semantic ranking")
    if not result.backlog_present:
        print("note: no backlog directory yet; searched legacy backlog files only")
    if not result.matches:
        print("No backlog entries matched.")
        return result.exit_code
    for match in result.matches:
        label = _one_line(match.status) if match.source == "entry" else "legacy"
        print(f"- {_one_line(match.id)} [{label or 'no status'}] ({match.path})")
        if match.title:
            print(f"  title: {_one_line(match.title)}")
        if match.hits > len(match.contexts):
            print(f"  hits: {match.hits} (showing {len(match.contexts)})")
        for context in match.contexts:
            print(f"  context: {context}")
    return result.exit_code

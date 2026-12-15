"""Execution-record parsing and loading for LRH prompt workflows."""

from __future__ import annotations

import collections.abc
import dataclasses
import datetime
import pathlib
import typing

from lrh.control import parser as control_parser


@dataclasses.dataclass(frozen=True)
class ExecutionRecord:
    """Structured view of a prompt execution-record Markdown file."""

    path: pathlib.Path
    execution_id: str
    prompt_id: str
    work_item: str
    status: str
    rerun_of: str
    pr: str
    commit: str
    created_at: str
    frontmatter: dict[str, typing.Any]
    body: str


def parse_front_matter_fields(path: pathlib.Path) -> dict[str, str]:
    """Return string frontmatter fields from an execution record.

    Invalid or unreadable Markdown returns an empty mapping to preserve the
    historical prompt-check behavior of ignoring malformed records.
    """

    parsed = _parse_markdown_file_safely(path)
    if parsed is None:
        return {}

    return _string_frontmatter_fields(parsed.frontmatter)


def parse_front_matter_fields_from_text(text: str) -> dict[str, str]:
    """Return string frontmatter fields from Markdown text already in memory.

    Used for execution-record content read from a non-filesystem source
    (for example ``git show <ref>:<path>``) where there is no local path
    to hand to :func:`parse_front_matter_fields`. Invalid Markdown returns
    an empty mapping, matching :func:`parse_front_matter_fields`.
    """

    try:
        parsed = control_parser.parse_markdown_text(text)
    except ValueError:
        return {}
    return _string_frontmatter_fields(parsed.frontmatter)


def _string_frontmatter_fields(frontmatter: dict[str, typing.Any]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for key, value in frontmatter.items():
        if isinstance(value, str):
            fields[key] = value
        elif isinstance(value, (datetime.date, datetime.datetime)):
            fields[key] = value.isoformat()
    return fields


def parse_execution_record(path: pathlib.Path) -> ExecutionRecord | None:
    """Parse one execution-record Markdown file.

    Invalid or unreadable Markdown returns ``None`` so callers can load an
    execution tree without failing on unrelated draft or corrupt files.
    """

    parsed = _parse_markdown_file_safely(path)
    if parsed is None:
        return None

    return ExecutionRecord(
        path=path,
        execution_id=_frontmatter_string(parsed.frontmatter, "execution_id"),
        prompt_id=_frontmatter_string(parsed.frontmatter, "prompt_id"),
        work_item=_frontmatter_string(parsed.frontmatter, "work_item"),
        status=_frontmatter_string(parsed.frontmatter, "status"),
        rerun_of=_frontmatter_string(parsed.frontmatter, "rerun_of"),
        pr=_frontmatter_string(parsed.frontmatter, "pr"),
        commit=_frontmatter_string(parsed.frontmatter, "commit"),
        created_at=_frontmatter_string(parsed.frontmatter, "created_at"),
        frontmatter=dict(parsed.frontmatter),
        body=parsed.body,
    )


def load_execution_records(
    project_root: str | pathlib.Path,
    output_root: str | pathlib.Path = "project/executions",
    *,
    contains: collections.abc.Iterable[str] | None = None,
    with_reruns_of: collections.abc.Callable[[ExecutionRecord], bool] | None = None,
) -> list[ExecutionRecord]:
    """Load execution records from ``output_root`` under ``project_root``.

    When ``contains`` is given, only files whose raw bytes hold at least one of
    those strings are parsed (an empty ``contains`` matches nothing). This is a
    cheap pre-filter for callers that want a few records out of thousands:
    parsing dominates the cost, so callers must still check the parsed fields.
    Unless ``contains`` is empty, a file with a backslash in its frontmatter is
    parsed as well, because a YAML escape can spell a value that the raw bytes
    do not show.

    ``with_reruns_of`` extends a filtered load by one level: for every parsed
    record it accepts, files that mention that record's ``execution_id`` are
    parsed too, and those whose ``rerun_of`` equals it are returned as well.
    Each file is scanned once and parsed at most once. It requires ``contains``.
    """

    if with_reruns_of is not None and contains is None:
        raise ValueError("with_reruns_of requires contains")
    execution_root = pathlib.Path(project_root) / output_root
    needles = None if contains is None else _encoded(contains)
    records: list[ExecutionRecord] = []
    unmatched: list[tuple[pathlib.Path, bytes]] = []
    for path in sorted(execution_root.rglob("*")):
        # `.glob("**/*.md")` is case-sensitive regardless of the
        # underlying filesystem's own case-sensitivity -- the identical
        # gap already fixed in
        # ``prompt_workflow_slug.find_local_matches`` (confirmed
        # empirically there: glob matching does not match a
        # `.MD`-suffixed file even on a case-insensitive-by-default
        # filesystem). A hand-written or migrated record ending in `.MD`
        # would otherwise be silently invisible to `--prompt-id` lookup,
        # `update-execution`, and exploratory search, even though the
        # sibling `--slug` lookup already finds it correctly.
        if not path.is_file() or path.suffix.lower() != ".md":
            continue
        if needles is not None:
            data = _read_bytes(path)
            if not _may_hold(data, needles):
                if with_reruns_of is not None:
                    unmatched.append((path, data))
                continue
        record = parse_execution_record(path)
        if record is not None:
            records.append(record)

    if with_reruns_of is None:
        return records
    roots = {
        record.execution_id
        for record in records
        if record.execution_id and with_reruns_of(record)
    }
    root_needles = _encoded(roots)
    for path, data in unmatched:
        if any(needle in data for needle in root_needles):
            record = parse_execution_record(path)
            if record is not None and record.rerun_of in roots:
                records.append(record)
    return sorted(records, key=lambda record: record.path)


def load_work_item_records(
    project_root: str | pathlib.Path,
    work_item_id: str,
    output_root: str | pathlib.Path = "project/executions",
) -> list[ExecutionRecord]:
    """Load the execution records that belong to one work item, oldest first.

    A record belongs to the item when:

    (a) its ``work_item`` is the item's id;
    (b) the final path segment of its ``instruction_source`` is the item's file
        name (``<id>.md``). The file name is compared, not the whole path,
        because closeout moves a work item from ``proposed/`` to ``resolved/``
        and never rewrites existing records; or
    (c) its ``rerun_of`` is the ``execution_id`` of a record matched by (a) or
        (b). One level only, not transitive.
    """

    file_name = f"{work_item_id}.md"

    def is_direct(record: ExecutionRecord) -> bool:
        return (
            record.work_item == work_item_id
            or _final_segment(record.frontmatter.get("instruction_source")) == file_name
        )

    records = load_execution_records(
        project_root,
        output_root,
        contains=(work_item_id,),
        with_reruns_of=is_direct,
    )
    direct_ids = {
        record.execution_id
        for record in records
        if record.execution_id and is_direct(record)
    }
    return sorted(
        (
            record
            for record in records
            if is_direct(record) or record.rerun_of in direct_ids
        ),
        key=_age_key,
    )


def _encoded(texts: collections.abc.Iterable[str]) -> tuple[bytes, ...]:
    # "surrogatepass": YAML can yield a lone surrogate, which must not raise.
    return tuple(text.encode("utf-8", "surrogatepass") for text in texts)


def _may_hold(data: bytes, needles: tuple[bytes, ...]) -> bool:
    """True unless the file cannot decode to a value holding any needle."""

    if not needles:
        return False
    if any(needle in data for needle in needles):
        return True
    return b"\\" in data.split(b"\n---", 1)[0]


def _read_bytes(path: pathlib.Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError:
        return b""


def _final_segment(value: typing.Any) -> str:
    return value.rsplit("/", 1)[-1] if isinstance(value, str) else ""


def _age_key(record: ExecutionRecord) -> tuple[float, str]:
    """Sort key: ``created_at`` as an instant, unparseable values first."""

    try:
        created = datetime.datetime.fromisoformat(record.created_at)
        if created.tzinfo is None:
            created = created.replace(tzinfo=datetime.timezone.utc)
        instant = created.timestamp()
    except (ValueError, OverflowError):
        instant = float("-inf")
    return instant, record.execution_id


def _parse_markdown_file_safely(
    path: pathlib.Path,
) -> control_parser.ParsedMarkdown | None:
    try:
        return control_parser.parse_markdown_file(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def _frontmatter_string(frontmatter: dict[str, typing.Any], key: str) -> str:
    value = frontmatter.get(key, "")
    if isinstance(value, str):
        return value
    if value is None or isinstance(value, list):
        return ""
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return str(value)

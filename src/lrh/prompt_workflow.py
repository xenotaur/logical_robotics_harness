"""Installed prompt workflow helpers for LRH CLI."""

from __future__ import annotations

import argparse
import datetime
import pathlib
import re
import sys

from lrh import (
    prompt_workflow_queries,
    prompt_workflow_records,
    prompt_workflow_sessions,
    prompt_workflow_slug,
)
from lrh.control import frontmatter_migration

VALID_STATUSES = {
    "planned",
    "in_progress",
    "landed",
    "failed",
    "reverted",
    "superseded",
}
WORK_ITEM_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def normalize_slug(value: str) -> str:
    slug = value.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    if not slug:
        raise ValueError("slug must contain at least one alphanumeric character")
    return slug


def slug_upper_underscore(slug: str) -> str:
    return slug.replace("-", "_").upper()


def normalize_work_item(value: str) -> str:
    work_item = (value or "").strip() or "AD_HOC"
    if not WORK_ITEM_PATTERN.fullmatch(work_item):
        raise ValueError(
            "work-item must match ^[A-Za-z0-9][A-Za-z0-9_-]*$ "
            "(for example: WI-META-CLI-MVP or AD_HOC)"
        )
    return work_item


def resolve_output_root(project_root: str, output_root: str) -> pathlib.Path:
    return pathlib.Path(project_root) / output_root


def build_prompt_label(now: datetime.datetime, work_item: str, slug: str) -> str:
    return (
        f"PROMPT({work_item}:{slug_upper_underscore(slug)})"
        f"[{now.isoformat(timespec='seconds')}]"
    )


def suggested_execution_path(
    now: datetime.datetime,
    output_root: pathlib.Path,
    work_item: str,
    slug: str,
) -> pathlib.Path:
    timestamp_for_file = now.strftime("%Y_%m_%d_%H_%M_%S")
    return (
        output_root
        / work_item
        / f"{timestamp_for_file}_{slug_upper_underscore(slug)}.md"
    )


def _frontmatter_line(name: str, value: str) -> str:
    return f"{name}: {value}\n" if value else f"{name}:\n"


def render_execution_content(
    execution_id: str,
    prompt_id: str,
    work_item: str,
    status: str,
    rerun_of: str,
    pr: str,
    commit: str,
    created_at: str,
    agent: str = "",
    instruction_source: str = "",
    session_transcript: str = "",
) -> str:
    optional_fields = "".join(
        f"{field}: {frontmatter_migration.render_safe_scalar(value)}\n"
        for field, value in (
            ("agent", agent),
            ("instruction_source", instruction_source),
            ("session_transcript", session_transcript),
        )
        if value
    )
    return (
        "---\n"
        f"execution_id: {execution_id}\n"
        f"prompt_id: {prompt_id}\n"
        f"work_item: {work_item}\n"
        f"status: {status}\n"
        + _frontmatter_line("rerun_of", rerun_of)
        + _frontmatter_line("pr", pr)
        + _frontmatter_line("commit", commit)
        + f"created_at: {created_at}\n"
        + optional_fields
        + "---\n\n"
        "# Summary\n\n"
        "TODO: Briefly summarize the intended prompt-driven work.\n\n"
        "# Result\n\n"
        "TODO: Fill in what happened.\n\n"
        "# Validation\n\n"
        "TODO: List tests or checks run.\n\n"
        "# Follow-up\n\n"
        "TODO: List deferred work.\n"
    )


def parse_front_matter_fields(path: pathlib.Path) -> dict[str, str]:
    return prompt_workflow_records.parse_front_matter_fields(path)


def find_matching_execution_records(
    project_root: str,
    prompt_id: str,
    output_root: str,
) -> list[tuple[pathlib.Path, str]]:
    result = prompt_workflow_queries.check_execution(
        project_root=project_root,
        prompt_id=prompt_id,
        output_root=output_root,
    )
    return [(record.path, record.status) for record in result.records]


def _replace_or_insert_frontmatter_field(
    text: str,
    field: str,
    value: str,
    *,
    insert_after: str | None = None,
) -> str:
    """Replace a YAML frontmatter field, or insert it after another field.

    Only operates on the leading frontmatter block (between the first pair of
    ``---`` delimiters) to avoid matching field names that appear in the body.
    Matches ``field:`` with or without a trailing space so both empty and
    non-empty field values are handled correctly.
    """
    fm_match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if fm_match is None:
        return text
    fm_text = fm_match.group(1)
    fm_start, fm_end = fm_match.start(1), fm_match.end(1)

    pattern = re.compile(rf"^{re.escape(field)}:.*$", re.MULTILINE)
    if pattern.search(fm_text):
        new_fm = pattern.sub(lambda _match: f"{field}: {value}", fm_text)
        return text[:fm_start] + new_fm + text[fm_end:]
    if insert_after is not None:
        anchor = re.compile(rf"^({re.escape(insert_after)}:.*$)", re.MULTILINE)
        new_fm = anchor.sub(
            lambda match: f"{match.group(1)}\n{field}: {value}", fm_text, count=1
        )
        return text[:fm_start] + new_fm + text[fm_end:]
    return text


def _set_frontmatter_field(
    text: str, field: str, value: str, *, anchors: tuple[str, ...]
) -> str:
    """Replace ``field``, or insert it after the first anchor that works.

    Raises ``ValueError`` instead of silently no-opping when neither the field
    nor any anchor exists, so a caller never reports success on an unchanged
    file.
    """
    written = re.compile(rf"^{re.escape(field)}: {re.escape(value)}$", re.MULTILINE)
    for anchor in anchors:
        new_text = _replace_or_insert_frontmatter_field(
            text, field, value, insert_after=anchor
        )
        fm_match = re.match(r"^---\n(.*?)\n---\n", new_text, re.DOTALL)
        if fm_match is not None and written.search(fm_match.group(1)):
            return new_text
    raise ValueError(
        f"could not write {field}: no existing {field}: field and none of "
        f"{', '.join(anchors)} to insert after"
    )


def _require_single_line(parser: argparse.ArgumentParser, flag: str, value: str):
    if not value.strip() or "\n" in value or "\r" in value:
        parser.error(f"{flag} must be a non-empty single-line value")


def find_execution_record_by_id(
    project_root: str,
    execution_id: str,
    output_root: str = "project/executions",
) -> list[prompt_workflow_records.ExecutionRecord]:
    """Return all execution records whose ``execution_id`` matches."""
    records = prompt_workflow_records.load_execution_records(project_root, output_root)
    return [r for r in records if r.execution_id == execution_id]


class SessionTranscriptWriteError(Exception):
    """The frontmatter surgical edit could not place ``session_transcript:``."""


def write_session_transcript_field(path: pathlib.Path, host_id: str) -> None:
    """Set an execution record's ``session_transcript:`` field to the
    canonical ``claude-app:<host_id>`` pointer.

    Used by ``lrh sessions link`` (PROP-LRH-SESSION-ARCHIVE-SYNC Stage 2) to
    promote a resolved child id to its host-keyed pointer once the archive
    harvest has made that resolution authoritative. Reuses the same
    frontmatter-surgical edit ``update-execution`` uses for this field --
    including its ``insert_after="commit"`` anchor, since ``commit:`` is
    always present in the base execution-record template
    (``render_execution_content``) even on records that never had
    ``session_transcript:`` written. Without that anchor, a record missing
    the field would silently no-op: ``_replace_or_insert_frontmatter_field``
    returns the text unchanged when neither the field nor an anchor is
    found, so the caller would report success on a file it never touched.
    """

    text = path.read_text(encoding="utf-8")
    new_value = f"claude-app:{host_id}"
    new_text = _replace_or_insert_frontmatter_field(
        text, "session_transcript", new_value, insert_after="commit"
    )
    if f"session_transcript: {new_value}" not in new_text:
        raise SessionTranscriptWriteError(
            f"{path}: could not write session_transcript -- no existing "
            "session_transcript: field and no commit: anchor to insert "
            "after; the file's frontmatter may be malformed"
        )
    path.write_text(new_text, encoding="utf-8")


def run_prompt_cli(argv: list[str], *, prog: str = "lrh prompt") -> int:
    parser = argparse.ArgumentParser(prog=prog, description="Prompt workflow helpers.")
    subparsers = parser.add_subparsers(dest="prompt_command")

    label_parser = subparsers.add_parser(
        "label",
        help="Generate a prompt ID and suggested execution record path.",
    )
    label_parser.add_argument("--work-item", default="AD_HOC")
    label_parser.add_argument("--slug", required=True)
    label_parser.add_argument("--project-root", default=".")
    label_parser.add_argument("--output-root", default="project/executions")

    record_parser = subparsers.add_parser(
        "record-execution",
        help="Create execution-record markdown files.",
    )
    record_parser.add_argument("--prompt-id", required=True)
    record_parser.add_argument("--work-item", default="AD_HOC")
    record_parser.add_argument("--slug", required=True)
    record_parser.add_argument(
        "--status",
        default="planned",
        choices=sorted(VALID_STATUSES),
    )
    record_parser.add_argument("--rerun-of", default="")
    record_parser.add_argument("--pr", default="")
    record_parser.add_argument("--commit", default="")
    record_parser.add_argument(
        "--agent",
        default=None,
        help="Execution backend (e.g. claude_app, codex_app, codex_cloud, "
        "manual). Omitted from the record when not given; no default is assumed.",
    )
    record_parser.add_argument(
        "--instruction-source",
        default=None,
        help="Instruction-phase artifact: a repo-relative path, URL, or short "
        "description. Omitted from the record when not given.",
    )
    record_parser.add_argument(
        "--session-transcript",
        default=None,
        help="Session pointer such as claude-app:<host-uuid-stem>, or the "
        "sentinel 'pending' or 'none'. Omitted from the record when not given.",
    )
    record_parser.add_argument("--project-root", default=".")
    record_parser.add_argument("--output-root", default="project/executions")
    record_parser.add_argument("--dry-run", action="store_true")
    record_parser.add_argument("--force", action="store_true")

    check_parser = subparsers.add_parser(
        "check-execution",
        help="Check whether execution records already exist for a prompt ID or slug.",
        description=(
            "Two authoritative lookup modes: --prompt-id is the exact "
            "structured lookup for prompt soft idempotence; --slug is the "
            "pre-mint trailing-segment filename search authorized by "
            "DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT for the case where no "
            "prompt ID exists yet to look up exactly. Exactly one of the "
            "two must be given. Exploratory (non-slug, non-exact) search "
            "must never drive blocking or rerun decisions."
        ),
    )
    check_parser.add_argument("--prompt-id", default=None)
    check_parser.add_argument(
        "--slug",
        default=None,
        help="Pre-mint slug idempotence check (mutually exclusive with --prompt-id).",
    )
    check_parser.add_argument(
        "--work-item",
        default="AD_HOC",
        help="Execution bucket to search. Only applies with --slug; ignored "
        "with --prompt-id, which searches every bucket.",
    )
    check_parser.add_argument(
        "--no-remote",
        action="store_true",
        help="With --slug, skip cross-PR/fork discovery; local checkout only.",
    )
    check_parser.add_argument("--project-root", default=".")
    check_parser.add_argument("--output-root", default="project/executions")

    update_parser = subparsers.add_parser(
        "update-execution",
        help="Update an in-progress execution record to landed.",
    )
    update_parser.add_argument("--execution-id", required=True)
    update_parser.add_argument(
        "--status",
        required=True,
        choices=["landed"],
        help="Target status (only 'landed' is supported).",
    )
    update_parser.add_argument("--pr", default=None)
    update_parser.add_argument("--commit", default=None)
    update_parser.add_argument("--session-transcript", default=None)
    update_parser.add_argument(
        "--agent",
        default=None,
        help="Set or replace the record's agent: field.",
    )
    update_parser.add_argument(
        "--instruction-source",
        default=None,
        help="Set or replace the record's instruction_source: field.",
    )
    update_parser.add_argument("--project-root", default=".")
    update_parser.add_argument("--output-root", default="project/executions")

    session_parser = subparsers.add_parser(
        "record-session-alias",
        help=(
            "Record a host/child Claude Code session identity observation "
            "in project/sessions/index.jsonl (PROP-LRH-SESSION-ARCHIVE-SYNC "
            "Stage 1 minimal index)."
        ),
    )
    session_parser.add_argument(
        "--host-id",
        required=True,
        help="Host session id, local_ prefix already stripped.",
    )
    session_parser.add_argument(
        "--child-id",
        default=None,
        help=(
            "Child SDK session id alias for this host id. Omit when the "
            "host id was resolved cross-session (e.g. from list_sessions, "
            "matched by PR or picked by the user) -- pairing it with the "
            "current window's child id would record a false alias."
        ),
    )
    session_parser.add_argument("--title", default=None)
    session_parser.add_argument("--pr", default=None)
    session_parser.add_argument("--branch", default=None)
    session_parser.add_argument(
        "--written-branch",
        dest="written_branches",
        action="append",
        default=None,
        help=(
            "Repeatable. Records an additional branch this session wrote "
            "to. The previous branch is added automatically when --branch "
            "changes."
        ),
    )
    session_parser.add_argument("--project-root", default=".")

    args = parser.parse_args(argv)
    if args.prompt_command is None:
        parser.error("prompt requires a subcommand (try: lrh prompt label)")

    if args.prompt_command == "check-execution":
        # Presence, not truthiness: `--slug ""` (or `--prompt-id ""`) is
        # "provided but invalid," and must fall through to the specific
        # validator below (normalize_slug's own error) rather than being
        # treated the same as "not provided at all" purely because an
        # empty string is falsy.
        if (args.prompt_id is None) == (args.slug is None):
            parser.error(
                "check-execution requires exactly one of --prompt-id or --slug"
            )

        if args.slug is not None:
            try:
                slug = normalize_slug(args.slug)
                work_item = normalize_work_item(args.work_item)
            except ValueError as error:
                parser.error(str(error))
            try:
                slug_result = prompt_workflow_slug.check_slug(
                    project_root=args.project_root,
                    slug=slug,
                    work_item=work_item,
                    output_root=args.output_root,
                    include_remote=not args.no_remote,
                )
            except prompt_workflow_slug.SlugCheckError as error:
                print(f"error: {error}", file=sys.stderr)
                return 3
            print(prompt_workflow_slug.format_text_result(slug_result), end="")
            return slug_result.exit_code

        result = prompt_workflow_queries.check_execution(
            project_root=args.project_root,
            prompt_id=args.prompt_id,
            output_root=args.output_root,
        )
        for record in result.records:
            print(f"{record.path.as_posix()}\tstatus={record.status}")
        if result.exit_code == 1:
            print("No execution records found for prompt_id.", file=sys.stderr)
        if result.exit_code == 2:
            print(
                "Ambiguous: multiple execution records found; human review required.",
                file=sys.stderr,
            )
        return result.exit_code

    if args.prompt_command == "update-execution":
        if args.commit is None:
            parser.error("--commit is required when --status landed")
        for flag, value in (
            ("--agent", args.agent),
            ("--instruction-source", args.instruction_source),
            ("--session-transcript", args.session_transcript),
        ):
            if value is not None:
                _require_single_line(parser, flag, value)
        matches = find_execution_record_by_id(
            args.project_root,
            args.execution_id,
            args.output_root,
        )
        if not matches:
            print(
                f"No execution record found with execution_id: {args.execution_id}",
                file=sys.stderr,
            )
            return 1
        if len(matches) > 1:
            print(
                f"Multiple records found for execution_id: {args.execution_id}",
                file=sys.stderr,
            )
            for m in matches:
                print(f"  {m.path.as_posix()}", file=sys.stderr)
            return 2
        record = matches[0]
        if record.status != "in_progress":
            print(
                f"Cannot update status from '{record.status}' to 'landed': "
                "only in_progress → landed is supported.",
                file=sys.stderr,
            )
            return 1
        text = record.path.read_text(encoding="utf-8")
        updates: list[tuple[str, str, tuple[str, ...]]] = [
            ("status", args.status, ("execution_id",)),
        ]
        if args.pr is not None:
            updates.append(("pr", args.pr, ("rerun_of", "status")))
        updates.append(("commit", args.commit, ("pr", "rerun_of", "status")))
        for field, value, anchors in (
            (
                "session_transcript",
                args.session_transcript,
                ("commit", "pr", "status"),
            ),
            (
                "instruction_source",
                args.instruction_source,
                ("created_at", "commit", "status"),
            ),
            ("agent", args.agent, ("created_at", "commit", "status")),
        ):
            if value is not None:
                updates.append(
                    (
                        field,
                        frontmatter_migration.render_safe_scalar(value.strip()),
                        anchors,
                    )
                )
        try:
            for field, value, anchors in updates:
                text = _set_frontmatter_field(text, field, value, anchors=anchors)
        except ValueError as error:
            print(f"error: {record.path.as_posix()}: {error}", file=sys.stderr)
            return 1
        record.path.write_text(text, encoding="utf-8")
        print(f"updated: {record.path.as_posix()}")
        return 0

    if args.prompt_command == "record-session-alias":
        updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        )
        path = prompt_workflow_sessions.record_session_observation(
            args.project_root,
            host_id=args.host_id,
            child_id=args.child_id,
            title=args.title,
            pr=args.pr,
            branch=args.branch,
            written_branches=args.written_branches,
            updated_at=updated_at,
        )
        print(f"recorded: {path.as_posix()}")
        return 0

    try:
        slug = normalize_slug(args.slug)
        work_item = normalize_work_item(args.work_item)
    except ValueError as error:
        parser.error(str(error))

    # UTC, not local time: filenames (timestamp_for_file/timestamp_for_id
    # below) are offset-free, so lexicographic sort order only matches true
    # chronological order if this instant is never converted to the host's
    # local timezone first.
    now = datetime.datetime.now(datetime.timezone.utc)
    output_root = resolve_output_root(args.project_root, args.output_root)

    if args.prompt_command == "label":
        prompt_id = build_prompt_label(now, work_item, slug)
        suggested_file = suggested_execution_path(now, output_root, work_item, slug)
        print(f"prompt_id: {prompt_id}")
        print(f"execution_dir: {(output_root / work_item).as_posix()}")
        print(f"suggested_execution_file: {suggested_file.as_posix()}")
        return 0

    timestamp_for_id = now.strftime("%Y_%m_%d_%H_%M_%S")
    execution_id = f"{timestamp_for_id}_{slug_upper_underscore(slug)}"
    output_root_resolved = output_root.resolve()
    execution_dir = (output_root_resolved / work_item).resolve()
    if (
        execution_dir != output_root_resolved
        and output_root_resolved not in execution_dir.parents
    ):
        parser.error(
            f"resolved execution directory escapes output-root: {execution_dir}"
        )
    output_file = execution_dir / f"{execution_id}.md"

    for flag, value in (
        ("--agent", args.agent),
        ("--instruction-source", args.instruction_source),
        ("--session-transcript", args.session_transcript),
    ):
        if value is not None:
            _require_single_line(parser, flag, value)

    content = render_execution_content(
        execution_id=execution_id,
        prompt_id=args.prompt_id,
        work_item=work_item,
        status=args.status,
        rerun_of=args.rerun_of,
        pr=args.pr,
        commit=args.commit,
        created_at=now.isoformat(timespec="seconds"),
        agent=(args.agent or "").strip(),
        instruction_source=(args.instruction_source or "").strip(),
        session_transcript=(args.session_transcript or "").strip(),
    )

    if args.dry_run:
        print(f"output_file: {output_file.as_posix()}")
        print(content, end="")
        return 0

    execution_dir.mkdir(parents=True, exist_ok=True)
    if output_file.exists() and not args.force:
        parser.error(f"output file already exists: {output_file}")

    output_file.write_text(content, encoding="utf-8")
    print(f"wrote: {output_file.as_posix()}")
    return 0

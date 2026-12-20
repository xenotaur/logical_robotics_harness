"""Assemble a steward snapshot (schema v1) from the steward's input files.

``lrh steward snapshot build`` joins the pieces the steward skill already has:
the app's session list, ``lrh steward evidence`` and ``lrh steward scan``
batch output, the steward inbox, a judgments file and ``threads.yaml``. The
input formats and the field-by-field mapping are documented in
``docs/reference/schemas/steward-snapshot.md`` ("Snapshot build").

Build is a pure function of its inputs: it makes no network, git or ``gh``
calls. Facts come only from the input files, and every judgment (lifecycle,
triage, ask, parked, done and the rest) comes only from the judgments file.
A session the steward has not judged is written as ``working`` with
``triage: untriaged``.

This module assembles and checks. Writing (stdout, ``--out``, or a store's
``snapshots/``) is done by :func:`write_out` and :func:`write_store`.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import datetime
import json
import os
import pathlib
import re
import tempfile
import typing

from lrh import steward_snapshot, steward_threads, steward_workflow
from lrh import version as lrh_version

Finding = steward_snapshot.Finding

#: ``sources[].name`` for each input, in the order they are listed.
SOURCE_NAMES = {
    "sessions": "app.list_sessions",
    "evidence": "lrh.steward.evidence",
    "scan": "lrh.steward.scan",
    "inbox": "triage/inbox.md",
    "judgments": "judgments",
    "threads": "threads.yaml",
}

#: Judgment fields copied onto a session, in output order.
JUDGMENT_FIELDS = (
    "ask",
    "parked",
    "done",
    "close_log_row",
    "next_step",
    "task_done",
    "work_remains",
    "verified",
)
_JUDGMENT_OBJECTS = ("ask", "parked", "done", "work_remains", "verified")
_JUDGMENT_TEXT = ("close_log_row", "next_step")

#: Session-list fields copied onto a session, in output order.
LIST_FIELDS = ("app_state", "sidebar_group", "last_activity_at", "repo", "branch")
_LIST_TEXT_FIELDS = ("folder", "app_state")

LATEST_NAME = "latest.json"

_WORK_ITEM_RE = re.compile(r"WI-[A-Z0-9-]+")
_RECORD_SEGMENT_RE = re.compile(r"(?:^|/)executions/([^/]+)/")
_PR_URL_RE = re.compile(
    r"^https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/([1-9][0-9]*)"
    r"(?:[/?#].*)?$"
)
_SESSION_ID_RE = re.compile(r"local_[A-Za-z0-9_-]+")


class BuildError(Exception):
    """A write or usage failure (the CLI's exit code 2); the message is shown."""


@dataclasses.dataclass(frozen=True)
class InputReport:
    """One input file's validation result."""

    path: str
    errors: list[Finding]
    warnings: list[Finding]


@dataclasses.dataclass
class Inputs:
    """Parsed input files and the paths they were read from (for reports).

    ``evidence``, ``scan``, ``inbox`` and ``judgments`` are ``None`` when the
    option was not given. ``inbox`` holds the file's text.
    """

    sessions: typing.Any
    threads: typing.Any
    evidence: typing.Any = None
    scan: typing.Any = None
    inbox: str | None = None
    judgments: typing.Any = None
    paths: dict[str, str] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class BuildResult:
    """The outcome of :func:`build`.

    ``input_reports`` is set and ``snapshot`` is ``None`` when an input is
    invalid. ``snapshot_errors`` is non-empty when the assembled snapshot
    failed validation. ``warnings`` are the build's own and the resolver's
    warnings; ``snapshot_warnings`` are the D1 validator's.
    """

    snapshot: dict[str, typing.Any] | None = None
    input_reports: list[InputReport] = dataclasses.field(default_factory=list)
    snapshot_errors: list[Finding] = dataclasses.field(default_factory=list)
    snapshot_warnings: list[Finding] = dataclasses.field(default_factory=list)
    warnings: list[Finding] = dataclasses.field(default_factory=list)
    unjudged: int = 0

    @property
    def inputs_invalid(self) -> bool:
        return any(report.errors for report in self.input_reports)

    @property
    def valid(self) -> bool:
        return (
            self.snapshot is not None
            and not self.inputs_invalid
            and not self.snapshot_errors
        )


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_json(path: pathlib.Path) -> typing.Any:
    """Read a JSON input with the D1 loader (NaN and Infinity are rejected).

    Raises:
        steward_snapshot.LoadError: Unreadable, or not valid JSON.
    """
    return steward_snapshot.load_snapshot(path)


def load_text(path: pathlib.Path) -> str:
    """Read a text input such as ``inbox.md``.

    Raises:
        steward_snapshot.LoadError: The file cannot be read as UTF-8.
    """
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise steward_snapshot.LoadError(f"could not read {path}: {err}") from err


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


class _Report:
    def __init__(self) -> None:
        self.errors: list[Finding] = []
        self.warnings: list[Finding] = []

    def error(self, code: str, location: str, message: str) -> None:
        self.errors.append(Finding(code, location, message))


def validate_sessions(data: typing.Any) -> tuple[list[Finding], list[Finding]]:
    """The session list: D3's session facts plus ``fetched_at`` and a few fields."""
    errors, warnings = steward_threads.validate_facts(data)
    if not isinstance(data, dict):
        return errors, warnings
    report = _Report()
    fetched_at = data.get("fetched_at")
    if fetched_at is None:
        report.error("missing_field", "fetched_at", "fetched_at is required")
    elif steward_snapshot.parse_timestamp(fetched_at) is None:
        report.error(
            "timestamp",
            "fetched_at",
            f"{fetched_at!r} is not an ISO-8601 date-time with a Z or +HH:MM offset",
        )
    sessions = data.get("sessions")
    if isinstance(sessions, list):
        for index, session in enumerate(sessions):
            if not isinstance(session, dict):
                continue
            for field in _LIST_TEXT_FIELDS:
                value = session.get(field)
                if value is not None and not isinstance(value, str):
                    report.error(
                        "wrong_type", f"sessions[{index}].{field}", "must be a string"
                    )
    return errors + report.errors, warnings


def validate_judgments(
    data: typing.Any, session_ids: typing.Collection[str]
) -> tuple[list[Finding], list[Finding]]:
    """Types and vocabulary of the judgments file.

    Every judged session must be in the session list. Deeper checks (an
    ask's kind, a done reason, a parked trigger) are left to the snapshot
    validator, which runs on the assembled snapshot.
    """
    report = _Report()
    if not isinstance(data, dict):
        report.error("wrong_type", "$", "the judgments file must be an object")
        return report.errors, report.warnings
    judged = data.get("sessions")
    if judged is not None:
        if not isinstance(judged, dict):
            report.error("wrong_type", "sessions", "must be an object keyed by id")
        else:
            for session_id, judgment in judged.items():
                _check_judgment(session_id, judgment, session_ids, report)
    for field in ("user_actions", "ready_to_start"):
        value = data.get(field)
        if value is not None and not isinstance(value, list):
            report.error("wrong_type", field, "must be a list")
    return report.errors, report.warnings


def _check_judgment(
    session_id: str,
    judgment: typing.Any,
    session_ids: typing.Collection[str],
    report: _Report,
) -> None:
    where = f"sessions[{session_id!r}]"
    if session_id not in session_ids:
        report.error(
            "unknown_session",
            where,
            f"judgment for {session_id!r}, which is not in the session list",
        )
    if not isinstance(judgment, dict):
        report.error("wrong_type", where, "must be an object")
        return
    lifecycle = judgment.get("lifecycle")
    if lifecycle is None:
        report.error("missing_field", f"{where}.lifecycle", "lifecycle is required")
    elif lifecycle not in steward_snapshot.LIFECYCLES:
        report.error(
            "vocabulary",
            f"{where}.lifecycle",
            f"{lifecycle!r} is not one of: {', '.join(steward_snapshot.LIFECYCLES)}",
        )
    triage = judgment.get("triage")
    if triage is not None and triage not in steward_snapshot.TRIAGE_VALUES:
        report.error(
            "vocabulary",
            f"{where}.triage",
            f"{triage!r} is not one of: {', '.join(steward_snapshot.TRIAGE_VALUES)}",
        )
    for field in _JUDGMENT_OBJECTS:
        value = judgment.get(field)
        if value is not None and not isinstance(value, dict):
            report.error("wrong_type", f"{where}.{field}", "must be an object")
    for field in _JUDGMENT_TEXT:
        value = judgment.get(field)
        if value is not None and not isinstance(value, str):
            report.error("wrong_type", f"{where}.{field}", "must be a string")
    task_done = judgment.get("task_done")
    if task_done is not None and not isinstance(task_done, bool):
        report.error("wrong_type", f"{where}.task_done", "must be true or false")


def validate_entries(data: typing.Any) -> tuple[list[Finding], list[Finding]]:
    """An evidence or scan file: a JSON list of objects keyed by ``session_id``.

    The single object these commands print without ``--input`` is not a
    list, so it is an error here.
    """
    report = _Report()
    if not isinstance(data, list):
        report.error(
            "not_a_list",
            "$",
            "must be the JSON list that --input FILE --format json prints",
        )
        return report.errors, report.warnings
    seen: set[str] = set()
    for index, entry in enumerate(data):
        where = f"[{index}]"
        if not isinstance(entry, dict):
            report.error("wrong_type", where, "must be an object")
            continue
        session_id = entry.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            report.error(
                "missing_field", f"{where}.session_id", "session_id is required"
            )
        elif session_id in seen:
            report.error(
                "duplicate_session",
                f"{where}.session_id",
                f"session {session_id!r} appears more than once",
            )
        else:
            seen.add(session_id)
    return report.errors, report.warnings


def validate_inputs(inputs: Inputs) -> list[InputReport]:
    """Validate every input that was given, in source order."""
    reports = [
        InputReport(
            inputs.paths.get("sessions", "sessions"),
            *validate_sessions(inputs.sessions),
        )
    ]
    session_ids = _listed_ids(inputs.sessions)
    # A file that was given is validated even when it parsed to JSON null,
    # so `null` is an invalid input rather than an omitted one.
    for name in ("evidence", "scan"):
        data = getattr(inputs, name)
        if data is not None or name in inputs.paths:
            reports.append(
                InputReport(inputs.paths.get(name, name), *validate_entries(data))
            )
    if inputs.judgments is not None or "judgments" in inputs.paths:
        reports.append(
            InputReport(
                inputs.paths.get("judgments", "judgments"),
                *validate_judgments(inputs.judgments, session_ids),
            )
        )
    reports.append(
        InputReport(
            inputs.paths.get("threads", "threads"),
            *steward_snapshot.validate_threads(inputs.threads),
        )
    )
    return reports


def _listed_ids(sessions: typing.Any) -> set[str]:
    if not isinstance(sessions, dict) or not isinstance(sessions.get("sessions"), list):
        return set()
    return {
        entry["session_id"]
        for entry in sessions["sessions"]
        if isinstance(entry, dict) and isinstance(entry.get("session_id"), str)
    }


# ---------------------------------------------------------------------------
# Mapping helpers
# ---------------------------------------------------------------------------


def pr_key(url: object) -> str | None:
    """``owner/repo#n`` for a GitHub pull-request URL, else ``None``."""
    if not isinstance(url, str):
        return None
    match = _PR_URL_RE.match(url)
    if match is None:
        return None
    owner, repo, number = match.groups()
    return f"{owner}/{repo}#{number}"


def record_work_items(evidence_entry: dict[str, typing.Any]) -> list[str]:
    """Work item ids from an evidence entry's matched execution-record paths.

    Only a ``project/executions/<segment>/`` segment that is a work item id
    counts, so ``AD_HOC`` and any other bucket are ignored.
    """
    records = evidence_entry.get("records")
    if not isinstance(records, dict):
        return []
    items = records.get("items")
    found: list[str] = []
    for item in items if isinstance(items, list) else []:
        path = item.get("path") if isinstance(item, dict) else None
        if not isinstance(path, str):
            continue
        match = _RECORD_SEGMENT_RE.search(path)
        if match and _WORK_ITEM_RE.fullmatch(match.group(1)):
            if match.group(1) not in found:
                found.append(match.group(1))
    return found


def _merge_unique(first: list[str], second: list[str]) -> list[str]:
    merged = list(first)
    for item in second:
        if item not in merged:
            merged.append(item)
    return merged


def _scan_strings(findings: object) -> list[str]:
    out: list[str] = []
    for finding in findings if isinstance(findings, list) else []:
        if isinstance(finding, dict):
            code = finding.get("code")
            detail = finding.get("detail")
            out.append(f"{code}: {detail}" if detail else str(code))
    return out


def inbox_rows(
    text: str, session_ids: typing.Sequence[str]
) -> tuple[dict[str, list[str]], list[dict[str, str]], list[Finding]]:
    """Open inbox row ids per session, the rows naming no session, and warnings.

    Reads the first table whose first column is ``ID``, matching columns by
    case-insensitive header prefix exactly as ``lrh steward inbox add`` does.
    Only rows whose ``Status`` is ``open`` (any case, outer spaces ignored)
    count. A row is placed on every listed session id its ``Source`` or
    ``Where`` cell names; a row that names none becomes an ``inbox_items``
    entry instead.
    """
    header, rows = steward_workflow.read_table(text, "id")
    warnings: list[Finding] = []
    placed: dict[str, list[str]] = {}
    unplaced: list[dict[str, str]] = []
    if not header:
        warnings.append(
            Finding("inbox_no_table", "$", "no table whose first column is ID")
        )
        return placed, unplaced, warnings
    status_col = steward_workflow.column(header, "status")
    if status_col is None:
        warnings.append(
            Finding(
                "inbox_no_status",
                "$",
                "the inbox table has no Status column, so no row is open",
            )
        )
        return placed, unplaced, warnings
    cells_to_read = [
        col
        for col in (
            steward_workflow.column(header, "source"),
            steward_workflow.column(header, "where"),
        )
        if col is not None
    ]
    listed = set(session_ids)
    for index, cells in enumerate(rows):
        row_id = cells[0].strip() if cells else ""
        status = cells[status_col] if status_col < len(cells) else ""
        if status.strip().lower() != "open":
            continue
        if not row_id:
            warnings.append(
                Finding("inbox_no_id", f"rows[{index}]", "open row has no ID")
            )
            continue
        named: list[str] = []
        for col in cells_to_read:
            if col < len(cells):
                for found in _SESSION_ID_RE.findall(cells[col]):
                    if found in listed and found not in named:
                        named.append(found)
        if not named:
            warnings.append(
                Finding(
                    "inbox_unplaced",
                    f"rows[{index}]",
                    f"open row {row_id} names no listed session",
                )
            )
            unplaced.append(_inbox_item(row_id, header, cells))
            continue
        for session_id in named:
            ids = placed.setdefault(session_id, [])
            if row_id not in ids:
                ids.append(row_id)
    return placed, unplaced, warnings


def _inbox_item(row_id: str, header: list[str], cells: list[str]) -> dict[str, str]:
    """An ``inbox_items`` entry: the row's id and its non-empty cells.

    ``where`` is the ``Where`` cell, or the ``Source`` cell when that is empty.
    """

    def cell(name: str) -> str:
        col = steward_workflow.column(header, name)
        return cells[col].strip() if col is not None and col < len(cells) else ""

    item = {"id": row_id}
    for field, value in (
        ("destination", cell("destination")),
        ("text", cell("item")),
        ("where", cell("where") or cell("source")),
    ):
        if value:
            item[field] = value
    return item


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def format_now(now: datetime.datetime) -> str:
    """The build time as a snapshot timestamp (UTC, whole seconds)."""
    return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def snapshot_file_name(generated_at: str) -> str:
    """``<YYYYMMDDTHHMMSSZ>.json`` in UTC, the same format as run ids."""
    parsed = steward_snapshot.parse_timestamp(generated_at)
    if parsed is None:
        raise BuildError(f"generated_at {generated_at!r} is not a timestamp")
    stamp = parsed.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}.json"


def build(
    inputs: Inputs,
    *,
    generated_at: str,
    run_id: str | None = None,
    steward_session: str | None = None,
) -> BuildResult:
    """Validate the inputs, assemble a snapshot and validate it.

    ``generated_at`` must already be a valid snapshot timestamp.
    """
    result = BuildResult()
    result.input_reports = validate_inputs(inputs)
    if result.inputs_invalid:
        return result
    for report in result.input_reports:
        result.warnings.extend(report.warnings)

    listed = inputs.sessions["sessions"]
    session_ids = [entry["session_id"] for entry in listed]
    listed_set = set(session_ids)
    evidence = _by_session(inputs.evidence, "evidence", listed_set, result)
    scan = _by_session(inputs.scan, "scan", listed_set, result)
    inbox: dict[str, list[str]] = {}
    inbox_items: list[dict[str, str]] = []
    if inputs.inbox is not None:
        inbox, inbox_items, inbox_warnings = inbox_rows(inputs.inbox, session_ids)
        result.warnings.extend(inbox_warnings)
    judgments = inputs.judgments or {}
    judged = judgments.get("sessions") or {}

    prs: dict[str, dict[str, typing.Any]] = {}
    conflicts: set[str] = set()
    sessions: list[dict[str, typing.Any]] = []
    facts: list[dict[str, typing.Any]] = []
    for index, entry in enumerate(listed):
        session_id = entry["session_id"]
        out, fact = _map_session(
            index,
            entry,
            evidence=evidence.get(session_id) if inputs.evidence is not None else None,
            evidence_given=inputs.evidence is not None,
            scan=scan.get(session_id) if inputs.scan is not None else None,
            scan_given=inputs.scan is not None,
            inbox=inbox.get(session_id, []),
            judgment=judged.get(session_id),
            prs=prs,
            conflicts=conflicts,
            checked_at=generated_at,
            result=result,
        )
        sessions.append(out)
        facts.append(fact)
        if session_id not in judged:
            result.unjudged += 1
    _map_scan_prs(scan, sessions, prs, conflicts, generated_at, result)
    _drop_conflicting_prs(conflicts, prs, sessions)

    resolution = steward_threads.resolve(inputs.threads, {"sessions": facts})
    result.warnings.extend(resolution.warnings)
    for out, assignment in zip(sessions, resolution.sessions):
        out["thread"] = assignment.thread

    snapshot: dict[str, typing.Any] = {
        "schema": steward_snapshot.SNAPSHOT_SCHEMA,
        "schema_version": steward_snapshot.SNAPSHOT_SCHEMA_VERSION,
        "generated_at": generated_at,
        "generator": {
            "kind": "lrh-steward",
            "tool_version": lrh_version.get_installed_version(),
            "run_id": run_id,
            "steward_session": steward_session,
        },
        "sources": _sources(inputs, generated_at),
        "threads": [_thread_copy(thread) for thread in inputs.threads["threads"]],
        "user_actions": copy.deepcopy(judgments.get("user_actions") or []),
        "sessions": [_ordered_session(out) for out in sessions],
        "prs": prs,
        "ready_to_start": copy.deepcopy(judgments.get("ready_to_start") or []),
    }
    if inputs.inbox is not None:
        snapshot["inbox_items"] = inbox_items
    result.snapshot = snapshot
    errors, warnings = steward_snapshot.validate_snapshot(snapshot)
    result.snapshot_errors = errors
    result.snapshot_warnings = warnings
    return result


def _by_session(
    data: typing.Any, name: str, listed: set[str], result: BuildResult
) -> dict[str, dict[str, typing.Any]]:
    """Index an evidence or scan list by session, warning on unlisted ones."""
    indexed: dict[str, dict[str, typing.Any]] = {}
    if data is None:
        return indexed
    for index, entry in enumerate(data):
        session_id = entry["session_id"]
        if session_id not in listed:
            result.warnings.append(
                Finding(
                    "unlisted_session",
                    f"{name}[{index}]",
                    f"{name} entry for {session_id!r}, which is not in the "
                    "session list",
                )
            )
            continue
        indexed[session_id] = entry
    return indexed


def _map_session(
    index: int,
    entry: dict[str, typing.Any],
    *,
    evidence: dict[str, typing.Any] | None,
    evidence_given: bool,
    scan: dict[str, typing.Any] | None,
    scan_given: bool,
    inbox: list[str],
    judgment: dict[str, typing.Any] | None,
    prs: dict[str, dict[str, typing.Any]],
    conflicts: set[str],
    checked_at: str,
    result: BuildResult,
) -> tuple[dict[str, typing.Any], dict[str, typing.Any]]:
    """One snapshot session (without its thread) and its resolver facts."""
    session_id = entry["session_id"]
    where = f"sessions[{index}]"
    out: dict[str, typing.Any] = {"session_id": session_id, "title": entry["title"]}
    for field in LIST_FIELDS:
        if entry.get(field) is not None:
            out[field] = entry[field]
    work_items = _merge_unique([], list(entry.get("work_items") or []))
    session_prs: list[str] = []

    if evidence_given and evidence is None:
        result.warnings.append(
            Finding("missing_evidence", where, f"no evidence entry for {session_id!r}")
        )
    if evidence is not None:
        status = evidence.get("folder_status")
        if status != "ok":
            result.warnings.append(
                Finding(
                    "evidence_status",
                    where,
                    f"evidence for {session_id!r} has folder_status {status!r}",
                )
            )
        repository = evidence.get("repository")
        name = repository.get("name") if isinstance(repository, dict) else None
        if "repo" not in out and isinstance(name, str) and name:
            out["repo"] = name
        key = _map_pr(evidence.get("pr"), where, prs, conflicts, checked_at, result)
        if key is not None:
            session_prs.append(key)
        work_items = _merge_unique(work_items, record_work_items(evidence))

    if scan_given and scan is None:
        result.warnings.append(
            Finding("missing_scan", where, f"no scan entry for {session_id!r}")
        )
    if scan is not None:
        status = scan.get("status")
        if status != "ok":
            result.warnings.append(
                Finding(
                    "scan_status",
                    where,
                    f"scan for {session_id!r} has status {status!r}",
                )
            )
        else:
            out["hard_stops"] = _scan_strings(scan.get("hard_stops"))
            out["review_flags"] = _scan_strings(scan.get("review_flags"))
        if "last_activity_at" not in out and scan.get("last_activity_at") is not None:
            out["last_activity_at"] = scan["last_activity_at"]

    if work_items:
        out["work_items"] = work_items
    if session_prs:
        out["prs"] = session_prs
    if inbox:
        out["inbox"] = list(inbox)

    judgment = judgment or {}
    out["lifecycle"] = judgment.get("lifecycle") or "working"
    out["triage"] = judgment.get("triage") or "untriaged"
    for field in JUDGMENT_FIELDS:
        if judgment.get(field) is not None:
            out[field] = copy.deepcopy(judgment[field])

    fact: dict[str, typing.Any] = {"session_id": session_id, "title": entry["title"]}
    for field in ("repo", "branch", "sidebar_group"):
        if out.get(field) is not None:
            fact[field] = out[field]
    fact["work_items"] = work_items
    for field in ("workstreams", "pr_authors"):
        if entry.get(field) is not None:
            fact[field] = list(entry[field])
    return out, fact


def _map_pr(
    pr: typing.Any,
    where: str,
    prs: dict[str, dict[str, typing.Any]],
    conflicts: set[str],
    checked_at: str,
    result: BuildResult,
) -> str | None:
    """Add a matched PR to ``prs``; return its key (``None`` when not matched)."""
    if not isinstance(pr, dict) or pr.get("status") != "matched":
        return None
    key = pr_key(pr.get("url"))
    if key is None:
        result.warnings.append(
            Finding("pr_url", f"{where}.pr", f"{pr.get('url')!r} is not a PR URL")
        )
        return None
    state = pr.get("state")
    head = pr.get("head_oid")
    if not (isinstance(state, str) and state and isinstance(head, str) and head):
        result.warnings.append(
            Finding(
                "pr_incomplete",
                f"{where}.pr",
                f"{key} has no state or head_oid, so it has no prs entry",
            )
        )
        return None
    seen = prs.get(key)
    if seen is None:
        prs[key] = {"state": state, "head_sha": head, "checked_at": checked_at}
    elif (seen["state"], seen["head_sha"]) != (state, head) and key not in conflicts:
        # Two sessions saw this PR differently. Keeping either observation
        # would publish a head that may be stale as freshly checked, so the
        # PR gets no entry at all.
        conflicts.add(key)
        result.warnings.append(
            Finding(
                "pr_conflict",
                f"{where}.pr",
                f"{key} is {state} at {head[:12]} here but {seen['state']} at "
                f"{seen['head_sha'][:12]} in an earlier session; it has no prs "
                "entry",
            )
        )
    return key


def _map_scan_prs(
    scan: dict[str, dict[str, typing.Any]],
    sessions: list[dict[str, typing.Any]],
    prs: dict[str, dict[str, typing.Any]],
    conflicts: set[str],
    checked_at: str,
    result: BuildResult,
) -> None:
    """Add the PRs each session acted on, as the transcript scan saw them.

    Runs after every session's evidence is mapped. The scan knows no head
    commit, so a PR only it saw gets ``head_sha: null``; an evidence entry is
    never replaced, and a PR dropped for conflicting evidence stays dropped.

    GitHub names ignore case and the scan keeps the case a command was typed
    in, so keys are matched without case and the first spelling seen is kept.
    """
    from_evidence = set(prs) | conflicts
    spelling = {key.lower(): key for key in from_evidence}
    for index, out in enumerate(sessions):
        entry = scan.get(out["session_id"])
        if entry is None or entry.get("status") != "ok":
            continue
        acted_on = entry.get("prs_acted_on")
        for pr_index, pr in enumerate(acted_on if isinstance(acted_on, list) else []):
            # The scan gives no url to a PR whose repository it could not name.
            if not isinstance(pr, dict) or pr.get("url") is None:
                continue
            where = f"sessions[{index}].prs_acted_on[{pr_index}]"
            key = pr_key(pr["url"])
            if key is None:
                result.warnings.append(
                    Finding("pr_url", where, f"{pr['url']!r} is not a PR URL")
                )
                continue
            key = spelling.get(key.lower(), key)
            state = pr.get("state")
            if not isinstance(state, str) or not state or state == "NOT_FOUND":
                result.warnings.append(
                    Finding(
                        "scan_pr_no_state",
                        where,
                        f"the scan could not learn the state of {key}, so this "
                        "entry is skipped",
                    )
                )
                continue
            spelling.setdefault(key.lower(), key)
            if key not in from_evidence:
                seen = prs.setdefault(
                    key, {"state": state, "head_sha": None, "checked_at": checked_at}
                )
                if seen["state"] != state and key not in conflicts:
                    conflicts.add(key)
                    result.warnings.append(
                        Finding(
                            "pr_conflict",
                            where,
                            f"{key} is {state} here but {seen['state']} in an "
                            "earlier session's scan; it has no prs entry",
                        )
                    )
            out["prs"] = _merge_unique(out.get("prs") or [], [key])


def _drop_conflicting_prs(
    conflicts: set[str],
    prs: dict[str, dict[str, typing.Any]],
    sessions: list[dict[str, typing.Any]],
) -> None:
    """Remove conflicting PRs from ``prs`` and from every session's list."""
    for key in conflicts:
        prs.pop(key, None)
    for out in sessions:
        if "prs" in out:
            kept = [key for key in out["prs"] if key not in conflicts]
            if kept:
                out["prs"] = kept
            else:
                del out["prs"]


_SESSION_ORDER = (
    "session_id",
    "title",
    "lifecycle",
    "triage",
    "thread",
    *LIST_FIELDS,
    "work_items",
    "prs",
    "inbox",
    "hard_stops",
    "review_flags",
    *JUDGMENT_FIELDS,
)


def _ordered_session(out: dict[str, typing.Any]) -> dict[str, typing.Any]:
    return {field: out[field] for field in _SESSION_ORDER if field in out}


def _thread_copy(thread: dict[str, typing.Any]) -> dict[str, typing.Any]:
    copied = {"id": thread["id"], "title": thread["title"]}
    if thread.get("parent") is not None:
        copied["parent"] = thread["parent"]
    return copied


def _sources(inputs: Inputs, generated_at: str) -> list[dict[str, str]]:
    sources = [
        {"name": SOURCE_NAMES["sessions"], "fetched_at": inputs.sessions["fetched_at"]}
    ]
    for name in ("evidence", "scan", "inbox", "judgments"):
        if getattr(inputs, name) is not None:
            sources.append({"name": SOURCE_NAMES[name], "fetched_at": generated_at})
    sources.append({"name": SOURCE_NAMES["threads"], "fetched_at": generated_at})
    return sources


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def to_json(snapshot: dict[str, typing.Any]) -> str:
    """The snapshot as JSON text: indented, keys in build order, final newline.

    Raises:
        BuildError: A value cannot be written as strict JSON (NaN, Infinity).
    """
    try:
        return (
            json.dumps(snapshot, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        )
    except ValueError as err:
        raise BuildError(f"the snapshot cannot be written as JSON: {err}") from err


def encode(text: str) -> bytes:
    """UTF-8 bytes, or :class:`BuildError` for text that cannot be encoded."""
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError as err:
        raise BuildError(
            f"the snapshot holds text that cannot be written as UTF-8: {err}"
        ) from err


def _current_umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


def _temp_file(folder: pathlib.Path, name: str, data: bytes) -> pathlib.Path:
    """A uniquely named, exclusively created file in ``folder`` holding ``data``.

    It gets the mode an ordinary write would (mkstemp creates it 0600).
    """
    handle = tempfile.NamedTemporaryFile(
        dir=folder, prefix=f".{name}.", suffix=".tmp", delete=False
    )
    temp = pathlib.Path(handle.name)
    try:
        with handle:
            handle.write(data)
        temp.chmod(0o666 & ~_current_umask())
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    return temp


def same_file(first: pathlib.Path, second: pathlib.Path) -> bool:
    """True when two paths name one file (inode first, so case and links count)."""
    try:
        return os.path.samefile(first, second)
    except OSError:
        return first.resolve() == second.resolve()


def write_out(path: pathlib.Path, data: bytes) -> None:
    """Write ``data`` to ``path`` atomically, replacing it if it exists.

    Raises:
        BuildError: The file could not be written; no temporary file is left.
    """
    try:
        temp = _temp_file(path.parent, path.name, data)
    except OSError as err:
        raise BuildError(f"could not write {path}: {err}") from err
    try:
        temp.replace(path)
    except OSError as err:
        temp.unlink(missing_ok=True)
        raise BuildError(f"could not write {path}: {err}") from err


@dataclasses.dataclass(frozen=True)
class StoreWrite:
    """What :func:`write_store` wrote."""

    snapshot_path: pathlib.Path
    latest_path: pathlib.Path
    latest_replaced: bool
    warnings: tuple[Finding, ...]


def store_snapshots(archive_root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """The store and its ``snapshots/`` folder; both must already exist.

    Raises:
        BuildError: The store or its ``snapshots/`` folder is missing.
    """
    store = steward_workflow.store_path(archive_root)
    snapshots = store / "snapshots"
    if not store.is_dir():
        raise BuildError(f"no steward store at {store} (run `lrh steward init` first)")
    if not snapshots.is_dir():
        raise BuildError(f"no snapshots/ folder in {store}")
    return store, snapshots


def _latest_generated_at(
    latest: pathlib.Path,
) -> tuple[datetime.datetime | None, bool]:
    """The existing ``latest.json``'s parsed ``generated_at``.

    Returns ``(value, exists)``. ``value`` is ``None`` when the file is
    missing, unreadable, not valid JSON, or has no valid ``generated_at``.
    """
    if not latest.exists():
        return None, False
    try:
        data = steward_snapshot.load_snapshot(latest)
    except steward_snapshot.LoadError:
        return None, True
    if not isinstance(data, dict):
        return None, True
    return steward_snapshot.parse_timestamp(data.get("generated_at")), True


def write_store(
    archive_root: pathlib.Path,
    data: bytes,
    *,
    generated_at: str,
    inputs: typing.Iterable[pathlib.Path] = (),
) -> StoreWrite:
    """Publish a snapshot into the store and update ``latest.json``.

    Holds the store lock through both steps:

    1. Publish ``snapshots/<YYYYMMDDTHHMMSSZ>.json`` from a temporary file
       with ``os.link``, which never replaces an existing file.
    2. Newer wins: replace ``latest.json`` from its own temporary file unless
       the existing one's ``generated_at`` is later (compared as parsed
       datetimes). An unreadable ``latest.json`` is replaced.

    On a handled failure the temporary files are removed, a file published
    in step 1 is removed if step 2 fails, and ``latest.json`` is unchanged.

    Raises:
        BuildError: The store is missing, the timestamped file exists, a
            target is an input file, or a write failed.
    """
    store, snapshots = store_snapshots(archive_root)
    target = snapshots / snapshot_file_name(generated_at)
    latest = snapshots / LATEST_NAME
    for path in inputs:
        for written in (target, latest):
            if written.exists() and same_file(written, path):
                raise BuildError(f"{written} is an input file; it is never overwritten")
    ours = steward_snapshot.parse_timestamp(generated_at)
    warnings: list[Finding] = []
    try:
        with steward_workflow._store_lock(store):
            _publish(snapshots, target, data)
            try:
                theirs, exists = _latest_generated_at(latest)
                if exists and theirs is None:
                    warnings.append(
                        Finding(
                            "latest_unreadable",
                            str(latest),
                            "latest.json is unreadable or has no valid "
                            "generated_at; replacing it",
                        )
                    )
                if theirs is not None and ours is not None and theirs > ours:
                    warnings.append(
                        Finding(
                            "latest_newer",
                            str(latest),
                            f"latest.json is newer ({theirs.isoformat()}); kept it "
                            f"and wrote only {target.name}",
                        )
                    )
                    return StoreWrite(target, latest, False, tuple(warnings))
                write_out(latest, data)
            except BaseException:
                target.unlink(missing_ok=True)
                raise
    except OSError as err:
        raise BuildError(f"could not write to {snapshots}: {err}") from err
    return StoreWrite(target, latest, True, tuple(warnings))


def _publish(snapshots: pathlib.Path, target: pathlib.Path, data: bytes) -> None:
    """Step 1: link a temporary file to ``target``; never replaces a file."""
    try:
        temp = _temp_file(snapshots, target.name, data)
    except OSError as err:
        raise BuildError(f"could not write {target}: {err}") from err
    try:
        os.link(temp, target)
    except FileExistsError as err:
        raise BuildError(
            f"{target} already exists; a snapshot is never overwritten "
            "(use a different --now)"
        ) from err
    except OSError as err:
        raise BuildError(f"could not write {target}: {err}") from err
    finally:
        with contextlib.suppress(OSError):
            temp.unlink()


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def format_finding(finding: Finding, label: str = "warning") -> str:
    return f"{label} [{finding.code}] {finding.location}: {finding.message}"


def format_summary(result: BuildResult) -> str:
    """The stderr line after a successful build: counts of sessions."""
    snapshot = result.snapshot or {}
    count = len(snapshot.get("sessions") or [])
    return f"sessions: {count} ({result.unjudged} unjudged)"

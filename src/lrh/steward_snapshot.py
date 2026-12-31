"""Steward snapshot (schema v1) and ``threads.yaml`` loaders and validators.

The steward snapshot is the JSON file the work dashboard is rendered from;
``threads.yaml`` is the private thread map that sessions are assigned to.
Both formats are documented in ``docs/reference/schemas/steward-snapshot.md``
(see ``PROP-LRH-WORK-DASHBOARD`` Decisions 1-4).

The validators check the file only: structure, identity and vocabulary. They
never look up sessions, pull requests or work items anywhere else. Each
returns ``(errors, warnings)`` as lists of :class:`Finding`, in the same
plain-Python style as ``lrh.pr_brief.render.validate``; no JSON Schema
library is used. Unknown fields are ignored, so a reader of schema v1 accepts
later optional fields.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import pathlib
import re
import typing

import yaml

from lrh.approval import question_record

SNAPSHOT_SCHEMA = "lrh.steward.snapshot"
SNAPSHOT_SCHEMA_VERSION = 1

# Far above any real snapshot, and far below the depth where json or repr()
# runs out of stack on any supported Python.
MAX_JSON_DEPTH = 200

LIFECYCLES = (
    "working",
    "waiting_on_user",
    "parked",
    "done",
    "cleanup",
    "ready_to_archive",
    "archived",
)
TRIAGE_VALUES = ("untriaged", "verified", "stale")
ASK_KINDS = ("outside_step", "simple_yes", "choose", "real_decision", "moot")
ASK_GATES = (
    "merge",
    "closeout",
    "plan_confirm",
    "review_response",
    "chain",
    "question",
    "offer",
)
DONE_REASONS = ("completed", "abandoned", "permanently_blocked", "superseded")
GENERATOR_KINDS = ("hand", "lrh-steward")
ASSIGNED_BY_VALUES = (
    "pin",
    "work_item",
    "workstream",
    "pr_author",
    "repo",
    "sidebar_group",
)
MATCH_KEYS = ("repos", "workstreams", "work_items", "pr_authors", "sidebar_groups")

# Ask kinds whose reply is a ready-to-paste text. The others (an outside
# step, a real decision, a moot question) may carry none.
READY_REPLY_KINDS = ("simple_yes", "choose")

QUESTION_MAX_CHARS = 300
MAX_THREAD_DEPTH = 3
STALE_VERIFICATION_HOURS = 24.0
SESSION_ID_PREFIX = "local_"

TOP_LEVEL_FIELDS = (
    "schema",
    "schema_version",
    "generated_at",
    "generator",
    "sources",
    "threads",
    "user_actions",
    "sessions",
    "prs",
    "ready_to_start",
)

_PR_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#[1-9][0-9]*$")
_THREAD_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# ISO-8601 date-time with seconds and an explicit offset: Z or +HH:MM/-HH:MM.
_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)


class LoadError(Exception):
    """A file could not be read or parsed (the CLI's exit code 2)."""


@dataclasses.dataclass(frozen=True)
class Finding:
    """One validation error or warning.

    Attributes:
        code: Stable rule identifier, such as ``unknown_thread``.
        location: Where in the file, such as ``sessions[2].thread.id``.
        message: Human-readable explanation.
    """

    code: str
    location: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "location": self.location, "message": self.message}


@dataclasses.dataclass
class _Report:
    errors: list[Finding] = dataclasses.field(default_factory=list)
    warnings: list[Finding] = dataclasses.field(default_factory=list)

    def error(self, code: str, location: str, message: str) -> None:
        self.errors.append(Finding(code, location, message))

    def warn(self, code: str, location: str, message: str) -> None:
        self.warnings.append(Finding(code, location, message))


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_snapshot(path: pathlib.Path) -> typing.Any:
    """Read and parse a snapshot JSON file.

    Raises:
        LoadError: The file is unreadable, is not valid JSON, or is nested
            more than ``MAX_JSON_DEPTH`` levels deep.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise LoadError(f"could not read {path}: {err}") from err
    try:
        data = json.loads(text, parse_constant=_reject_constant)
    except ValueError as err:
        # JSONDecodeError is a ValueError; so are NaN/Infinity (rejected
        # below) and integers too long to convert.
        raise LoadError(f"{path} is not valid JSON: {err}") from err
    except RecursionError as err:
        raise LoadError(_too_deep_message(path)) from err
    # Python 3.14 parses nesting that older versions raise RecursionError on,
    # and a later repr() of such a value would then crash.
    if _nested_deeper_than(data, MAX_JSON_DEPTH):
        raise LoadError(_too_deep_message(path))
    return data


def _too_deep_message(path: pathlib.Path) -> str:
    return f"{path} is nested more than {MAX_JSON_DEPTH} levels deep"


def _nested_deeper_than(value: object, limit: int) -> bool:
    """Return whether JSON containers nest past ``limit``, without recursing."""

    level = [value] if isinstance(value, (dict, list)) else []
    for _ in range(limit):
        if not level:
            return False
        level = [
            child
            for container in level
            for child in (
                container.values() if isinstance(container, dict) else container
            )
            if isinstance(child, (dict, list))
        ]
    return bool(level)


def _reject_constant(name: str) -> typing.NoReturn:
    raise ValueError(f"{name} is not a JSON value")


def load_threads(path: pathlib.Path) -> typing.Any:
    """Read and parse a ``threads.yaml`` file.

    Raises:
        LoadError: The file is unreadable or is not valid YAML.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise LoadError(f"could not read {path}: {err}") from err
    try:
        return yaml.safe_load(text)
    except (yaml.YAMLError, ValueError, RecursionError) as err:
        # PyYAML raises ValueError for an implicitly typed value it cannot
        # convert, such as the date 2026-99-99.
        raise LoadError(f"{path} is not valid YAML: {err}") from err


# ---------------------------------------------------------------------------
# Small checks shared by both validators
# ---------------------------------------------------------------------------


def _join(location: str, field: str) -> str:
    """``location.field``, or just ``field`` at the top level (``""``)."""
    return f"{location}.{field}" if location else field


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def parse_timestamp(value: object) -> datetime.datetime | None:
    """Return the aware datetime for a valid timestamp, else ``None``."""
    if not isinstance(value, str) or not _TIMESTAMP_RE.fullmatch(value):
        return None
    try:
        return datetime.datetime.fromisoformat(value)
    except ValueError:
        return None


def is_pr_key(value: object) -> bool:
    """True for a PR key of the form ``owner/repo#n``."""
    return isinstance(value, str) and bool(_PR_KEY_RE.fullmatch(value))


def is_session_id(value: object) -> bool:
    """True for a Claude desktop session id (``local_`` plus at least one char)."""
    return (
        isinstance(value, str)
        and value.startswith(SESSION_ID_PREFIX)
        and len(value) > len(SESSION_ID_PREFIX)
    )


def _require(
    obj: dict[str, typing.Any],
    field: str,
    location: str,
    report: _Report,
    *,
    text: bool = False,
) -> bool:
    """Report a missing (or, with ``text``, empty) required field."""
    value = obj.get(field)
    if field not in obj or value is None:
        report.error("missing_field", _join(location, field), f"{field} is required")
        return False
    if text and not _is_text(value):
        report.error(
            "missing_field",
            _join(location, field),
            f"{field} is required and must be non-empty text",
        )
        return False
    return True


def _check_object(value: object, location: str, report: _Report) -> bool:
    if not isinstance(value, dict):
        report.error("wrong_type", location, "must be an object")
        return False
    return True


def _check_list(value: object, location: str, report: _Report) -> bool:
    if not isinstance(value, list):
        report.error("wrong_type", location, "must be a list")
        return False
    return True


def _check_vocab(
    value: object,
    allowed: tuple[str, ...],
    location: str,
    report: _Report,
) -> None:
    if value not in allowed:
        report.error(
            "vocabulary",
            location,
            f"{value!r} is not one of: {', '.join(allowed)}",
        )


def _check_timestamp(
    obj: dict[str, typing.Any], field: str, location: str, report: _Report
) -> datetime.datetime | None:
    """Validate an optional timestamp field; returns the parsed value."""
    value = obj.get(field)
    if value is None:
        return None
    parsed = parse_timestamp(value)
    if parsed is None:
        report.error(
            "timestamp",
            _join(location, field),
            f"{value!r} is not an ISO-8601 date-time with a Z or +HH:MM offset",
        )
    return parsed


def _check_threads(
    threads: list[typing.Any],
    location: str,
    report: _Report,
) -> dict[str, typing.Any]:
    """Check thread ids, titles, parents and depth; return threads by id."""
    by_id: dict[str, dict[str, typing.Any]] = {}
    for index, thread in enumerate(threads):
        where = f"{location}[{index}]"
        if not _check_object(thread, where, report):
            continue
        _require(thread, "title", where, report, text=True)
        if not _require(thread, "id", where, report):
            continue
        thread_id = thread["id"]
        if not isinstance(thread_id, str) or not _THREAD_ID_RE.fullmatch(thread_id):
            report.error(
                "thread_id",
                f"{where}.id",
                f"{thread_id!r} is not a lowercase slug (letters, digits, hyphens)",
            )
            continue
        if thread_id in by_id:
            report.error(
                "duplicate_thread", f"{where}.id", f"thread id {thread_id!r} repeats"
            )
            continue
        by_id[thread_id] = thread

    parents: dict[str, str | None] = {}
    for index, thread in enumerate(threads):
        thread_id = thread.get("id") if isinstance(thread, dict) else None
        if not isinstance(thread_id, str) or thread_id not in by_id:
            continue
        if by_id[thread["id"]] is not thread:
            continue  # the duplicate, already reported
        parent = thread.get("parent")
        if parent is not None and (not isinstance(parent, str) or parent not in by_id):
            report.error(
                "unknown_parent",
                f"{location}[{index}].parent",
                f"parent {parent!r} is not a declared thread",
            )
            parent = None
        parents[thread["id"]] = parent

    in_cycle: set[str] = set()
    for thread_id in parents:
        seen: list[str] = []
        current: str | None = thread_id
        while current is not None and current not in seen:
            seen.append(current)
            current = parents.get(current)
        if current is not None and current not in in_cycle:
            cycle = seen[seen.index(current) :]
            in_cycle.update(cycle)
            report.error(
                "parent_cycle",
                location,
                "parents form a cycle: " + " -> ".join(cycle + [current]),
            )
            continue
        if current is None and len(seen) > MAX_THREAD_DEPTH:
            report.warn(
                "deep_nesting",
                location,
                f"thread {thread_id!r} is nested {len(seen)} deep "
                f"(Decision 1 recommends at most {MAX_THREAD_DEPTH})",
            )
    return by_id


def _known_thread_ids(threads: object) -> set[str]:
    if not isinstance(threads, list):
        return set()
    return {
        thread["id"]
        for thread in threads
        if isinstance(thread, dict) and isinstance(thread.get("id"), str)
    }


# ---------------------------------------------------------------------------
# Snapshot validation
# ---------------------------------------------------------------------------


def validate_snapshot(data: typing.Any) -> tuple[list[Finding], list[Finding]]:
    """Return ``(errors, warnings)`` for a parsed steward snapshot."""
    report = _Report()
    if not isinstance(data, dict):
        report.error("wrong_type", "$", "a snapshot must be a JSON object")
        return report.errors, report.warnings

    for field in TOP_LEVEL_FIELDS:
        if field not in data or data[field] is None:
            report.error("missing_field", field, f"{field} is required")
    if "schema" in data and data["schema"] != SNAPSHOT_SCHEMA:
        report.error(
            "schema",
            "schema",
            f"schema must be {SNAPSHOT_SCHEMA!r}, not {data['schema']!r}",
        )
    version = data.get("schema_version")
    if "schema_version" in data and (
        type(version) is not int or version != SNAPSHOT_SCHEMA_VERSION
    ):
        report.error(
            "schema_version",
            "schema_version",
            f"schema_version must be {SNAPSHOT_SCHEMA_VERSION}, not {version!r}; "
            "this validator reads version 1 only",
        )

    generated_at = _check_timestamp(data, "generated_at", "", report)
    if data.get("generator") is not None and _check_object(
        data["generator"], "generator", report
    ):
        generator = data["generator"]
        if _require(generator, "kind", "generator", report):
            _check_vocab(generator["kind"], GENERATOR_KINDS, "generator.kind", report)
        if generator.get("steward_session") is not None and not is_session_id(
            generator["steward_session"]
        ):
            report.error(
                "session_id",
                "generator.steward_session",
                f"{generator['steward_session']!r} does not start with "
                f"{SESSION_ID_PREFIX!r}",
            )

    if data.get("sources") is not None and _check_list(
        data["sources"], "sources", report
    ):
        for index, source in enumerate(data["sources"]):
            where = f"sources[{index}]"
            if _check_object(source, where, report):
                _require(source, "name", where, report, text=True)
                if _require(source, "fetched_at", where, report):
                    _check_timestamp(source, "fetched_at", where, report)

    thread_ids: set[str] = set()
    if data.get("threads") is not None and _check_list(
        data["threads"], "threads", report
    ):
        thread_ids = set(_check_threads(data["threads"], "threads", report))

    prs = data.get("prs")
    pr_keys: set[str] = set()
    headless_prs: set[str] = set()
    if prs is not None and _check_object(prs, "prs", report):
        pr_keys = set(prs)
        for key, pr in prs.items():
            where = f"prs[{key!r}]"
            if not is_pr_key(key):
                report.error(
                    "pr_key", where, f"{key!r} is not of the form owner/repo#n"
                )
            if not _check_object(pr, where, report):
                continue
            _require(pr, "state", where, report, text=True)
            # null means the head is not known, as for a PR only the scan saw.
            if "head_sha" in pr and pr["head_sha"] is None:
                headless_prs.add(key)
            else:
                _require(pr, "head_sha", where, report, text=True)
            if _require(pr, "checked_at", where, report):
                _check_timestamp(pr, "checked_at", where, report)
            if pr.get("ci") is not None and _check_object(
                pr["ci"], f"{where}.ci", report
            ):
                _require(pr["ci"], "passed", f"{where}.ci", report)
                _require(pr["ci"], "total", f"{where}.ci", report)

    if data.get("user_actions") is not None and _check_list(
        data["user_actions"], "user_actions", report
    ):
        for index, action in enumerate(data["user_actions"]):
            where = f"user_actions[{index}]"
            if not _check_object(action, where, report):
                continue
            _require(action, "id", where, report, text=True)
            _require(action, "text", where, report, text=True)
            _check_timestamp(action, "verified_at", where, report)
            if action.get("unblocks") is not None and _check_list(
                action["unblocks"], f"{where}.unblocks", report
            ):
                for unblock_index, session_id in enumerate(action["unblocks"]):
                    if not is_session_id(session_id):
                        report.error(
                            "session_id",
                            f"{where}.unblocks[{unblock_index}]",
                            f"{session_id!r} does not start with "
                            f"{SESSION_ID_PREFIX!r}",
                        )

    if data.get("inbox_items") is not None and _check_list(
        data["inbox_items"], "inbox_items", report
    ):
        for index, item in enumerate(data["inbox_items"]):
            where = f"inbox_items[{index}]"
            if _check_object(item, where, report):
                _require(item, "id", where, report, text=True)

    if data.get("ready_to_start") is not None and _check_list(
        data["ready_to_start"], "ready_to_start", report
    ):
        for index, entry in enumerate(data["ready_to_start"]):
            where = f"ready_to_start[{index}]"
            if _check_object(entry, where, report):
                _require(entry, "task", where, report, text=True)
                _check_timestamp(entry, "checked_at", where, report)

    if data.get("sessions") is not None and _check_list(
        data["sessions"], "sessions", report
    ):
        seen_ids: set[str] = set()
        for index, session in enumerate(data["sessions"]):
            _check_session(
                session,
                f"sessions[{index}]",
                report,
                thread_ids=thread_ids,
                pr_keys=pr_keys,
                headless_prs=headless_prs,
                seen_ids=seen_ids,
                generated_at=generated_at,
            )
    return report.errors, report.warnings


def _check_session(
    session: typing.Any,
    where: str,
    report: _Report,
    *,
    thread_ids: set[str],
    pr_keys: set[str],
    headless_prs: set[str],
    seen_ids: set[str],
    generated_at: datetime.datetime | None,
) -> None:
    if not _check_object(session, where, report):
        return
    if _require(session, "session_id", where, report):
        session_id = session["session_id"]
        if not is_session_id(session_id):
            report.error(
                "session_id",
                f"{where}.session_id",
                f"{session_id!r} does not start with {SESSION_ID_PREFIX!r}",
            )
        elif session_id in seen_ids:
            report.error(
                "duplicate_session",
                f"{where}.session_id",
                f"session {session_id!r} appears more than once",
            )
        else:
            seen_ids.add(session_id)
    _require(session, "title", where, report, text=True)
    lifecycle = session.get("lifecycle")
    if _require(session, "lifecycle", where, report):
        _check_vocab(lifecycle, LIFECYCLES, f"{where}.lifecycle", report)
    if _require(session, "triage", where, report):
        _check_vocab(session["triage"], TRIAGE_VALUES, f"{where}.triage", report)
    if session.get("task_done") is not None and not isinstance(
        session["task_done"], bool
    ):
        report.error("wrong_type", f"{where}.task_done", "must be true or false")
    _check_timestamp(session, "last_activity_at", where, report)

    if _require(session, "thread", where, report) and _check_object(
        session["thread"], f"{where}.thread", report
    ):
        _check_assignment(session["thread"], f"{where}.thread", report, thread_ids)

    ask = session.get("ask")
    if ask is not None and _check_object(ask, f"{where}.ask", report):
        _check_ask(ask, f"{where}.ask", report, pr_keys, headless_prs)
    _check_lifecycle_detail(session, lifecycle, where, report)

    for field in ("work_items", "inbox", "hard_stops", "review_flags"):
        if session.get(field) is not None:
            _check_list(session[field], f"{where}.{field}", report)

    if session.get("prs") is not None and _check_list(
        session["prs"], f"{where}.prs", report
    ):
        for index, key in enumerate(session["prs"]):
            location = f"{where}.prs[{index}]"
            if not is_pr_key(key):
                report.error(
                    "pr_key", location, f"{key!r} is not of the form owner/repo#n"
                )
            elif key not in pr_keys:
                report.warn("missing_pr", location, f"{key} has no entry in prs")

    verified = session.get("verified")
    if verified is not None and _check_object(verified, f"{where}.verified", report):
        _require(verified, "by", f"{where}.verified", report, text=True)
        _require(verified, "method", f"{where}.verified", report, text=True)
        verified_at = None
        if _require(verified, "at", f"{where}.verified", report):
            verified_at = _check_timestamp(verified, "at", f"{where}.verified", report)
        if verified_at is not None and generated_at is not None:
            age = generated_at - verified_at
            if age > datetime.timedelta(hours=STALE_VERIFICATION_HOURS):
                hours = age.total_seconds() / 3600
                report.warn(
                    "stale_verification",
                    f"{where}.verified.at",
                    f"verified {hours:.0f} hours before generated_at "
                    f"(more than {STALE_VERIFICATION_HOURS:.0f})",
                )


def _check_assignment(
    thread: dict[str, typing.Any],
    where: str,
    report: _Report,
    thread_ids: set[str],
) -> None:
    """A session's ``thread``: ``{id, assigned_by, candidates}``.

    ``id`` and ``assigned_by`` must be present even when null (Unsorted).
    """
    for field in ("id", "assigned_by"):
        if field not in thread:
            report.error(
                "missing_field",
                f"{where}.{field}",
                f"{field} is required (null for an Unsorted session)",
            )
    thread_id = thread.get("id")
    assigned_by = thread.get("assigned_by")
    if (thread_id is None) != (assigned_by is None):
        report.error(
            "assignment",
            where,
            "id and assigned_by must both be set (assigned) or both be null "
            "(Unsorted)",
        )
    if thread_id is not None and (
        not isinstance(thread_id, str) or thread_id not in thread_ids
    ):
        report.error(
            "unknown_thread", f"{where}.id", f"{thread_id!r} is not a declared thread"
        )
    if assigned_by is not None:
        _check_vocab(assigned_by, ASSIGNED_BY_VALUES, f"{where}.assigned_by", report)
    candidates = thread.get("candidates")
    if candidates is not None and _check_list(
        candidates, f"{where}.candidates", report
    ):
        for index, candidate in enumerate(candidates):
            if not isinstance(candidate, str) or candidate not in thread_ids:
                report.error(
                    "unknown_thread",
                    f"{where}.candidates[{index}]",
                    f"{candidate!r} is not a declared thread",
                )


def _check_ask(
    ask: dict[str, typing.Any],
    where: str,
    report: _Report,
    pr_keys: set[str],
    headless_prs: set[str],
) -> None:
    if _require(ask, "kind", where, report):
        _check_vocab(ask["kind"], ASK_KINDS, f"{where}.kind", report)
    if _require(ask, "gate", where, report):
        _check_vocab(ask["gate"], ASK_GATES, f"{where}.gate", report)
    if _require(ask, "question", where, report, text=True):
        question = ask["question"]
        if isinstance(question, str) and len(question) > QUESTION_MAX_CHARS:
            report.error(
                "question_length",
                f"{where}.question",
                f"question is {len(question)} characters; at most "
                f"{QUESTION_MAX_CHARS} are allowed",
            )
    if ask.get("kind") in READY_REPLY_KINDS and not _is_text(ask.get("ready_reply")):
        report.error(
            "ready_reply",
            f"{where}.ready_reply",
            f"a {ask['kind']} ask needs a non-empty ready_reply",
        )
    record_id = ask.get("question_record")
    if record_id is not None and not question_record.is_record_id(record_id):
        report.error(
            "question_record",
            f"{where}.question_record",
            f"{record_id!r} is not a gate question record id",
        )
    locks = ask.get("locks")
    if locks is not None and _check_list(locks, f"{where}.locks", report):
        for index, lock in enumerate(locks):
            location = f"{where}.locks[{index}]"
            if not _check_object(lock, location, report):
                continue
            _require(lock, "head_sha", location, report, text=True)
            if not _require(lock, "pr", location, report):
                continue
            if not is_pr_key(lock["pr"]):
                report.error(
                    "pr_key",
                    f"{location}.pr",
                    f"{lock['pr']!r} is not of the form owner/repo#n",
                )
            elif lock["pr"] not in pr_keys:
                report.error(
                    "unknown_lock_pr",
                    f"{location}.pr",
                    f"{lock['pr']} has no entry in prs",
                )
            elif lock["pr"] in headless_prs:
                report.error(
                    "lock_pr_no_head",
                    f"{location}.pr",
                    f"{lock['pr']} has no known head_sha in prs, so no reply "
                    "can be pinned to it",
                )


def _check_lifecycle_detail(
    session: dict[str, typing.Any], lifecycle: object, where: str, report: _Report
) -> None:
    """Check detail objects whenever present, then lifecycle requirements.

    A ``parked``, ``done`` or ``work_remains`` object is validated even when
    the lifecycle no longer needs it, so retained detail cannot carry bad
    values past the validator.
    """
    parked = session.get("parked")
    if parked is not None and _check_object(parked, f"{where}.parked", report):
        _check_timestamp(parked, "since", f"{where}.parked", report)
        if parked.get("fired") is not None and not isinstance(parked["fired"], bool):
            report.error("wrong_type", f"{where}.parked.fired", "must be true or false")
    done = session.get("done")
    if done is not None and _check_object(done, f"{where}.done", report):
        if done.get("reason") is not None:
            _check_vocab(done["reason"], DONE_REASONS, f"{where}.done.reason", report)
    work_remains = session.get("work_remains")
    if work_remains is not None and _check_object(
        work_remains, f"{where}.work_remains", report
    ):
        _check_timestamp(work_remains, "checked_at", f"{where}.work_remains", report)

    def missing(field: str, why: str) -> None:
        report.error("lifecycle_detail", f"{where}.{field}", why)

    if lifecycle == "waiting_on_user" and not isinstance(session.get("ask"), dict):
        missing("ask", "a waiting_on_user session needs an ask")
    elif lifecycle == "parked":
        if not isinstance(parked, dict):
            missing("parked", "a parked session needs parked.waits_on and trigger")
        else:
            for field in ("waits_on", "trigger"):
                if not _is_text(parked.get(field)):
                    missing(f"parked.{field}", f"a parked session needs {field}")
    elif lifecycle == "done":
        if not isinstance(done, dict):
            missing("done", "a done session needs done.reason and done.evidence")
        else:
            if done.get("reason") is None:
                missing("done.reason", "a done session needs a reason")
            if not _is_text(done.get("evidence")):
                missing("done.evidence", "a done session needs evidence")
    elif lifecycle == "archived" and not _is_text(session.get("close_log_row")):
        missing("close_log_row", "an archived session needs its close_log_row")


# ---------------------------------------------------------------------------
# threads.yaml validation
# ---------------------------------------------------------------------------


def validate_threads(data: typing.Any) -> tuple[list[Finding], list[Finding]]:
    """Return ``(errors, warnings)`` for a parsed ``threads.yaml``."""
    report = _Report()
    if not isinstance(data, dict):
        report.error("wrong_type", "$", "threads.yaml must be a mapping")
        return report.errors, report.warnings
    threads = data.get("threads")
    if threads is None:
        report.error("missing_field", "threads", "threads is required")
    elif _check_list(threads, "threads", report):
        _check_threads(threads, "threads", report)
        for index, thread in enumerate(threads):
            match = thread.get("match") if isinstance(thread, dict) else None
            where = f"threads[{index}].match"
            if match is None or not _check_object(match, where, report):
                continue
            for key, values in match.items():
                if key not in MATCH_KEYS:
                    report.error(
                        "match_key",
                        f"{where}.{key}",
                        f"{key!r} is not one of: {', '.join(MATCH_KEYS)}",
                    )
                elif not isinstance(values, list) or not all(
                    isinstance(value, str) for value in values
                ):
                    report.error(
                        "wrong_type", f"{where}.{key}", "must be a list of strings"
                    )

    pins = data.get("pins")
    if pins is not None and _check_object(pins, "pins", report):
        known = _known_thread_ids(threads)
        for session_id, thread_id in pins.items():
            where = f"pins[{session_id!r}]"
            if not is_session_id(session_id):
                report.error(
                    "pin_session_id",
                    where,
                    f"{session_id!r} does not start with {SESSION_ID_PREFIX!r}",
                )
            if not isinstance(thread_id, str) or thread_id not in known:
                report.error(
                    "unknown_pin_thread",
                    where,
                    f"pinned to {thread_id!r}, which is not a declared thread",
                )
    return report.errors, report.warnings


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def result_dict(
    path: str, errors: list[Finding], warnings: list[Finding]
) -> dict[str, typing.Any]:
    """The ``--format json`` shape: ``{path, valid, errors, warnings}``."""
    return {
        "path": path,
        "valid": not errors,
        "errors": [finding.to_dict() for finding in errors],
        "warnings": [finding.to_dict() for finding in warnings],
    }


def format_text(path: str, errors: list[Finding], warnings: list[Finding]) -> str:
    """Human-readable report: a verdict line, then one line per finding."""
    verdict = "valid" if not errors else "invalid"
    lines = [f"{path}: {verdict} ({len(errors)} error(s), {len(warnings)} warning(s))"]
    for label, findings in (("error", errors), ("warning", warnings)):
        for finding in findings:
            lines.append(
                f"{label} [{finding.code}] {finding.location}: {finding.message}"
            )
    return "\n".join(lines)

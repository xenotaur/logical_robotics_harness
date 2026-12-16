"""Assign sessions to threads by ``PROP-LRH-WORK-DASHBOARD`` Decision 2.

``lrh steward threads resolve`` reads ``threads.yaml`` and a session-facts
file and gives each session one primary thread. Both inputs and the rules are
documented in ``docs/reference/schemas/steward-snapshot.md`` ("Session facts"
and "Thread resolution").

Resolution is a pure function of the two inputs. Rules are tried in order and
the first rule with any candidate decides:

1. ``pin``: ``pins[session_id]``.
2. ``work_item``, then ``workstream``: threads whose ``match`` lists one of
   the session's work items (exact), then one of its workstreams (exact).
3. ``pr_author``: threads whose ``match.pr_authors`` lists a PR author of the
   session (case-insensitive).
4. ``repo``: threads whose ``match.repos`` lists the session's repository
   (case-insensitive), each replaced by its root thread. Two matches under
   one root are one candidate.
5. ``sidebar_group``: threads whose ``match.sidebar_groups`` lists the
   session's sidebar group (exact).

One candidate assigns the session. More than one is a tie: the session is
Unsorted with those candidates, and later rules are not tried. Title keywords
(rule 6) only add ``suggestions`` to Unsorted sessions; they never assign.
"""

from __future__ import annotations

import dataclasses
import pathlib
import re
import typing

from lrh import steward_snapshot

Finding = steward_snapshot.Finding

#: Rules in precedence order; each is also an ``assigned_by`` value. D1's
#: vocabulary already lists them in this order, so it is reused, not copied.
RULES = steward_snapshot.ASSIGNED_BY_VALUES

#: Optional session-fact fields holding one string.
FACT_TEXT_FIELDS = ("repo", "branch", "sidebar_group")
#: Optional session-fact fields holding a list of strings.
FACT_LIST_FIELDS = ("work_items", "workstreams", "pr_authors")


# ---------------------------------------------------------------------------
# Session facts
# ---------------------------------------------------------------------------


def load_facts(path: pathlib.Path) -> typing.Any:
    """Read and parse a session-facts JSON file.

    Raises:
        steward_snapshot.LoadError: The file is unreadable or not valid JSON.
    """
    return steward_snapshot.load_snapshot(path)


def validate_facts(data: typing.Any) -> tuple[list[Finding], list[Finding]]:
    """Return ``(errors, warnings)`` for a parsed session-facts file."""
    errors: list[Finding] = []

    def error(code: str, location: str, message: str) -> None:
        errors.append(Finding(code, location, message))

    if not isinstance(data, dict):
        error("facts_not_object", "$", "the session-facts file must be an object")
        return errors, []
    sessions = data.get("sessions")
    if sessions is None:
        error("missing_field", "sessions", "sessions is required")
        return errors, []
    if not isinstance(sessions, list):
        error("wrong_type", "sessions", "must be a list")
        return errors, []

    seen: set[str] = set()
    for index, session in enumerate(sessions):
        where = f"sessions[{index}]"
        if not isinstance(session, dict):
            error("wrong_type", where, "must be an object")
            continue
        session_id = session.get("session_id")
        if session_id is None:
            error("missing_field", f"{where}.session_id", "session_id is required")
        elif not steward_snapshot.is_session_id(session_id):
            error(
                "session_id",
                f"{where}.session_id",
                f"{session_id!r} does not start with "
                f"{steward_snapshot.SESSION_ID_PREFIX!r}",
            )
        elif session_id in seen:
            error(
                "duplicate_session",
                f"{where}.session_id",
                f"session {session_id!r} repeats",
            )
        else:
            seen.add(session_id)
        title = session.get("title")
        if not isinstance(title, str) or not title.strip():
            error(
                "missing_field",
                f"{where}.title",
                "title is required and must be non-empty text",
            )
        for field in FACT_TEXT_FIELDS:
            value = session.get(field)
            if value is not None and not isinstance(value, str):
                error("wrong_type", f"{where}.{field}", "must be a string")
        for field in FACT_LIST_FIELDS:
            value = session.get(field)
            if value is not None and (
                not isinstance(value, list)
                or not all(isinstance(item, str) for item in value)
            ):
                error("wrong_type", f"{where}.{field}", "must be a list of strings")
    return errors, []


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Assignment:
    """One session's result.

    Attributes:
        session_id: The session's ``local_`` id.
        title: The session's title, from the facts.
        thread: The snapshot's ``sessions[].thread`` object:
            ``{id, assigned_by, candidates}``.
        suggestions: Threads named in the title; set only when Unsorted.
    """

    session_id: str
    title: str
    thread: dict[str, typing.Any]
    suggestions: tuple[str, ...] | None = None

    @property
    def unsorted(self) -> bool:
        return self.thread["id"] is None

    def to_dict(self) -> dict[str, typing.Any]:
        data: dict[str, typing.Any] = {
            "session_id": self.session_id,
            "title": self.title,
            "thread": self.thread,
        }
        if self.suggestions is not None:
            data["suggestions"] = list(self.suggestions)
        return data


@dataclasses.dataclass(frozen=True)
class Resolution:
    """The result of resolving every session in a facts file."""

    sessions: tuple[Assignment, ...]
    warnings: tuple[Finding, ...]

    @property
    def unsorted(self) -> list[str]:
        return [item.session_id for item in self.sessions if item.unsorted]

    @property
    def counts(self) -> dict[str, int]:
        counts = {rule: 0 for rule in RULES}
        counts["unsorted"] = 0
        for item in self.sessions:
            counts[item.thread["assigned_by"] or "unsorted"] += 1
        return counts


class _ThreadMap:
    """The parsed thread map, indexed for the rules."""

    def __init__(self, data: dict[str, typing.Any]) -> None:
        self.threads: list[dict[str, typing.Any]] = list(data.get("threads") or [])
        self.by_id = {thread["id"]: thread for thread in self.threads}
        self.order = {thread["id"]: index for index, thread in enumerate(self.threads)}
        self.pins: dict[str, str] = dict(data.get("pins") or {})

    def matches(self, key: str, values: typing.Iterable[str], *, fold: bool) -> list:
        """Thread ids, in declared order, whose ``match[key]`` meets ``values``."""
        wanted = {_fold(value) if fold else value for value in values}
        if not wanted:
            return []
        found = []
        for thread in self.threads:
            listed = (thread.get("match") or {}).get(key) or []
            if any((_fold(item) if fold else item) in wanted for item in listed):
                found.append(thread["id"])
        return found

    def root(self, thread_id: str) -> str:
        """The root of ``thread_id``'s chain (validated acyclic)."""
        seen = {thread_id}
        while True:
            parent = self.by_id[thread_id].get("parent")
            if parent is None or parent in seen:
                return thread_id
            seen.add(parent)
            thread_id = parent


def _fold(value: str) -> str:
    return value.casefold()


def _candidates(
    rule: str, session: dict[str, typing.Any], threads: _ThreadMap
) -> list[str]:
    """The candidate thread ids one rule yields for one session."""
    if rule == "pin":
        pinned = threads.pins.get(session["session_id"])
        return [pinned] if pinned else []
    if rule == "work_item":
        return threads.matches(
            "work_items", session.get("work_items") or [], fold=False
        )
    if rule == "workstream":
        return threads.matches(
            "workstreams", session.get("workstreams") or [], fold=False
        )
    if rule == "pr_author":
        return threads.matches("pr_authors", session.get("pr_authors") or [], fold=True)
    if rule == "repo":
        repo = session.get("repo")
        found = threads.matches("repos", [repo] if repo else [], fold=True)
        roots = {threads.root(thread_id) for thread_id in found}
        # Report roots in the thread map's declared order, like other rules.
        return sorted(roots, key=threads.order.__getitem__)
    if rule == "sidebar_group":
        group = session.get("sidebar_group")
        return threads.matches("sidebar_groups", [group] if group else [], fold=False)
    raise ValueError(f"unknown rule {rule!r}")


_WORD_GAP = r"[\s\-]+"


def _phrase_pattern(phrase: str) -> re.Pattern[str] | None:
    """A whole-word pattern for ``phrase`` (already case-folded).

    Words may be separated by spaces or hyphens in either text, so the id
    ``alpha-tools`` matches both "alpha tools" and "alpha-tools".
    """
    words = [word for word in re.split(_WORD_GAP, phrase) if word]
    if not words:
        return None
    body = _WORD_GAP.join(re.escape(word) for word in words)
    return re.compile(rf"(?<!\w){body}(?!\w)")


def suggest(title: str, threads: _ThreadMap) -> list[str]:
    """Thread ids whose title or id appears in ``title`` as whole words.

    Matching folds case the same way rules 3 and 4 do (``str.casefold``) and
    treats spaces and hyphens alike, so ``beta`` matches "Fix beta login"
    but not "alphabetagamma", and ``alpha-tools`` matches "Alpha Tools".
    """
    folded = _fold(title)
    found = []
    for thread in threads.threads:
        phrases = [thread.get("title") or "", thread["id"]]
        for phrase in phrases:
            pattern = _phrase_pattern(_fold(phrase))
            if pattern is not None and pattern.search(folded):
                found.append(thread["id"])
                break
    return found


def resolve_session(session: dict[str, typing.Any], threads: _ThreadMap) -> Assignment:
    """Assign one session by the first rule with any candidate."""
    for rule in RULES:
        candidates = _candidates(rule, session, threads)
        if len(candidates) == 1:
            thread = {"id": candidates[0], "assigned_by": rule, "candidates": []}
            return Assignment(session["session_id"], session["title"], thread)
        if candidates:
            # A tie at the deciding rule: Unsorted, and no later rule is tried.
            break
    else:
        candidates = []
    thread = {"id": None, "assigned_by": None, "candidates": candidates}
    return Assignment(
        session["session_id"],
        session["title"],
        thread,
        suggestions=tuple(suggest(session["title"], threads)),
    )


def resolve(threads_data: typing.Any, facts_data: typing.Any) -> Resolution:
    """Resolve every session in ``facts_data`` against ``threads_data``.

    Both inputs must already be valid (see ``steward_snapshot.validate_threads``
    and :func:`validate_facts`).
    """
    threads = _ThreadMap(threads_data)
    sessions = tuple(
        resolve_session(session, threads) for session in facts_data["sessions"]
    )
    present = {item.session_id for item in sessions}
    warnings = tuple(
        Finding(
            "stale_pin",
            f"pins[{session_id!r}]",
            f"pinned session {session_id!r} is not in the session facts",
        )
        for session_id in threads.pins
        if session_id not in present
    )
    return Resolution(sessions, warnings)


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def result_dict(
    threads_path: str,
    facts_path: str,
    resolution: Resolution,
    input_warnings: list[Finding],
) -> dict[str, typing.Any]:
    """The ``--format json`` report for a resolved run."""
    warnings = list(input_warnings) + list(resolution.warnings)
    return {
        "threads": threads_path,
        "facts": facts_path,
        "valid": True,
        "sessions": [item.to_dict() for item in resolution.sessions],
        "unsorted": resolution.unsorted,
        "counts": resolution.counts,
        "warnings": [finding.to_dict() for finding in warnings],
    }


def invalid_dict(
    threads_path: str,
    facts_path: str,
    threads_findings: tuple[list[Finding], list[Finding]],
    facts_findings: tuple[list[Finding], list[Finding]],
) -> dict[str, typing.Any]:
    """The ``--format json`` report when either input is invalid."""
    return {
        "threads": threads_path,
        "facts": facts_path,
        "valid": False,
        "inputs": [
            steward_snapshot.result_dict(threads_path, *threads_findings),
            steward_snapshot.result_dict(facts_path, *facts_findings),
        ],
    }


def format_text(resolution: Resolution, input_warnings: list[Finding]) -> str:
    """One line per session, then the counts and any warnings."""
    lines = []
    for item in resolution.sessions:
        thread = item.thread
        if not item.unsorted:
            where = f"{thread['id']} (by {thread['assigned_by']})"
        elif thread["candidates"]:
            where = "Unsorted (tied: " + ", ".join(thread["candidates"]) + ")"
        else:
            where = "Unsorted"
        if item.suggestions:
            where += "; suggested: " + ", ".join(item.suggestions)
        # Collapse whitespace so a title with a newline stays on one line.
        title = " ".join(item.title.split())
        lines.append(f"{item.session_id}  {title}: {where}")
    counts = resolution.counts
    lines.append(
        "counts: " + ", ".join(f"{name} {value}" for name, value in counts.items())
    )
    for finding in list(input_warnings) + list(resolution.warnings):
        lines.append(f"warning [{finding.code}] {finding.location}: {finding.message}")
    return "\n".join(lines)

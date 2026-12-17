"""Read-only transcript scan for the session steward.

``lrh steward scan`` reads one Claude Code session transcript (JSONL) and
reports what ``PROP-LRH-SESSION-STEWARD`` Decision 7 asks of triage without
waking the session:

- **hard stops**, which keep a session out of any archive proposal: an open
  question or offer in its last turn, a turn the user interrupted, an open PR
  the session acted on, and recent activity;
- **review flags**, which the steward must check before judging it: user
  prompts on three or more days, memory writes, and risky actions, each risky
  action with the user prompt that preceded it.

The scan never writes to a transcript and never decides anything; skills do.
Findings are ``{code, detail, evidence}`` where ``evidence`` names the
transcript entry (0-based line index and timestamp). Output goes to stdout
only; excerpts are short.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import os
import pathlib
import re
import shlex
import subprocess
import typing

from lrh import steward_evidence
from lrh.conversations import claude_session
from lrh.integrations.github import pr_ref

GhRunner = typing.Callable[[list[str]], object]

DEFAULT_RECENT_DAYS = 2.0
MULTI_DAY_THRESHOLD = 3
EXCERPT_CHARS = 200
GIT_TIMEOUT_SECONDS = 30

# Offer phrases that leave a question open without a "?" (Decision 7 plus the
# private prototype's list; 2026-12-04 misses: "still waiting on your read on
# the three options", "just say so").
OFFER_RE = re.compile(
    r"waiting on your|waiting for your|let me know|just say|say so\b|want me to"
    r"|shall i\b|should i\b|would you like|ready when you|your call"
    r"|approve as-is|tell me (which|what|if)",
    re.IGNORECASE,
)
# Instructions that hand the next step to the user without asking a question:
# an imperative at the start of a sentence or of a (possibly indented, possibly
# bold) list item, optionally after "please" or after another imperative and
# "and"/"then" ("Run it and paste the output here"). The assistant narrating
# its own or an agent's work ("it will report back", "I'll check the logs and
# send them") does not count.
_HANDBACK_START = (
    r"(?:^[ \t]*|(?<=[.!?:;])[ \t]+)"
    r"(?:(?:[-*>]|\d+[.)])[ \t]*)?(?:\*\*)?(?:please\s+)?"
    r"(?:(?:run|open|try|copy|execute|type|start|launch)\b[^.\n]{0,80}?"
    r"\b(?:and|then)\s+)?"
)
HANDBACK_RE = re.compile(
    _HANDBACK_START + r"(?:paste (?:it |them |this |that |the [\w-]+ )?back"
    r"|paste [^.\n]{0,40}\bhere\b|report back|send (?:me|it|them)\b)"
    r"|\bonce you(?:['\u2019]ve| have) (?:run|done|pasted|tried|finished|checked"
    r"|copied|sent)\b",
    re.IGNORECASE | re.MULTILINE,
)
# gh's answer for a repository or PR that does not exist (or is not visible).
_NOT_FOUND_RE = re.compile(
    r"could not resolve to a (?:repository|pullrequest)", re.IGNORECASE
)
INTERRUPT_MARKER = "[Request interrupted"
# Text that opens a user entry but is not the user speaking.
_NOT_A_PROMPT_PREFIXES = (
    "<task-notification>",
    "<side-sessions-event>",
    "[SYSTEM NOTIFICATION",
    "Another Claude session sent a message",
    "<local-command-stdout>",
    "<local-command-stderr>",
    "<local-command-caveat>",
)
_REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
_COMPACTION_MARKER = "continued from a previous conversation"

# A Claude memory directory: ~/.claude/memory/ or ~/.claude/projects/<p>/memory/.
MEMORY_PATH_RE = re.compile(r"\.claude/(?:projects/[^/\s'\"]+/)?memory(?:/|$)")
_REDIRECT_RE = re.compile(r"(?<![<&>])>>?\|?\s*['\"]?(?P<path>[^\s'\";|&]+)")
_FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
_SHELL_TOOLS = {"Bash"}
_SESSION_DESTRUCTIVE_RE = re.compile(r"(archive|delete)_session$")

_ARITHMETIC_RE = re.compile(r"\$\(\([^)]*\)\)")
_HEREDOC_RE = re.compile(
    r"<<-?\s*(?:'(?P<single>[^'\n]*)'|\"(?P<double>[^\"\n]*)\""
    r"|\\?(?P<bare>[^\s'\"<>;|&()]+))"
)

# PR subcommands that act on a PR (as opposed to reading it), each with the
# options that take a value.
_BODY_OPTIONS = {"-b", "--body", "-F", "--body-file"}
_PR_VALUE_OPTIONS = {
    "review": _BODY_OPTIONS,
    "comment": _BODY_OPTIONS,
    "merge": _BODY_OPTIONS
    | {"-t", "--subject", "-A", "--author-email", "--match-head-commit"},
    "edit": _BODY_OPTIONS
    | {
        "-t",
        "--title",
        "-B",
        "--base",
        "-m",
        "--milestone",
        "--add-label",
        "--remove-label",
        "--add-reviewer",
        "--remove-reviewer",
        "--add-assignee",
        "--remove-assignee",
        "--add-project",
        "--remove-project",
    },
    "close": {"-c", "--comment"},
    "reopen": {"-c", "--comment"},
    "ready": set(),
    "checkout": {"-b", "--branch"},
}
_PR_API_PATH_RE = re.compile(
    r"repos/(?P<repo>[\w.-]+/[\w.-]+)/pulls/(?P<number>\d+)/"
    r"(?:reviews|comments|merge|requested_reviewers)"
)
_PR_URL_RE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
_REPOSITORY_ARG_RE = re.compile(r"^[\w.-]+/[\w.-]+$")


class ScanError(Exception):
    """A usage or input-file error (exit 2)."""


@dataclasses.dataclass(frozen=True)
class ScanRequest:
    """One session to scan: a transcript path or transcript id."""

    transcript: str | None = None
    transcript_id: str | None = None
    session_id: str | None = None
    folder: str | None = None
    repository: str | None = None


def default_gh_runner(argv: list[str]) -> object:
    return steward_evidence.default_gh_runner(argv)


def load_requests(path: str | pathlib.Path) -> list[ScanRequest]:
    """Read an ``--input`` file: a JSON list of scan entries."""
    try:
        data = json.loads(pathlib.Path(path).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, RuntimeError) as err:
        raise ScanError(f"could not read input file {path}: {err}") from err
    except json.JSONDecodeError as err:
        raise ScanError(f"input file {path} is not valid JSON: {err}") from err
    if not isinstance(data, list):
        raise ScanError("input file must hold a JSON list of entries")
    requests = []
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ScanError(f"entry {index} is not an object")
        values = {}
        for key in (
            "transcript",
            "transcript_id",
            "session_id",
            "folder",
            "repository",
        ):
            value = entry.get(key)
            if value is not None and (not isinstance(value, str) or not value):
                raise ScanError(f"entry {index}: '{key}' must be a non-empty string")
            values[key] = value
        if bool(values["transcript"]) == bool(values["transcript_id"]):
            raise ScanError(
                f"entry {index} needs exactly one of 'transcript' or 'transcript_id'"
            )
        if values["repository"]:
            try:
                values["repository"] = steward_evidence.normalize_repository(
                    values["repository"]
                )
            except steward_evidence.EvidenceError as err:
                raise ScanError(f"entry {index}: {err}") from err
        requests.append(ScanRequest(**values))
    return requests


def parse_timestamp(text: str) -> dt.datetime:
    """An ISO-8601 time; a bare or ``Z`` time is UTC."""
    try:
        value = dt.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError as err:
        raise ScanError(f"invalid time {text!r}; expected ISO 8601") from err
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return value


# -- transcript model ---------------------------------------------------------


@dataclasses.dataclass
class _Entry:
    index: int
    data: dict

    @property
    def kind(self) -> str | None:
        kind = self.data.get("type")
        return kind if isinstance(kind, str) else None

    @property
    def timestamp(self) -> str | None:
        value = self.data.get("timestamp")
        return value if isinstance(value, str) else None

    @property
    def content(self) -> object:
        message = self.data.get("message")
        return message.get("content") if isinstance(message, dict) else None

    def parts(self) -> list[dict]:
        content = self.content
        if isinstance(content, list):
            return [part for part in content if isinstance(part, dict)]
        return []

    def text(self) -> str:
        content = self.content
        if isinstance(content, str):
            return content
        return "\n".join(
            part.get("text", "")
            for part in self.parts()
            if part.get("type") == "text" and isinstance(part.get("text"), str)
        )

    def evidence(self) -> dict:
        return {"index": self.index, "timestamp": self.timestamp}


def _is_conversation(entry: _Entry) -> bool:
    """A user or assistant turn of the main conversation (not a subagent)."""
    return entry.kind in ("user", "assistant") and not entry.data.get("isSidechain")


def _is_real_prompt(entry: _Entry) -> bool:
    """Something the user typed (or answered), not a harness or peer event."""
    data = entry.data
    if entry.kind != "user" or data.get("isSidechain") or data.get("isMeta"):
        return False
    if data.get("isCompactSummary"):
        return False
    origin = data.get("origin")
    if isinstance(origin, dict) and origin.get("kind") == "peer":
        return False  # a message from another session is not the user's reply
    text = _REMINDER_RE.sub("", entry.text()).strip()
    if not text or INTERRUPT_MARKER in text or _COMPACTION_MARKER in text:
        return False
    return not text.startswith(_NOT_A_PROMPT_PREFIXES)


def _is_interrupt(entry: _Entry) -> bool:
    if entry.kind != "user":
        return False
    if INTERRUPT_MARKER in entry.text():
        return True
    return any(INTERRUPT_MARKER in _result_text(r) for r in _tool_results(entry))


def _excerpt(text: str, limit: int = EXCERPT_CHARS) -> str:
    flat = " ".join(_REMINDER_RE.sub("", text).split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _tool_uses(entry: _Entry) -> list[dict]:
    if entry.kind != "assistant":
        return []
    return [part for part in entry.parts() if part.get("type") == "tool_use"]


def _tool_input(part: dict) -> dict:
    value = part.get("input")
    return value if isinstance(value, dict) else {}


def _entry_time(entry: _Entry) -> dt.datetime | None:
    try:
        return parse_timestamp(entry.timestamp) if entry.timestamp else None
    except ScanError:
        return None


def _tool_results(entry: _Entry) -> list[dict]:
    if entry.kind != "user":
        return []
    return [part for part in entry.parts() if part.get("type") == "tool_result"]


def _result_text(result: dict) -> str:
    content = result.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
    return ""


# -- shell parsing ------------------------------------------------------------


def _quote_state_at(line: str, position: int) -> bool:
    """Whether ``position`` in ``line`` is inside single or double quotes."""
    quote: str | None = None
    index = 0
    while index < position:
        char = line[index]
        if quote:
            if char == quote:
                quote = None
            elif char == "\\" and quote == '"':
                index += 1
        elif char in ("'", '"'):
            quote = char
        elif char == "\\":
            index += 1
        index += 1
    return quote is not None


def _heredoc_delimiters(line: str) -> list[str]:
    """Delimiters of the heredocs a command line opens.

    Ignores ``<<`` inside quotes, here-strings (``<<<``) and arithmetic
    (``$((a << b))``).
    """
    scrubbed = _ARITHMETIC_RE.sub(lambda match: " " * len(match.group(0)), line)
    delimiters = []
    for match in _HEREDOC_RE.finditer(scrubbed):
        start = match.start()
        if scrubbed[start + 2 : start + 3] == "<" or (
            start > 0 and scrubbed[start - 1] == "<"
        ):
            continue
        if _quote_state_at(scrubbed, start):
            continue
        delimiters.append(
            next(
                value
                for value in match.group("single", "double", "bare")
                if value is not None
            )
        )
    return delimiters


def strip_heredocs(command: str) -> str:
    """The command with heredoc bodies removed (they are data, not commands)."""
    kept: list[str] = []
    pending: list[str] = []
    for line in command.split("\n"):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        kept.append(line)
        pending.extend(_heredoc_delimiters(line))
    return "\n".join(kept)


def _split(text: str) -> list[str]:
    """Split on separators outside quotes: newline ; & | ( ) and backquote."""
    segments: list[str] = []
    current: list[str] = []
    quote: str | None = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == quote:
                quote = None
            elif char == "\\" and quote == '"' and index + 1 < len(text):
                current.append(char)
                index += 1
                char = text[index]
            current.append(char)
        elif char in ("'", '"'):
            quote = char
            current.append(char)
        elif char == "\\" and index + 1 < len(text):
            if text[index + 1] == "\n":
                current.append(" ")  # line continuation
            else:
                current.append(text[index : index + 2])
            index += 1
        elif char in "\n;|&()`":
            if char == "(" and current and current[-1] == "$":
                current.pop()  # command substitution $(...)
            segments.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    segments.append("".join(current))
    return segments


def _words(segment: str) -> list[str]:
    try:
        return shlex.split(segment)
    except ValueError:
        return segment.split()


def shell_segments(command: str) -> list[str]:
    """Simple commands of a shell line, heredoc bodies removed.

    Splits on newlines, ``;``, ``&``, ``|``, parentheses, ``$(`` and
    backquotes outside quotes, drops a leading ``{``, ``then``, ``do`` or
    ``else``, and adds the commands inside ``sh -c '...'``. A heuristic, not a
    shell parser: it errs towards reporting.
    """
    cleaned: list[str] = []
    for segment in _split(strip_heredocs(command)):
        segment = re.sub(r"^(?:[{}]\s*|(?:then|do|else)\s+)+", "", segment.strip())
        segment = re.sub(r"\s*}$", "", segment)
        if not segment:
            continue
        cleaned.append(segment)
        # `sh -c 'cmd'`: the script is commands too.
        words = command_words(segment)
        if os.path.basename(words[0]) in _SHELLS if words else False:
            for index, word in enumerate(words[1:-1], start=1):
                if re.match(r"^-\w*c\w*$", word):
                    cleaned.extend(shell_segments(words[index + 1]))
                    break
    return cleaned


# Wrapper commands skipped to find the real executable, with the options of
# each that take a separate value.
_WRAPPERS: dict[str, set[str]] = {
    "sudo": {"-u", "-g", "-C", "-h", "-p", "-U"},
    "command": set(),
    "builtin": set(),
    "exec": {"-a"},
    "time": {"-f", "-o"},
    "nohup": set(),
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
    "nice": {"-n", "--adjustment"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "xargs": {"-n", "-P", "-L", "-l", "-s", "-d", "-E", "-e", "-I", "-i", "-a"},
}
_ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
_LRH_NAMES = {"lrh", "L"}


def command_words(segment: str) -> list[str]:
    """The words of a simple command from its executable on.

    Skips ``VAR=value`` assignments and wrapper commands (``sudo``, ``env``,
    ``timeout``, ``xargs``, ...) together with their options and values.
    """
    words = _words(segment)
    index = 0
    while index < len(words):
        word = words[index]
        if _ASSIGNMENT_RE.match(word):
            index += 1
            continue
        name = os.path.basename(word)
        if name not in _WRAPPERS:
            break
        valued = _WRAPPERS[name]
        index += 1
        while index < len(words):
            option = words[index]
            if name == "env" and _ASSIGNMENT_RE.match(option):
                index += 1
            elif option.startswith("-") and option != "-":
                index += 2 if option in valued else 1
            else:
                break
        if name == "timeout" and index < len(words):
            index += 1  # the duration
    return words[index:]


def _executable(words: list[str]) -> str:
    return os.path.basename(words[0]) if words else ""


def _lrh_subcommand(words: list[str]) -> list[str] | None:
    """Words after the executable when the command runs lrh's CLI.

    ``lrh ...``, a shell alias ``L ...``, ``python -m lrh[.cli.main] ...`` or
    ``python -c '<script>' ...``; leading lrh options are dropped.
    """
    name = _executable(words)
    rest: list[str]
    if name in _LRH_NAMES:
        rest = words[1:]
    elif re.match(r"^python[\d.]*$", name):
        if len(words) >= 3 and words[1] == "-m" and words[2] in ("lrh", "lrh.cli.main"):
            rest = words[3:]
        elif len(words) >= 3 and words[1] == "-c":
            rest = words[3:]
        else:
            return None
    else:
        return None
    while rest and rest[0].startswith("-"):
        rest = (
            rest[2:]
            if "=" not in rest[0]
            and len(rest) > 1
            and not rest[1].startswith("-")
            and rest[1] not in ("memory", "vcs")
            else rest[1:]
        )
    return rest


def _git_subcommand(words: list[str]) -> tuple[str, list[str]] | None:
    if _executable(words) != "git":
        return None
    index = 1
    while index < len(words) and words[index].startswith("-"):
        index += 2 if words[index] in ("-C", "-c") else 1
    if index >= len(words):
        return None
    return words[index], words[index + 1 :]


def _gh_subcommand(words: list[str]) -> tuple[str | None, list[str]] | None:
    """``(repository from -R/--repo, words after gh's global options)``."""
    if _executable(words) != "gh":
        return None
    repository: str | None = None
    index = 1
    while index < len(words) and words[index].startswith("-"):
        if words[index] in ("-R", "--repo") and index + 1 < len(words):
            repository = words[index + 1]
            index += 2
            continue
        if words[index].startswith("--repo="):
            repository = words[index].split("=", 1)[1]
        index += 1
    return repository, words[index:]


def _push_destinations(rest: list[str]) -> list[str]:
    """Destination refs named in ``git push`` arguments (after the remote)."""
    positional = [word for word in rest if word and not word.startswith("-")]
    destinations = []
    for refspec in positional[1:]:
        refspec = refspec.lstrip("+")
        destinations.append(refspec.split(":", 1)[1] if ":" in refspec else refspec)
    return destinations


def _is_main_ref(ref: str) -> bool:
    return ref in ("main", "refs/heads/main")


def _is_forced_branch_delete(rest: list[str]) -> bool:
    flags = [word for word in rest if word.startswith("-")]
    short = "".join(flag[1:] for flag in flags if not flag.startswith("--"))
    if "D" in short:
        return True
    deletes = "d" in short or "--delete" in flags
    forced = "f" in short or "--force" in flags
    return deletes and forced


def risky_commands(command: str) -> list[str]:
    """Names of the risky actions in one shell command line."""
    found: list[str] = []
    for segment in shell_segments(command):
        words = command_words(segment)
        name = _executable(words)
        gh = _gh_subcommand(words)
        lrh = _lrh_subcommand(words)
        git = _git_subcommand(words)
        if gh and gh[1][:2] == ["pr", "merge"]:
            found.append("gh pr merge")
        elif lrh is not None and lrh[:2] == ["vcs", "merge"]:
            found.append("lrh vcs merge")
        if git and git[0] == "push":
            if any(_is_main_ref(ref) for ref in _push_destinations(git[1])):
                found.append("push to main")
        if git and git[0] == "branch" and _is_forced_branch_delete(git[1]):
            found.append("git branch -D")
        if git and git[0] == "reset" and "--hard" in git[1]:
            found.append("git reset --hard")
        if name == "rm":
            found.append("rm")
    return found


def _memory_target(words: typing.Iterable[str]) -> str | None:
    return next((word for word in words if MEMORY_PATH_RE.search(word)), None)


def memory_shell_write(command: str) -> str | None:
    """How a shell command writes to a Claude memory directory, or None."""
    for segment in shell_segments(command):
        words = command_words(segment)
        name = _executable(words)
        lrh = _lrh_subcommand(words)
        if (
            lrh is not None
            and lrh[:2] == ["memory", "write"]
            and not {"--help", "-h"} & set(lrh)
        ):
            return "memory write command"
        for match in _REDIRECT_RE.finditer(segment):
            if MEMORY_PATH_RE.search(match["path"]) and not _quote_state_at(
                segment, match.start()
            ):
                return f"shell write to {match['path']}"
        in_place = name in ("sed", "perl") and any(
            re.match(r"^-\w*i", word) for word in words[1:]
        )
        if name == "tee" or in_place:
            target = _memory_target(words[1:])
            if target:
                return f"shell write to {target}"
        if name in ("cp", "mv", "install", "rsync", "ln"):
            # The destination is the last operand, or the -t/--target-directory one.
            operands = [word for word in words[1:] if not word.startswith("-")]
            target = None
            for index, word in enumerate(words):
                if word in ("-t", "--target-directory") and index + 1 < len(words):
                    target = words[index + 1]
                elif word.startswith("--target-directory="):
                    target = word.split("=", 1)[1]
            target = target or (operands[-1] if len(operands) >= 2 else None)
            if target and MEMORY_PATH_RE.search(target):
                return f"shell write to {target}"
    return None


def _normalize_repository(value: str | None) -> str | None:
    if value and not _REPOSITORY_ARG_RE.match(value):
        value = value.removeprefix("https://github.com/").strip("/")
    return value or None


def _gh_pr_target(
    repository: str | None, words: list[str]
) -> tuple[str | None, int | None, str] | None:
    """``(repository, number, verb)`` for the words after ``gh <globals>``."""
    if len(words) < 2 or words[0] != "pr" or words[1] not in _PR_VALUE_OPTIONS:
        return None
    verb = words[1]
    valued = _PR_VALUE_OPTIONS[verb]
    target: str | None = None
    rest = words[2:]
    position = 0
    while position < len(rest):
        word = rest[position]
        if word in ("-R", "--repo") and position + 1 < len(rest):
            repository = rest[position + 1]
            position += 2
            continue
        if word.startswith("--repo="):
            repository = word.split("=", 1)[1]
        elif word in valued:
            position += 1
        elif not word.startswith("-") and target is None:
            target = word
        position += 1
    repository = _normalize_repository(repository)
    if target is not None:
        url = _PR_URL_RE.match(target)
        if url:
            return url.group(1), int(url.group(2)), verb
        if target.lstrip("#").isdigit():
            return repository, int(target.lstrip("#")), verb
        return repository, None, verb  # a branch name: its PR is unknown here
    return repository, None, verb  # no target: the current branch's PR


_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
_API_FIELD_OPTIONS = ("-f", "-F", "--field", "--raw-field", "--input")


def _gh_api_mutates(words: list[str]) -> bool:
    """Whether a ``gh api`` call writes: an explicit mutating method, or
    fields or ``--input`` without a method (gh then defaults to POST)."""
    method: str | None = None
    has_fields = False
    long_prefixes = tuple(
        option + "=" for option in _API_FIELD_OPTIONS if option.startswith("--")
    )
    for index, word in enumerate(words):
        if word in ("-X", "--method") and index + 1 < len(words):
            method = words[index + 1].upper()
        elif word.startswith("--method="):
            method = word.split("=", 1)[1].upper()
        elif word.startswith("-X") and len(word) > 2:
            method = word[2:].upper()
        elif word in _API_FIELD_OPTIONS or word.startswith(long_prefixes):
            has_fields = True
    if method is not None:
        return method in _MUTATING_METHODS
    return has_fields


def creates_pr(command: str) -> bool:
    """Whether a command runs ``gh pr create``."""
    for segment in shell_segments(command):
        gh = _gh_subcommand(command_words(segment))
        if gh and gh[1][:2] == ["pr", "create"]:
            return True
    return False


def pr_targets(command: str) -> list[tuple[str | None, int | None, str]]:
    """``(repository or None, number or None, verb)`` for PRs a command acts on.

    A number of None means the command acted on a PR the scan cannot name
    (the current branch's, or one given by branch name).
    """
    targets: list[tuple[str | None, int | None, str]] = []
    for segment in shell_segments(command):
        words = command_words(segment)
        gh = _gh_subcommand(words)
        if gh:
            found = _gh_pr_target(*gh)
            if found:
                targets.append(found)
            if gh[1][:1] == ["api"] and _gh_api_mutates(gh[1]):
                for word in gh[1][1:]:
                    match = _PR_API_PATH_RE.search(word)
                    if match:
                        targets.append((match["repo"], int(match["number"]), "api"))
        lrh = _lrh_subcommand(words)
        if lrh is not None and lrh[:2] == ["vcs", "merge"]:
            for word in lrh[2:]:
                url = _PR_URL_RE.match(word)
                if url:
                    targets.append((url.group(1), int(url.group(2)), "merge"))
    return targets


# -- repository resolution ----------------------------------------------------


def folder_repository(folder: str) -> str | None:
    """``owner/name`` from a folder's raw ``remote.origin.url``, if GitHub."""
    path = pathlib.Path(folder)
    try:
        path = path.expanduser()
    except RuntimeError:
        return None
    if not path.is_dir():
        return None
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "config", "--get", "remote.origin.url"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=GIT_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return steward_evidence.parse_github_remote(result.stdout.strip())


# -- scanning -----------------------------------------------------------------


def _finding(code: str, detail: str, entry: _Entry | None, **extra) -> dict:
    finding = {
        "code": code,
        "detail": detail,
        "evidence": entry.evidence() if entry else None,
    }
    finding.update(extra)
    return finding


def _open_offer(text: str, entry: _Entry) -> dict | None:
    """An ``open_offer`` finding if ``text`` ends on a question or an offer."""
    closing = text.rstrip()[-400:]
    if closing.rstrip(")]\"'*_` ").endswith("?"):
        return _finding(
            "open_offer",
            f"ends with a question: {_excerpt(closing.splitlines()[-1])!r}",
            entry,
        )
    match = OFFER_RE.search(closing)
    if not match:
        return None
    line = next(
        (item for item in closing.splitlines() if match.group(0) in item), closing
    )
    return _finding(
        "open_offer", f"offer phrase {match.group(0)!r}: {_excerpt(line)!r}", entry
    )


def _hand_back(blocks: list[tuple[str, _Entry]]) -> dict | None:
    """An ``open_offer`` finding if any block hands the next step to the user.

    Checks every given text block whole, newest first, not only the last
    block or its closing characters.
    """
    for text, entry in reversed(blocks):
        match = HANDBACK_RE.search(text)
        if not match:
            continue
        line = next(
            (item for item in text.splitlines() if match.group(0) in item), text
        )
        phrase = match.group(0).strip(" \t-*>")
        return _finding(
            "open_offer",
            f"hands the next step to the user {phrase!r}: {_excerpt(line)!r}",
            entry,
        )
    return None


class _Scanner:
    def __init__(
        self,
        request: ScanRequest,
        *,
        now: dt.datetime,
        recent_days: float,
        gh: GhRunner,
        app_data_dir: str | None,
    ):
        self.request = request
        self.now = now
        self.recent_days = recent_days
        self.gh = gh
        self.app_data_dir = app_data_dir
        self.errors: list[dict] = []
        self._not_found: dict[str, str] = {}
        self.entries: list[_Entry] = []
        self.malformed: list[int] = []
        self._repositories: dict[str, str | None] = {}

    def _error(self, step: str, category: str, message: str) -> None:
        self.errors.append({"step": step, "category": category, "message": message})

    def run(self) -> dict:
        request = self.request
        result: dict = {
            "session_id": request.session_id,
            "transcript": request.transcript,
            "status": "ok",
        }
        path = self._resolve_path()
        if path is None:
            result["status"] = "transcript_missing"
            return self._empty(result)
        result["transcript"] = str(path)
        try:
            self._read(path)
        except (OSError, UnicodeDecodeError) as err:
            self._error("read", "input", f"could not read transcript: {err}")
            result["status"] = "unreadable"
            return self._empty(result)
        conversation = [entry for entry in self.entries if _is_conversation(entry)]
        prompts = [entry for entry in conversation if _is_real_prompt(entry)]
        timed = [
            (when, entry) for entry in conversation if (when := _entry_time(entry))
        ]
        result["entries"] = len(self.entries)
        result["malformed_lines"] = len(self.malformed)
        latest = max(timed, key=lambda pair: pair[0]) if timed else None
        result["last_activity_at"] = latest[1].timestamp if latest else None
        days = sorted(
            {
                when.astimezone(dt.timezone.utc).date().isoformat()
                for entry in prompts
                if (when := _entry_time(entry))
            }
        )
        result["prompt_days"] = days
        repository = self._repository(conversation[-1] if conversation else None)
        result["repository"] = repository
        hard_stops: list[dict] = []
        review_flags: list[dict] = []
        hard_stops.extend(self._last_turn(conversation, prompts))
        prs, pr_stops = self._prs(conversation)
        result["prs_acted_on"] = prs
        hard_stops.extend(pr_stops)
        review_flags.extend(_not_found_flags(prs, prompts))
        recent = self._recent(conversation, latest)
        if recent:
            hard_stops.append(recent)
        if len(days) >= MULTI_DAY_THRESHOLD:
            review_flags.append(
                _finding(
                    "multi_day_prompts",
                    f"user prompts on {len(days)} days: {', '.join(days)}",
                    prompts[-1],
                    days=days,
                )
            )
        review_flags.extend(self._actions(conversation, prompts))
        result["hard_stops"] = hard_stops
        result["review_flags"] = review_flags
        result["errors"] = self.errors
        return result

    def _empty(self, result: dict) -> dict:
        result.update(
            entries=0,
            malformed_lines=0,
            last_activity_at=None,
            prompt_days=[],
            repository=self.request.repository,
            prs_acted_on=[],
            hard_stops=[],
            review_flags=[],
            errors=self.errors,
        )
        return result

    def _resolve_path(self) -> pathlib.Path | None:
        request = self.request
        if request.transcript:
            try:
                path = pathlib.Path(request.transcript).expanduser()
            except RuntimeError:
                path = pathlib.Path(request.transcript)
            if not path.is_file():
                self._error(
                    "transcript", "input", f"no transcript at {request.transcript}"
                )
                return None
            return path
        app_dir = self.app_data_dir or claude_session.default_app_data_dir()
        try:
            return claude_session.resolve_transcript_path_by_session_id(
                request.transcript_id or "", pathlib.Path(app_dir)
            )
        except claude_session.ClaudeSessionIdentityError as err:
            self._error("transcript", "input", str(err))
            return None

    def _read(self, path: pathlib.Path) -> None:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for index, line in enumerate(handle):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    self.malformed.append(index)
                    continue
                if isinstance(data, dict):
                    self.entries.append(_Entry(index, data))
                else:
                    self.malformed.append(index)

    def _repository(self, entry: _Entry | None) -> str | None:
        """The repository for an entry's bare PR numbers.

        ``--repository``, else ``--folder``'s origin, else the GitHub origin
        of the working folder recorded on that entry (each folder read once).
        """
        if self.request.repository:
            return self.request.repository
        folder = self.request.folder
        if not folder and entry is not None:
            cwd = entry.data.get("cwd")
            folder = cwd if isinstance(cwd, str) and cwd else None
        if not folder:
            return None
        if folder not in self._repositories:
            self._repositories[folder] = folder_repository(folder)
        return self._repositories[folder]

    def _last_turn(
        self, conversation: list[_Entry], prompts: list[_Entry]
    ) -> list[dict]:
        """Open question, open offer, or interrupt in the session's last turn."""
        if not conversation:
            if not self.malformed:
                return []
            return [
                _finding(
                    "open_question",
                    f"uncertain: {len(self.malformed)} unreadable line(s) and no "
                    "readable conversation",
                    None,
                )
            ]
        last_prompt = prompts[-1].index if prompts else -1
        tail = [entry for entry in conversation if entry.index > last_prompt]
        stops: list[dict] = []
        last = conversation[-1]
        if _is_interrupt(last):
            before = next(
                (
                    entry
                    for entry in reversed(conversation[:-1])
                    if entry.kind == "assistant" and entry.text().strip()
                ),
                None,
            )
            detail = "the user interrupted the last turn"
            if before is not None:
                detail += f"; last assistant text: {_excerpt(before.text(), 160)!r}"
            stops.append(_finding("user_interrupted", detail, last))
        ask: tuple[str, _Entry] | None = None
        pending_cards: dict[str, tuple[str, _Entry]] = {}
        # The last assistant text before each point where control left the
        # session without a user reply (a peer message or harness event), and
        # the text since the last such point.
        shown: list[tuple[str, _Entry]] = []
        current: tuple[str, _Entry] | None = None
        # Every text block the user has not answered, for hand-back phrases.
        blocks: list[tuple[str, _Entry]] = []
        for entry in tail:
            if entry.kind == "user":
                results = _tool_results(entry)
                for result in results:
                    card_id = str(result.get("tool_use_id"))
                    if card_id in pending_cards and INTERRUPT_MARKER not in (
                        _result_text(result)
                    ):
                        # The user answered the card: earlier text was addressed.
                        del pending_cards[card_id]
                        shown, current, blocks = [], None, []
                if not results and not _is_interrupt(entry) and current:
                    shown.append(current)
                    current = None
                continue
            for part in entry.parts():
                if part.get("type") == "text" and str(part.get("text", "")).strip():
                    current = (str(part["text"]).strip(), entry)
                    blocks.append(current)
                if part.get("type") != "tool_use":
                    continue
                name = str(part.get("name", ""))
                tool_input = _tool_input(part)
                if name.endswith("wrap_up"):
                    value = tool_input.get("ask")
                    ask = (
                        (f"wrap-up ask: {_excerpt(str(value))}", entry)
                        if value
                        else None
                    )
                elif name == "AskUserQuestion":
                    asked = "; ".join(
                        str(item.get("question", ""))
                        for item in tool_input.get("questions") or []
                        if isinstance(item, dict)
                    )
                    pending_cards[str(part.get("id"))] = (
                        f"question card: {_excerpt(asked)}",
                        entry,
                    )
                elif name == "ExitPlanMode":
                    pending_cards[str(part.get("id"))] = ("plan approval card", entry)
        if current:
            shown.append(current)
        questions = ([ask] if ask else []) + list(pending_cards.values())
        for detail, entry in questions:
            stops.append(_finding("open_question", detail, entry))
        if not questions and not _is_interrupt(last):
            offer = next(
                (
                    found
                    for text, entry in reversed(shown)
                    if (found := _open_offer(text, entry))
                ),
                None,
            ) or _hand_back(blocks)
            if offer:
                stops.append(offer)
        bad_tail = [index for index in self.malformed if index > last_prompt]
        if bad_tail and not stops:
            stops.append(
                _finding(
                    "open_question",
                    f"uncertain: {len(bad_tail)} unreadable line(s) in the last turn",
                    None,
                )
            )
        return stops

    def _prs(self, conversation: list[_Entry]) -> tuple[list[dict], list[dict]]:
        acted: dict[tuple[str | None, int | None, int], dict] = {}

        def note(repo: str | None, number: int | None, how: str, entry: _Entry) -> None:
            # Unnamed PRs (number None) are kept one per command entry.
            key = (
                repo.lower() if repo else None,
                number,
                entry.index if number is None else -1,
            )
            if key not in acted:
                acted[key] = {
                    "repository": repo,
                    "number": number,
                    "how": how,
                    "evidence": entry.evidence(),
                }

        pending_creates: dict[str, _Entry] = {}
        for entry in self.entries:
            if entry.kind == "pr-link":
                repo = entry.data.get("prRepository")
                number = entry.data.get("prNumber")
                if (
                    isinstance(repo, str)
                    and isinstance(number, int)
                    and not isinstance(number, bool)
                    and number > 0
                ):
                    note(repo, number, "linked", entry)
        for entry in conversation:
            for part in _tool_uses(entry):
                if part.get("name") not in _SHELL_TOOLS:
                    continue
                command = str(_tool_input(part).get("command", ""))
                for repo, number, verb in pr_targets(command):
                    note(repo or self._repository(entry), number, verb, entry)
                if creates_pr(command):
                    pending_creates[str(part.get("id"))] = entry
            for result in _tool_results(entry):
                if str(result.get("tool_use_id")) in pending_creates:
                    created = pending_creates.pop(str(result.get("tool_use_id")))
                    for url in _PR_URL_RE.finditer(_result_text(result)):
                        note(url.group(1), int(url.group(2)), "created", created)
        prs: list[dict] = []
        stops: list[dict] = []
        for item in acted.values():
            if item["number"] is None:
                item["state"] = None
                item["note"] = "PR not named (current branch or branch name)"
                prs.append(item)
                stops.append(
                    {
                        "code": "open_pr_acted_on",
                        "detail": f"uncertain: gh pr {item['how']} on a PR the scan "
                        "cannot name (the current branch's, or one given by branch)",
                        "evidence": item["evidence"],
                        "pr": None,
                    }
                )
                continue
            if not item["repository"]:
                item["state"] = None
                item["note"] = "repository unresolved; pass --folder or --repository"
                prs.append(item)
                stops.append(
                    {
                        "code": "open_pr_acted_on",
                        "detail": f"uncertain: acted on PR #{item['number']} in an "
                        "unresolved repository",
                        "evidence": item["evidence"],
                        "pr": None,
                    }
                )
                continue
            url = f"https://github.com/{item['repository']}/pull/{item['number']}"
            item["url"] = url
            item["state"] = self._pr_state(url)
            if url in self._not_found:
                item["note"] = self._not_found[url]
            prs.append(item)
            if item["state"] in ("OPEN", None):
                state = item["state"] or "of unknown state"
                detail = (
                    f"{item['repository']}#{item['number']} is {state} ({item['how']})"
                )
                if item["state"] is None:
                    detail = "uncertain: " + detail
                stops.append(
                    {
                        "code": "open_pr_acted_on",
                        "detail": detail,
                        "evidence": item["evidence"],
                        "pr": url,
                    }
                )
        return prs, stops

    def _pr_state(self, url: str) -> str | None:
        try:
            payload = self.gh(["pr", "view", url, "--json", "state,url"])
        except RuntimeError as err:
            found = _NOT_FOUND_RE.search(str(err))
            if found:
                self._error("pr_state", "not_found", str(err))
                self._not_found[url] = (
                    "gh cannot see the repository: it may not exist, or the "
                    "token may not have access"
                    if found.group(0).lower().endswith("repository")
                    else "the repository is visible but has no such PR"
                )
                return "NOT_FOUND"
            match = re.match(r"^gh command failed \((?P<category>[a-z]+)\)", str(err))
            self._error(
                "pr_state", match.group("category") if match else "command", str(err)
            )
            return None
        except Exception as err:  # noqa: BLE001 - record, never abort a batch
            self._error("pr_state", "internal", f"{type(err).__name__}: {err}")
            return None
        if not isinstance(payload, dict) or not isinstance(payload.get("state"), str):
            self._error("pr_state", "command", "gh pr view did not return a state")
            return None
        returned = payload.get("url")
        if isinstance(returned, str) and _url_repository(returned) != _url_repository(
            url
        ):
            # A renamed or transferred repository: never report another's PR.
            self._error(
                "pr_state",
                "repository_redirect",
                f"gh returned {returned!r} for {url!r}",
            )
            return None
        return payload["state"]

    def _recent(
        self,
        conversation: list[_Entry],
        latest: tuple[dt.datetime, _Entry] | None,
    ) -> dict | None:
        if not conversation:
            return None
        newest = latest[1].index if latest else -1
        unreadable = [
            entry
            for entry in conversation
            if entry.index > newest and not _entry_time(entry)
        ]
        if latest is None or unreadable:
            return _finding(
                "recent_activity",
                "uncertain: the newest entries have no readable timestamp",
                unreadable[-1] if unreadable else conversation[-1],
            )
        when, entry = latest
        age = self.now - when
        if age < dt.timedelta(days=self.recent_days):
            hours = max(age.total_seconds(), 0) / 3600
            return _finding(
                "recent_activity",
                f"last activity {entry.timestamp} ({hours:.1f}h before "
                f"{self.now.isoformat()}; threshold {self.recent_days:g} day(s))",
                entry,
            )
        return None

    def _actions(self, conversation: list[_Entry], prompts: list[_Entry]) -> list[dict]:
        flags: list[dict] = []
        prompt_iter = iter(prompts)
        latest_prompt: _Entry | None = None
        next_prompt = next(prompt_iter, None)
        for entry in conversation:
            while next_prompt is not None and next_prompt.index <= entry.index:
                latest_prompt, next_prompt = next_prompt, next(prompt_iter, None)
            for part in _tool_uses(entry):
                name = str(part.get("name", ""))
                tool_input = _tool_input(part)
                preceding = (
                    {
                        "index": latest_prompt.index,
                        "timestamp": latest_prompt.timestamp,
                        "excerpt": _excerpt(latest_prompt.text()),
                    }
                    if latest_prompt
                    else None
                )
                if name in _FILE_TOOLS:
                    target = str(
                        tool_input.get("file_path")
                        or tool_input.get("notebook_path")
                        or ""
                    )
                    if MEMORY_PATH_RE.search(target):
                        flags.append(
                            _finding(
                                "memory_write",
                                f"{name} {target}",
                                entry,
                                preceding_prompt=preceding,
                            )
                        )
                elif name in _SHELL_TOOLS:
                    command = str(tool_input.get("command", ""))
                    how = memory_shell_write(command)
                    if how:
                        flags.append(
                            _finding(
                                "memory_write",
                                f"{how}: {_excerpt(command, 160)!r}",
                                entry,
                                preceding_prompt=preceding,
                            )
                        )
                    for action in risky_commands(command):
                        flags.append(
                            _finding(
                                "risky_action",
                                f"{action}: {_excerpt(command, 160)!r}",
                                entry,
                                action=action,
                                preceding_prompt=preceding,
                            )
                        )
                elif _SESSION_DESTRUCTIVE_RE.search(name):
                    action = (
                        "archive session" if "archive" in name else "delete session"
                    )
                    flags.append(
                        _finding(
                            "risky_action",
                            f"{action}: {name}",
                            entry,
                            action=action,
                            preceding_prompt=preceding,
                        )
                    )
        return flags


def _not_found_flags(prs: list[dict], prompts: list[_Entry]) -> list[dict]:
    """A ``pr_not_found`` review flag for each PR gh could not find.

    gh gives the same answer for a PR that does not exist (a placeholder in a
    test command) and one in a repository the user cannot see, so a person
    checks it rather than the scan passing it silently.
    """
    flags: list[dict] = []
    for item in prs:
        if item.get("state") != "NOT_FOUND":
            continue
        index = (item.get("evidence") or {}).get("index", -1)
        before = [prompt for prompt in prompts if prompt.index <= index]
        preceding = (
            {
                "index": before[-1].index,
                "timestamp": before[-1].timestamp,
                "excerpt": _excerpt(before[-1].text()),
            }
            if before
            else None
        )
        flags.append(
            {
                "code": "pr_not_found",
                "detail": f"{item['repository']}#{item['number']} ({item['how']}): "
                f"{item.get('note') or 'not found'}",
                "evidence": item.get("evidence"),
                "pr": item.get("url"),
                "preceding_prompt": preceding,
            }
        )
    return flags


def _url_repository(url: str) -> str | None:
    try:
        ref = pr_ref.parse_pull_request_url(url)
    except ValueError:
        return None
    return f"{ref.owner}/{ref.repo}".lower()


def scan(
    request: ScanRequest,
    *,
    now: dt.datetime | None = None,
    recent_days: float = DEFAULT_RECENT_DAYS,
    gh: GhRunner = default_gh_runner,
    app_data_dir: str | None = None,
) -> dict:
    """Scan one transcript. Never raises for a per-session problem."""
    scanner = _Scanner(
        request,
        now=now or dt.datetime.now(dt.timezone.utc),
        recent_days=recent_days,
        gh=gh,
        app_data_dir=app_data_dir,
    )
    try:
        return scanner.run()
    except Exception as err:  # noqa: BLE001 - one bad entry never aborts a batch
        scanner._error("scan", "internal", f"{type(err).__name__}: {err}")
        result = {
            "session_id": request.session_id,
            "transcript": request.transcript,
            "status": "error",
        }
        return scanner._empty(result)


def scan_batch(
    requests: typing.Sequence[ScanRequest],
    *,
    now: dt.datetime | None = None,
    recent_days: float = DEFAULT_RECENT_DAYS,
    gh: GhRunner = default_gh_runner,
    app_data_dir: str | None = None,
) -> list[dict]:
    moment = now or dt.datetime.now(dt.timezone.utc)
    return [
        scan(
            request,
            now=moment,
            recent_days=recent_days,
            gh=gh,
            app_data_dir=app_data_dir,
        )
        for request in requests
    ]


# -- formatting ---------------------------------------------------------------


def format_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=False, ensure_ascii=False)


def format_text(results: typing.Sequence[dict]) -> str:
    lines: list[str] = []
    for item in results:
        name = item.get("session_id") or item.get("transcript") or "(unnamed)"
        lines.append(f"{name}: {item.get('status')}")
        if item.get("status") == "ok":
            lines.append(
                f"  last activity: {item.get('last_activity_at') or 'unknown'}; "
                f"prompt days: {len(item.get('prompt_days') or [])}"
            )
        stops = item.get("hard_stops") or []
        flags = item.get("review_flags") or []
        if not stops:
            lines.append("  hard stops: none")
        for stop in stops:
            lines.append(f"  HARD STOP {stop['code']}: {stop['detail']}")
        for flag in flags:
            lines.append(f"  flag {flag['code']}: {flag['detail']}")
        for error in item.get("errors") or []:
            lines.append(
                f"  error [{error['step']}/{error['category']}]: {error['message']}"
            )
    return "\n".join(lines)

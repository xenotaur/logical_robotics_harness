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
_SHELL_WRITE_RE = re.compile(
    r"(?:>>?|\btee\b(?:\s+-a)?|\bcp\b|\bmv\b|\binstall\b)\s+[^|;&]*?"
    r"(?P<path>\S*\.claude/(?:projects/[^/\s'\"]+/)?memory(?:/\S*)?)"
)
_FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
_SHELL_TOOLS = {"Bash"}
_SESSION_DESTRUCTIVE_RE = re.compile(r"(archive|delete)_session$")

_ENV_PREFIX = r"(?:(?:[A-Za-z_][A-Za-z0-9_]*=\S*|sudo|command|exec|time)\s+)*"
_GIT_PREFIX = r"git(?:\s+(?:-C\s+\S+|-c\s+\S+|--\S+))*\s+"
_GH_PR_MERGE_RE = re.compile(r"^" + _ENV_PREFIX + r"gh\s+pr\s+merge\b")
_VCS_MERGE_RE = re.compile(r"\bvcs\s+merge\b")
_GIT_PUSH_RE = re.compile(r"^" + _ENV_PREFIX + _GIT_PREFIX + r"push\b(?P<rest>.*)$")
_GIT_BRANCH_D_RE = re.compile(
    r"^"
    + _ENV_PREFIX
    + _GIT_PREFIX
    + r"branch\b.*(?:\s-D\b|\s-[a-zA-Z]*D|--delete\s+--force|--force\s+--delete)"
)
_GIT_RESET_HARD_RE = re.compile(r"^" + _ENV_PREFIX + _GIT_PREFIX + r"reset\b.*--hard\b")
_RM_RE = re.compile(r"^" + _ENV_PREFIX + r"rm\b")
# `lrh memory write`, a shell alias for lrh (`L memory write`), or python running
# lrh's CLI module; matched after quoted strings are blanked, so text inside
# an echo or grep argument never counts.
_MEMORY_CLI_RE = re.compile(
    r"^"
    + _ENV_PREFIX
    + r"(?:\S*/)?(?:lrh|L|python[\d.]*\s+(?:-m\s+lrh(?:\.cli\.main)?|-c\s+Q))"
    r"\s+memory\s+write\b"
)
_HELP_RE = re.compile(r"(?:^|\s)(?:--help|-h)(?:\s|$)")
_QUOTED_RE = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")

# Commands that act on a PR (as opposed to reading it).
_PR_ACT_RE = re.compile(
    r"\bgh\s+pr\s+(?P<verb>review|comment|merge|edit|close|ready|checkout|reopen)"
    r"\s+(?P<target>\S+)"
)
_PR_API_ACT_RE = re.compile(
    r"\bgh\s+api\b[^\n]*?repos/(?P<repo>[\w.-]+/[\w.-]+)/pulls/(?P<number>\d+)/"
    r"(?:reviews|comments|merge|requested_reviewers)"
)
_GH_PR_CREATE_RE = re.compile(r"\bgh\s+pr\s+create\b")
_PR_URL_RE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
_REPO_FLAG_RE = re.compile(r"(?:--repo|-R)[=\s]+([\w.-]+/[\w.-]+)")

_HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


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
    return entry.kind == "user" and INTERRUPT_MARKER in entry.text()


def _excerpt(text: str, limit: int = EXCERPT_CHARS) -> str:
    flat = " ".join(_REMINDER_RE.sub("", text).split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _tool_uses(entry: _Entry) -> list[dict]:
    if entry.kind != "assistant":
        return []
    return [part for part in entry.parts() if part.get("type") == "tool_use"]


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


def strip_heredocs(command: str) -> str:
    """The command with heredoc bodies removed (they are data, not commands)."""
    lines = command.split("\n")
    kept: list[str] = []
    pending: list[str] = []
    for line in lines:
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        kept.append(line)
        pending.extend(match.group(2) for match in _HEREDOC_RE.finditer(line))
    return "\n".join(kept)


def shell_segments(command: str) -> list[str]:
    """Simple commands of a shell line, heredoc bodies removed.

    Splits on newlines, ``;``, ``&&``, ``||``, ``|`` and ``&`` outside quotes,
    and drops a leading ``(``, ``{``, ``then``, ``do``. A heuristic, not a
    shell parser: it errs towards reporting.
    """
    text = strip_heredocs(command)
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
        elif char == "\\" and index + 1 < len(text) and text[index + 1] == "\n":
            index += 1  # line continuation
            current.append(" ")
        elif char in "\n;|&":
            segments.append("".join(current))
            current = []
            if index + 1 < len(text) and text[index + 1] == char and char in "|&":
                index += 1
        else:
            current.append(char)
        index += 1
    segments.append("".join(current))
    cleaned = []
    for segment in segments:
        segment = segment.strip()
        segment = re.sub(r"^(?:[({]\s*|(?:then|do|else)\s+)+", "", segment)
        if segment:
            cleaned.append(segment)
    return cleaned


def _push_destinations(rest: str) -> list[str]:
    """Destination refs named in ``git push`` arguments (after the remote)."""
    words = [word.strip("'\"") for word in rest.split()]
    positional = [word for word in words if word and not word.startswith("-")]
    destinations = []
    for refspec in positional[1:]:
        refspec = refspec.lstrip("+")
        destination = refspec.split(":", 1)[1] if ":" in refspec else refspec
        destinations.append(destination)
    return destinations


def _is_main_ref(ref: str) -> bool:
    return ref in ("main", "refs/heads/main")


def risky_commands(command: str) -> list[str]:
    """Names of the risky actions in one shell command line."""
    found: list[str] = []
    for segment in shell_segments(command):
        if _GH_PR_MERGE_RE.search(segment):
            found.append("gh pr merge")
        elif _VCS_MERGE_RE.search(segment):
            found.append("lrh vcs merge")
        push = _GIT_PUSH_RE.search(segment)
        if push and any(_is_main_ref(ref) for ref in _push_destinations(push["rest"])):
            found.append("push to main")
        if _GIT_BRANCH_D_RE.search(segment):
            found.append("git branch -D")
        if _GIT_RESET_HARD_RE.search(segment):
            found.append("git reset --hard")
        if _RM_RE.search(segment):
            found.append("rm")
    return found


def memory_shell_write(command: str) -> str | None:
    """How a shell command writes memory, or None."""
    for segment in shell_segments(command):
        bare = _QUOTED_RE.sub("Q", segment)
        if _MEMORY_CLI_RE.search(bare) and not _HELP_RE.search(bare):
            return "memory write command"
        match = _SHELL_WRITE_RE.search(segment)
        if match:
            return f"shell write to {match['path']}"
    return None


def pr_targets(command: str) -> list[tuple[str | None, int, str]]:
    """``(repository or None, number, verb)`` for PRs a command acts on."""
    targets: list[tuple[str | None, int, str]] = []
    for segment in shell_segments(command):
        repo_flag = _REPO_FLAG_RE.search(segment)
        flag_repo = repo_flag.group(1) if repo_flag else None
        for match in _PR_ACT_RE.finditer(segment):
            target = match["target"].strip("'\"")
            url = _PR_URL_RE.match(target)
            if url:
                targets.append((url.group(1), int(url.group(2)), match["verb"]))
            elif target.isdigit():
                targets.append((flag_repo, int(target), match["verb"]))
        for match in _PR_API_ACT_RE.finditer(segment):
            targets.append((match["repo"], int(match["number"]), "api"))
        if _VCS_MERGE_RE.search(segment):
            for url in _PR_URL_RE.finditer(segment):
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
        self.entries: list[_Entry] = []
        self.malformed: list[int] = []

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
        stamps = [entry.timestamp for entry in conversation if entry.timestamp]
        result["entries"] = len(self.entries)
        result["malformed_lines"] = len(self.malformed)
        result["last_activity_at"] = max(stamps, key=_sort_key) if stamps else None
        days = sorted({entry.timestamp[:10] for entry in prompts if entry.timestamp})
        result["prompt_days"] = days
        repository = self._repository(conversation)
        result["repository"] = repository
        hard_stops: list[dict] = []
        review_flags: list[dict] = []
        hard_stops.extend(self._last_turn(conversation, prompts))
        prs, pr_stops = self._prs(conversation, repository)
        result["prs_acted_on"] = prs
        hard_stops.extend(pr_stops)
        recent = self._recent(conversation)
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

    def _repository(self, conversation: list[_Entry]) -> str | None:
        if self.request.repository:
            return self.request.repository
        if self.request.folder:
            return folder_repository(self.request.folder)
        cwds = [
            entry.data.get("cwd") for entry in conversation if entry.data.get("cwd")
        ]
        return folder_repository(cwds[-1]) if cwds else None

    def _last_turn(
        self, conversation: list[_Entry], prompts: list[_Entry]
    ) -> list[dict]:
        """Open question, open offer, or interrupt in the session's last turn."""
        if not conversation:
            return []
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
        question: tuple[str, _Entry] | None = None
        pending_cards: dict[str, tuple[str, _Entry]] = {}
        last_text: tuple[str, _Entry] | None = None
        for entry in tail:
            for result in _tool_results(entry):
                card = pending_cards.pop(str(result.get("tool_use_id")), None)
                if card and INTERRUPT_MARKER not in _result_text(result):
                    if question is card:
                        question = None
            if entry.kind != "assistant":
                continue
            for part in entry.parts():
                if part.get("type") == "text" and str(part.get("text", "")).strip():
                    last_text = (str(part["text"]).strip(), entry)
                if part.get("type") != "tool_use":
                    continue
                name = str(part.get("name", ""))
                tool_input = (
                    part.get("input") if isinstance(part.get("input"), dict) else {}
                )
                if name.endswith("wrap_up"):
                    ask = tool_input.get("ask")
                    question = (
                        (f"wrap-up ask: {_excerpt(str(ask))}", entry) if ask else None
                    )
                elif name == "AskUserQuestion":
                    asked = "; ".join(
                        str(item.get("question", ""))
                        for item in tool_input.get("questions") or []
                        if isinstance(item, dict)
                    )
                    question = (f"question card: {_excerpt(asked)}", entry)
                    pending_cards[str(part.get("id"))] = question
                elif name == "ExitPlanMode":
                    question = ("plan approval card", entry)
                    pending_cards[str(part.get("id"))] = question
        if question:
            stops.append(_finding("open_question", question[0], question[1]))
        elif last_text and not _is_interrupt(last):
            text, entry = last_text
            closing = text.rstrip()[-400:]
            if closing.endswith("?"):
                stops.append(
                    _finding(
                        "open_offer",
                        f"ends with a question: {_excerpt(closing.splitlines()[-1])!r}",
                        entry,
                    )
                )
            else:
                match = OFFER_RE.search(closing)
                if match:
                    line = next(
                        (
                            item
                            for item in closing.splitlines()
                            if match.group(0) in item
                        ),
                        closing,
                    )
                    stops.append(
                        _finding(
                            "open_offer",
                            f"offer phrase {match.group(0)!r}: {_excerpt(line)!r}",
                            entry,
                        )
                    )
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

    def _prs(
        self, conversation: list[_Entry], repository: str | None
    ) -> tuple[list[dict], list[dict]]:
        acted: dict[tuple[str | None, int], dict] = {}

        def note(repo: str | None, number: int, how: str, entry: _Entry) -> None:
            key = (repo.lower() if repo else None, number)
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
                if isinstance(repo, str) and isinstance(number, int):
                    note(repo, number, "linked", entry)
        for entry in conversation:
            for part in _tool_uses(entry):
                if part.get("name") not in _SHELL_TOOLS:
                    continue
                command = str((part.get("input") or {}).get("command", ""))
                for repo, number, verb in pr_targets(command):
                    note(repo or repository, number, verb, entry)
                if any(
                    _GH_PR_CREATE_RE.search(segment)
                    for segment in shell_segments(command)
                ):
                    pending_creates[str(part.get("id"))] = entry
            for result in _tool_results(entry):
                if str(result.get("tool_use_id")) in pending_creates:
                    created = pending_creates.pop(str(result.get("tool_use_id")))
                    for url in _PR_URL_RE.finditer(_result_text(result)):
                        note(url.group(1), int(url.group(2)), "created", created)
        prs: list[dict] = []
        stops: list[dict] = []
        for item in acted.values():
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

    def _recent(self, conversation: list[_Entry]) -> dict | None:
        stamped = [entry for entry in conversation if entry.timestamp]
        if not stamped:
            return None
        last = max(stamped, key=lambda entry: _sort_key(entry.timestamp))
        try:
            when = parse_timestamp(last.timestamp or "")
        except ScanError:
            return None
        age = self.now - when
        if age < dt.timedelta(days=self.recent_days):
            hours = max(age.total_seconds(), 0) / 3600
            return _finding(
                "recent_activity",
                f"last activity {last.timestamp} ({hours:.1f}h before "
                f"{self.now.isoformat()}; threshold {self.recent_days:g} day(s))",
                last,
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
                tool_input = (
                    part.get("input") if isinstance(part.get("input"), dict) else {}
                )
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


def _url_repository(url: str) -> str | None:
    try:
        ref = pr_ref.parse_pull_request_url(url)
    except ValueError:
        return None
    return f"{ref.owner}/{ref.repo}".lower()


def _sort_key(timestamp: str | None) -> dt.datetime:
    try:
        return parse_timestamp(timestamp or "")
    except ScanError:
        return dt.datetime.min.replace(tzinfo=dt.timezone.utc)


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

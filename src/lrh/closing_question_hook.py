"""Opt-in Claude Code ``PreToolUse`` hook for the closing-question box.

``lrh hooks closing-question`` reads a hook payload on stdin. For the Claude
desktop app's ``mcp__ccd_turn__wrap_up`` tool only, it denies a closing
question that offers ``/lrh-execute`` or ``/lrh-implement`` (or the plugin
forms ``/lrh:lrh-execute`` and ``/lrh:lrh-implement``) for a work item that
``/lrh-execute`` Step 1 would stop on. Every other call gets no decision.

Offers come from ``tool_input.ask`` and ``tool_input.actions[].label``. A
``WI-*`` ID directly after a command is an offer, and then an ID elsewhere in
the text ("instead of WI-Y") is ignored. If a command is present but no
``WI-*`` or ``WS-*`` ID directly follows any command ("Implement WI-X now with
/lrh-execute?"), every ``WI-*`` ID in the box is a fallback offer, except that
one which is ``resolved`` on ``origin/main`` is skipped. A workstream offer
(``/lrh-execute WS-X``) turns the fallback off and is not itself checked.

The check applies ``/lrh-execute`` Step 1's rules
(``lrh-execute/SKILL.md`` and ``references/creation-pr-check.md``) to a single
``origin/main`` snapshot, taken after one ``git fetch`` per call that offers at
least one ID:

- the work item is present there with ``status: proposed``;
- ``blocked`` is a bare YAML false there (missing, quoted, null or any other
  value denies);
- every ``depends_on`` entry is present there, in any bucket, with
  ``status: resolved``.

State is read live on every call, so a settled decision stops denying as soon
as its change reaches ``origin/main``. Design: D5 in
``project/design/open_prerequisite_closing_questions.md``.
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
import subprocess
import typing
from pathlib import Path

from lrh.control import parser

WRAP_UP_TOOL = "mcp__ccd_turn__wrap_up"
MAIN_REF = "refs/remotes/origin/main"
WORK_ITEMS_DIR = "project/work_items"
FETCH_TIMEOUT_SECONDS = 20
GIT_TIMEOUT_SECONDS = 10

# The lookbehind keeps a path such as ``docs/lrh-execute`` from counting as
# the command; the lookaheads do the same for ``/lrh-implementation`` and
# ``/lrh-execute/SKILL.md``, while allowing a sentence-ending period.
_COMMAND = (
    r"(?<![\w/:.-])(?P<command>/(?:lrh:)?lrh-(?:execute|implement))"
    r"(?![A-Za-z0-9_/-])(?!\.[A-Za-z])"
)
_WORK_ITEM_ID = r"WI-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*"
_COMMAND_RE = re.compile(_COMMAND)
# A command, then whitespace or backticks, then the WI-* or WS-* ID.
_OFFER_RE = re.compile(_COMMAND + rf"[\s`]+(?P<id>{_WORK_ITEM_ID})(?![A-Za-z0-9_-])")
_WORKSTREAM_OFFER_RE = re.compile(_COMMAND + r"[\s`]+WS-[A-Za-z0-9_]")
# A WI-* ID anywhere; ``<WI-ID>`` is a placeholder, not an ID.
_MENTION_RE = re.compile(
    rf"(?<![A-Za-z0-9_<-])(?P<id>{_WORK_ITEM_ID})(?![A-Za-z0-9_-])"
)
# The ID grammar is the one `lrh work-items validate` uses.
_WORK_ITEM_PATH_RE = re.compile(
    r"^project/work_items/[a-z]+/(WI-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*)\.md$"
)


@dataclasses.dataclass(frozen=True)
class Offer:
    """One work item the closing question offers to run."""

    work_item_id: str
    command: str
    # True when the ID was only mentioned next to no command, so the box as a
    # whole is read as offering it.
    fallback: bool = False

    @property
    def text(self) -> str:
        return f"{self.command} {self.work_item_id}"


class CheckError(Exception):
    """The origin/main snapshot could not be fetched or read."""


GitRunner = typing.Callable[[list[str], Path, int], subprocess.CompletedProcess]
Fetcher = typing.Callable[[Path], None]


def find_offers(tool_input: object) -> list[Offer]:
    """Return the work items offered in ``ask`` and the action labels, in order.

    The first offer of each ID wins; later repeats are dropped. With no ID
    directly after any command, a bare command makes every mentioned ID a
    fallback offer, named with the first command found.
    """

    if not isinstance(tool_input, dict):
        return []
    texts: list[str] = []
    ask = tool_input.get("ask")
    if isinstance(ask, str):
        texts.append(ask)
    actions = tool_input.get("actions")
    if isinstance(actions, list):
        for action in actions:
            if isinstance(action, dict) and isinstance(action.get("label"), str):
                texts.append(action["label"])
    offers: list[Offer] = []
    seen: set[str] = set()
    for text in texts:
        for match in _OFFER_RE.finditer(text):
            work_item_id = match.group("id")
            if work_item_id not in seen:
                seen.add(work_item_id)
                offers.append(Offer(work_item_id, match.group("command")))
    if offers or any(_WORKSTREAM_OFFER_RE.search(text) for text in texts):
        return offers
    commands = (_COMMAND_RE.search(text) for text in texts)
    command = next((match.group("command") for match in commands if match), None)
    if command is None:
        return []
    mentioned = dict.fromkeys(
        match.group("id") for text in texts for match in _MENTION_RE.finditer(text)
    )
    return [Offer(work_item_id, command, fallback=True) for work_item_id in mentioned]


def find_project_root(cwd: Path) -> Path | None:
    """Nearest directory at or above ``cwd`` holding ``project/work_items``."""

    try:
        start = cwd.resolve()
        for candidate in (start, *start.parents):
            if (candidate / WORK_ITEMS_DIR).is_dir():
                return candidate
    except (OSError, ValueError):
        return None
    return None


def _git_env() -> dict[str, str]:
    env = dict(os.environ)
    # No credential prompts. The user's own ssh setup (GIT_SSH_COMMAND,
    # GIT_SSH, core.sshCommand) is left alone; the fetch timeout bounds a
    # passphrase prompt that cannot be answered.
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def run_git(args: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    """Run git in ``cwd`` without prompting; raise ``CheckError`` if it can't run."""

    try:
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            # Undecodable git output must not crash the hook (a crash lets the
            # call through); replace bad bytes instead.
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=_git_env(),
        )
    except subprocess.TimeoutExpired as err:
        raise CheckError(f"git {args[0]} timed out after {timeout}s") from err
    except OSError as err:
        raise CheckError(f"git could not be run: {err}") from err


def _short_stderr(result: subprocess.CompletedProcess) -> str:
    return " ".join((result.stderr or "").split())[:300]


def fetch_origin_main(project_root: Path, git: GitRunner = run_git) -> None:
    """Update ``origin/main`` from origin once; raise ``CheckError`` on failure."""

    result = git(
        [
            "fetch",
            "--quiet",
            "--no-tags",
            "--no-write-fetch-head",
            "origin",
            f"+refs/heads/main:{MAIN_REF}",
        ],
        project_root,
        FETCH_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        detail = _short_stderr(result) or f"exit status {result.returncode}"
        raise CheckError(f"git fetch origin main failed: {detail}")


class _Snapshot:
    """Work-item files on one ``origin/main`` commit."""

    def __init__(self, project_root: Path, git: GitRunner) -> None:
        self._root = project_root
        self._git = git
        result = git(
            ["rev-parse", "--verify", "--quiet", f"{MAIN_REF}^{{commit}}"],
            project_root,
            GIT_TIMEOUT_SECONDS,
        )
        commit = result.stdout.strip()
        if result.returncode != 0 or not commit:
            raise CheckError("origin/main could not be resolved after the fetch")
        self.commit = commit
        # Paths relative to the project root, as /lrh-execute Step 1 reads them.
        listing = git(
            ["ls-tree", "-r", "--name-only", commit, "--", f"{WORK_ITEMS_DIR}/"],
            project_root,
            GIT_TIMEOUT_SECONDS,
        )
        if listing.returncode != 0:
            raise CheckError(
                f"the work items on origin/main could not be listed: "
                f"{_short_stderr(listing)}"
            )
        self._paths: dict[str, list[str]] = {}
        for line in listing.stdout.splitlines():
            match = _WORK_ITEM_PATH_RE.match(line.strip())
            if match:
                self._paths.setdefault(match.group(1), []).append(line.strip())

    def paths(self, work_item_id: str) -> list[str]:
        return self._paths.get(work_item_id, [])

    def frontmatter(self, path: str) -> dict:
        """Parsed frontmatter of ``path``; raise ``ValueError`` if unreadable."""

        result = self._git(
            ["show", f"{self.commit}:./{path}"], self._root, GIT_TIMEOUT_SECONDS
        )
        if result.returncode != 0:
            raise ValueError(f"git show failed: {_short_stderr(result)}")
        return parser.parse_markdown_text(result.stdout).frontmatter


def _quote(text: str) -> str:
    """Wrap ``text`` in double quotes, keeping it exactly as written."""
    return f'"{text}"'


def _blocked_finding(work_item_id: str, frontmatter: dict) -> str | None:
    if "blocked" not in frontmatter:
        return (
            f"{work_item_id} has no `blocked` field on origin/main, so whether it "
            f"is blocked could not be read"
        )
    blocked = frontmatter["blocked"]
    if blocked is False:
        return None
    if blocked is True:
        reason = frontmatter.get("blocked_reason")
        if isinstance(reason, str) and reason.strip():
            return (
                f"{work_item_id} is marked blocked on origin/main: "
                f"{_quote(reason.strip())}"
            )
        if reason is not None and not isinstance(reason, str):
            return (
                f"{work_item_id} is marked blocked on origin/main, and its "
                f"blocked_reason is not text, so it could not be quoted"
            )
        return (
            f"{work_item_id} is marked blocked on origin/main, and no "
            f"blocked_reason is recorded"
        )
    return (
        f"{work_item_id}'s `blocked` value on origin/main ({blocked!r}) "
        f"is not a bare YAML boolean, so whether it is blocked could not be read"
    )


def _dependency_finding(
    work_item_id: str, frontmatter: dict, snapshot: _Snapshot
) -> str | None:
    if "depends_on" not in frontmatter:
        return None
    depends_on = frontmatter["depends_on"]
    if not isinstance(depends_on, list):
        return (
            f"{work_item_id}'s `depends_on` on origin/main is not a list, so its "
            f"dependencies could not be read"
        )
    for entry in depends_on:
        if not isinstance(entry, str) or not entry.strip():
            return (
                f"{work_item_id}'s `depends_on` on origin/main has an entry "
                f"({entry!r}) that is not a work item ID"
            )
        dependency = entry.strip()
        paths = snapshot.paths(dependency)
        if not paths:
            return (
                f"{work_item_id} depends on {dependency}, which is not on "
                f"origin/main in any status bucket"
            )
        if len(paths) > 1:
            return (
                f"{work_item_id} depends on {dependency}, which is in more than "
                f"one status bucket on origin/main, so its status could not be read"
            )
        try:
            status = snapshot.frontmatter(paths[0]).get("status")
        except ValueError as err:
            return (
                f"{work_item_id} depends on {dependency}, whose file on "
                f"origin/main could not be read ({err})"
            )
        if status != "resolved":
            shown = status if isinstance(status, str) else repr(status)
            return (
                f"{work_item_id} depends on {dependency}, which is "
                f"`status: {shown}` on origin/main, not resolved"
            )
    return None


def check_work_item(work_item_id: str, snapshot: _Snapshot) -> str | None:
    """Why ``/lrh-execute`` Step 1 would stop on this item, or ``None``."""

    paths = snapshot.paths(work_item_id)
    if not paths:
        return (
            f"{work_item_id} is not on origin/main (a PR that files or reopens it "
            f"may not have landed yet)"
        )
    if len(paths) > 1:
        return (
            f"{work_item_id} is in more than one status bucket on origin/main, so "
            f"its status could not be read"
        )
    try:
        frontmatter = snapshot.frontmatter(paths[0])
    except ValueError as err:
        return f"{work_item_id}'s file on origin/main could not be read ({err})"
    status = frontmatter.get("status")
    if status != "proposed":
        shown = status if isinstance(status, str) else repr(status)
        return (
            f"{work_item_id} is `status: {shown}` on origin/main; only a proposed "
            f"work item can be executed"
        )
    return _blocked_finding(work_item_id, frontmatter) or _dependency_finding(
        work_item_id, frontmatter, snapshot
    )


def _is_resolved(work_item_id: str, snapshot: _Snapshot) -> bool:
    """Whether the item is plainly ``status: resolved`` on the snapshot."""

    paths = snapshot.paths(work_item_id)
    if len(paths) != 1:
        return False
    try:
        return snapshot.frontmatter(paths[0]).get("status") == "resolved"
    except ValueError:
        return False


_FALLBACK_RETRY = (
    "Before retrying, remove the bare command from `ask` and every button label; "
    "only if the command is meant for something else, remove the work item ID "
    "instead. Keeping both is denied again."
)


def _deny_reason(offer: Offer, finding: str) -> str:
    if offer.fallback:
        return (
            f"lrh closing-question hook: this closing question names "
            f"{offer.work_item_id} and has a bare `{offer.command}`, but "
            f"/lrh-execute would stop on that item: {finding}. Do not offer to run "
            f"it; ask the user about what it is waiting on. {_FALLBACK_RETRY} "
            f"If you mention `{offer.text}`, put it only in your closing message "
            f'text as "After that (not actionable yet): {offer.text}".'
        )
    return (
        f"lrh closing-question hook: this closing question offers `{offer.text}`, "
        f"but /lrh-execute would stop on it: {finding}. Ask the user about what "
        f"{offer.work_item_id} is waiting on instead. If you mention "
        f"`{offer.text}`, put it only in your closing message text as "
        f'"After that (not actionable yet): {offer.text}", never in `ask` or a '
        f"button label, where this hook denies it again."
    )


def _fetch_failed_reason(offers: list[Offer], detail: str) -> str:
    if offers[0].fallback:
        named = ", ".join(offer.work_item_id for offer in offers)
        return (
            f"lrh closing-question hook: this closing question names {named} and "
            f"has a bare `{offers[0].command}`, but origin/main could not be "
            f"checked ({detail}), so whether it is ready is unknown. Tell the user "
            f"the check failed. {_FALLBACK_RETRY}"
        )
    offered = ", ".join(f"`{offer.text}`" for offer in offers)
    return (
        f"lrh closing-question hook: this closing question offers {offered}, but "
        f"origin/main could not be checked ({detail}), so whether it is ready is "
        f"unknown. Tell the user the check failed, and ask about something else or "
        f"set no question. Put any such command only in your closing message text "
        f'as "After that (not actionable yet)", never in `ask` or a button label.'
    )


def evaluate(
    payload: object,
    *,
    default_cwd: Path | None = None,
    fetch: Fetcher | None = None,
    git: GitRunner = run_git,
) -> str | None:
    """Return a deny reason for this hook payload, or ``None`` for no decision."""

    if not isinstance(payload, dict) or payload.get("tool_name") != WRAP_UP_TOOL:
        return None
    offers = find_offers(payload.get("tool_input"))
    if not offers:
        return None
    cwd_value = payload.get("cwd")
    cwd = Path(cwd_value) if isinstance(cwd_value, str) and cwd_value else None
    cwd = cwd or default_cwd or Path.cwd()
    project_root = find_project_root(cwd)
    if project_root is None:
        return None
    try:
        if fetch is None:
            fetch_origin_main(project_root, git)
        else:
            fetch(project_root)
        snapshot = _Snapshot(project_root, git)
    except CheckError as err:
        return _fetch_failed_reason(offers, str(err))
    for offer in offers:
        try:
            if offer.fallback and _is_resolved(offer.work_item_id, snapshot):
                continue
            finding = check_work_item(offer.work_item_id, snapshot)
        except CheckError as err:
            finding = f"{offer.work_item_id} could not be checked ({err})"
        except Exception as err:  # noqa: BLE001 - fail safe inside an LRH repo
            finding = (
                f"{offer.work_item_id} could not be checked "
                f"({type(err).__name__}: {err})"
            )
        if finding:
            return _deny_reason(offer, finding)
    return None


def deny_output(reason: str) -> dict:
    """The ``PreToolUse`` hook output that denies the call with ``reason``."""

    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def run(stdin_text: str, **kwargs: typing.Any) -> str:
    """Hook entry point: the text to print (empty for no decision)."""

    try:
        payload = json.loads(stdin_text)
    except ValueError:
        return ""
    reason = evaluate(payload, **kwargs)
    return json.dumps(deny_output(reason)) if reason else ""

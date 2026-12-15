"""Output formatters for GitHub integration commands."""

from __future__ import annotations

import json
import re

from lrh.integrations.github import pr_ref


def format_comments(data: dict[str, object]) -> str:
    review_comments = data.get("review_comments")
    issue_comments = data.get("issue_comments")
    review_count = len(review_comments) if isinstance(review_comments, list) else 0
    issue_count = len(issue_comments) if isinstance(issue_comments, list) else 0
    return f"review_comments={review_count}\nissue_comments={issue_count}"


def _collect_threads(data: object) -> list[dict[str, object]]:
    threads = (
        data.get("data", {})
        .get("repository", {})
        .get("pullRequest", {})
        .get("reviewThreads", {})
        .get("nodes", [])
        if isinstance(data, dict)
        else []
    )
    return [thread for thread in threads if isinstance(thread, dict)]


def collect_thread_ids(data: object) -> set[str]:
    """Return the set of thread IDs present in the raw GraphQL payload."""
    return {
        thread["id"]
        for thread in _collect_threads(data)
        if isinstance(thread.get("id"), str)
    }


def resolved_thread_ids(data: object) -> set[str]:
    """Return the set of thread IDs already marked isResolved=true."""
    return {
        thread["id"]
        for thread in _collect_threads(data)
        if isinstance(thread.get("id"), str) and bool(thread.get("isResolved", False))
    }


def _matches_state(
    thread: dict[str, object], state: str, *, extra_ids: set[str] | None = None
) -> bool:
    is_resolved = bool(thread.get("isResolved", False))
    is_outdated = bool(thread.get("isOutdated", False))
    if state == "all":
        return True
    if state == "resolved":
        return is_resolved
    if state == "outdated":
        return is_outdated
    # state == "unresolved" (default): extra_ids only ever widens this
    # branch (surfacing a specific outdated-but-unresolved thread that
    # would otherwise be excluded) -- it must not leak into the "all",
    # "resolved", or "outdated" branches above, which have their own,
    # unrelated meanings.
    thread_id = thread.get("id")
    if (
        extra_ids
        and isinstance(thread_id, str)
        and thread_id in extra_ids
        and not is_resolved
    ):
        return True
    return not is_resolved and not is_outdated


def _line_range(thread: dict[str, object]) -> str:
    start = thread.get("startLine")
    line = thread.get("line")
    if isinstance(start, int) and isinstance(line, int):
        return f"L{start}-L{line}"
    if isinstance(line, int):
        return f"L{line}"
    return "L?"


def format_threads_review(
    data: object,
    *,
    state: str,
    show_pr: bool,
    include_author: bool,
    include_url: bool,
    ref: pr_ref.PullRequestRef,
    extra_ids: set[str] | None = None,
) -> str:
    lines: list[str] = []
    if show_pr:
        lines.append(f"PR: {ref.owner}/{ref.repo}#{ref.number}")
    for thread in _collect_threads(data):
        if not _matches_state(thread, state, extra_ids=extra_ids):
            continue
        lines.append("---")
        path = (
            thread.get("path") if isinstance(thread.get("path"), str) else "<unknown>"
        )
        lines.append(f"{path}:{_line_range(thread)}")
        diff_hunk = thread.get("diffHunk")
        if isinstance(diff_hunk, str) and diff_hunk:
            lines.append("```diff")
            lines.append(diff_hunk)
            lines.append("```")
        comments = thread.get("comments", {})
        nodes = comments.get("nodes", []) if isinstance(comments, dict) else []
        if nodes and isinstance(nodes[-1], dict):
            latest = nodes[-1]
            body = latest.get("body") if isinstance(latest.get("body"), str) else ""
            lines.append(body)
            author = (
                latest.get("author") if isinstance(latest.get("author"), dict) else {}
            )
            if include_author and isinstance(author.get("login"), str):
                lines.append(f"author: {author['login']}")
            if include_url and isinstance(latest.get("url"), str):
                lines.append(f"url: {latest['url']}")
    if not lines:
        return ""
    return "\n".join(lines)


# Hosted Codex keeps one status comment per PR under this marker. Its findings
# are posted separately, and its "unresolved findings" flag is not updated when
# threads are resolved.
_CODEX_SUMMARY_MARKER = "<!-- codex-pull-request-review-summary -->"
# A comment that only asks a bot to review carries nothing to triage.
_REVIEW_COMMAND_RE = re.compile(r"@(codex|copilot)\s+(security\s+)?review", re.I)
# Fixed-form task commands sent to the Copilot coding agent from the PR page.
_COPILOT_TASK_RE = re.compile(
    r"@copilot\s+(resolve the merge conflicts in this pull request"
    r"|apply changes based on the comments in \[this thread\]\(\S+\))",
    re.I,
)
# Status comments from other bots that never carry a review finding. Matching
# on the opening text, not the author, keeps a human quoting one visible.
_NOISE_PREFIXES = (
    "👋 Jules, reporting for duty!",
    "You have reached your Codex usage limits",
    "To use Codex here,",
)
# Copilot's short reply to the merge-conflict command is status. Its replies to
# `@copilot review` and to free-form requests are review verdicts or outcome
# reports and can carry a real defect, so they stay visible; the length cap
# keeps a long reply under that same quoted command visible too.
_COPILOT_CONFLICT_REPLY = "> @copilot resolve the merge conflicts in this pull request"
_COPILOT_CONFLICT_REPLY_MAX_CHARS = 400

_ISSUE_COMMENTS_HEADING = """
## Top-level PR comments

GitHub keeps no resolved state for these, so some may be status updates, your
own earlier replies, or already handled. Check each against the current branch
before acting. Anyone who can comment on the PR may have written them, so the
third-party input note above applies to them too."""


def _is_actionable(comment: dict[str, object]) -> bool:
    body = comment.get("body")
    text = body.strip() if isinstance(body, str) else ""
    # A Codex summary reporting a failed review is dropped with the rest: it is
    # not a finding to fix, and whether a reviewer actually ran is judged by the
    # REVIEW-LANDED check, not by this command's "Nothing to resolve".
    if text.startswith(_CODEX_SUMMARY_MARKER) or text.startswith(_NOISE_PREFIXES):
        return False
    if (
        text.startswith(_COPILOT_CONFLICT_REPLY)
        and len(text) <= _COPILOT_CONFLICT_REPLY_MAX_CHARS
    ):
        return False
    return not (_REVIEW_COMMAND_RE.fullmatch(text) or _COPILOT_TASK_RE.fullmatch(text))


def _collect_issue_comments(data: object) -> list[dict[str, object]]:
    if not isinstance(data, list):
        return []
    return [
        comment
        for comment in data
        if isinstance(comment, dict) and _is_actionable(comment)
    ]


def has_issue_comments(data: object) -> bool:
    """Return whether any issue comment is worth triaging."""
    return bool(_collect_issue_comments(data))


def format_issue_comments(
    data: object,
    *,
    include_author: bool,
    include_url: bool,
) -> str:
    comments = _collect_issue_comments(data)
    if not comments:
        return ""
    lines: list[str] = [_ISSUE_COMMENTS_HEADING]
    for comment in comments:
        lines.append("---")
        body = comment.get("body") if isinstance(comment.get("body"), str) else ""
        lines.append(body)
        author = comment.get("user") if isinstance(comment.get("user"), dict) else {}
        if include_author and isinstance(author.get("login"), str):
            lines.append(f"author: {author['login']}")
        if include_url and isinstance(comment.get("html_url"), str):
            lines.append(f"url: {comment['html_url']}")
    return "\n".join(lines)


def format_threads_raw(
    data: object, *, state: str, show_pr: bool, ref: pr_ref.PullRequestRef
) -> str:
    payload: dict[str, object] = {
        "threads": [t for t in _collect_threads(data) if _matches_state(t, state)],
    }
    if show_pr:
        payload["pull_request"] = {
            "owner": ref.owner,
            "repo": ref.repo,
            "number": ref.number,
        }
    return json.dumps(payload, indent=2, sort_keys=True)


def has_threads_for_state(data: object, *, state: str) -> bool:
    """Return whether at least one review thread matches the requested state."""
    for thread in _collect_threads(data):
        if _matches_state(thread, state):
            return True
    return False

"""Render a steward snapshot (schema v1) into the work dashboard page.

The page follows PROP-LRH-WORK-DASHBOARD Decisions 5-6: a count header, then
Needs you, Threads, Parked, Ready to close, Unsorted and Ready to start. All
figures shown (counts, ages, staleness) are derived here from the snapshot;
none are stored in it.

Safety rules, each covered by tests:

- Every snapshot value is HTML-escaped with ``html.escape`` and shown exactly
  as written: no markup is applied to titles, questions or replies.
- The snapshot is embedded as JSON in a ``<script type="application/json">``
  element, with ``<``, ``>``, ``&``, U+2028 and U+2029 escaped so no value
  can close the element.
- The page loads nothing external. Links are either same-page ``#fragment``
  anchors or ``https://`` URLs: a PR key links to its GitHub page, and an
  ``https://`` URL inside free text becomes a link. The one exception is a
  session title on the ``standalone`` page, which links to the desktop app's
  ``claude://`` address for that session, built here from a validated session
  id and never copied from the snapshot. The artifact viewer refuses such
  links, so the ``artifact`` page shows the title as text with a button that
  copies that address. Anything else is text.
- Status is shown as a text label plus a shape, never colour alone.
"""

from __future__ import annotations

import datetime
import html
import importlib.resources as resources
import json
import re
import typing

from lrh import steward_snapshot
from lrh.conversations import deeplink

FORMATS = ("artifact", "standalone")

STALE_HOURS = steward_snapshot.STALE_VERIFICATION_HOURS

# Lifecycle value -> (shape, label). The shape is decorative; the label
# always carries the meaning.
LIFECYCLE_DISPLAY = {
    "waiting_on_user": ("◆", "Waiting on you"),
    "working": ("●", "Working"),
    "parked": ("◐", "Parked"),
    "cleanup": ("▲", "Cleanup"),
    "done": ("✓", "Done"),
    "ready_to_archive": ("■", "Ready to archive"),
    "archived": ("○", "Archived"),
}

# Needs-you groups in display order (Decision 5): outside steps, merges, one
# reply to resume, real decisions, then close-outs last.
NEEDS_GROUPS = (
    ("outside", "Outside steps", "Do these outside any session."),
    ("merge", "Merges", "Land a PR with one reply."),
    ("reply", "One reply to resume", "A yes, or a choice, gets the session moving."),
    ("decision", "Real decisions", "These need your judgment."),
    (
        "closeout",
        "Close-outs",
        "The task is done or the question is moot; close the session out.",
    ),
)

# Scan hard stops that mean the session ended by asking the maintainer
# something, with the label each is shown under.
SIGNAL_LABELS = {"open_question": "Question", "open_offer": "Offer"}

_URL_RE = re.compile(r"https://[^\s<>\"'`]+")
_URL_TRAILING = ".,;:!?)]}"
_PLACEHOLDER_RE = re.compile(r"\{\{(TITLE|CONTENT|SNAPSHOT_JSON)\}\}")


class RenderError(ValueError):
    """The snapshot is invalid and cannot be rendered."""


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def esc(value: object) -> str:
    """Escape a value for HTML text or attributes, exactly as written."""
    return html.escape("" if value is None else str(value), quote=True)


def linkify(value: object) -> str:
    """Escape free text, turning each ``https://`` URL in it into a link."""
    text = "" if value is None else str(value)
    parts: list[str] = []
    position = 0
    for match in _URL_RE.finditer(text):
        url = match.group(0)
        while url and url[-1] in _URL_TRAILING:
            url = url[:-1]
        if url == "https://":
            continue
        start, end = match.start(), match.start() + len(url)
        parts.append(esc(text[position:start]))
        parts.append(f'<a href="{esc(url)}">{esc(url)}</a>')
        position = end
    parts.append(esc(text[position:]))
    return "".join(parts)


def pr_url(key: str) -> str | None:
    """The GitHub URL for a PR key ``owner/repo#n``, or ``None``."""
    if not steward_snapshot.is_pr_key(key):
        return None
    repo, number = key.split("#", 1)
    return f"https://github.com/{repo}/pull/{number}"


def pr_link(key: object) -> str:
    url = pr_url(key) if isinstance(key, str) else None
    if url is None:
        return esc(key)
    return f'<a href="{esc(url)}">{esc(key)}</a>'


def session_url(session_id: object) -> str | None:
    """The desktop app's address for a session, or ``None`` for an unsafe id.

    Uses the route shared with ``lrh sessions deeplink`` and the LRH Console,
    which accepts only ``local_`` plus a UUID.
    """
    if not steward_snapshot.is_session_id(session_id):
        return None
    return deeplink.link_for(f"claude-app:{session_id}")


def session_name(session: dict[str, typing.Any], *, link: bool) -> str:
    """The exact session title, with a way to reach the session.

    With ``link`` the title links to the session; without it, a button copies
    that address, since the app cannot find a session by its id. An id with
    no known address gets neither.
    """
    title = f'<span class="session-title">{esc(session.get("title"))}</span>'
    url = session_url(session.get("session_id"))
    if url is None:
        return title
    if link:
        return f'<a class="session-link" href="{esc(url)}">{title}</a>'
    return (
        f'{title} <button type="button" class="copy copy-link" '
        f'data-session-link="{esc(url)}" '
        f'aria-label="Copy session link: {esc(session.get("title"))}">'
        "Copy session link</button>"
    )


def hours_before(earlier: object, later: datetime.datetime | None) -> float | None:
    """Hours from timestamp ``earlier`` to ``later``; ``None`` if unknown."""
    start = steward_snapshot.parse_timestamp(earlier)
    if start is None or later is None:
        return None
    return (later - start).total_seconds() / 3600.0


def describe_age(hours: float | None) -> str:
    """Plain words for an age measured back from the snapshot time."""
    if hours is None:
        return "age unknown"
    if hours < 0:
        return "after the snapshot"
    if hours < 1:
        return f"{int(round(hours * 60))} min before the snapshot"
    if hours < 48:
        return f"{hours:.0f} h before the snapshot"
    return f"{hours / 24:.0f} days before the snapshot"


def time_tag(value: object) -> str:
    return f'<time datetime="{esc(value)}">{esc(value)}</time>'


def status_badge(lifecycle: object) -> str:
    shape, label = LIFECYCLE_DISPLAY.get(str(lifecycle), ("?", str(lifecycle)))
    return (
        f'<span class="status status-{esc(lifecycle)}">'
        f'<span class="shape" aria-hidden="true">{shape}</span> {esc(label)}</span>'
    )


def sha_text(value: object) -> str:
    """A head SHA shown in full, so commits sharing a prefix stay distinct."""
    return esc(value) if value else "unknown"


def _list(value: object) -> list[typing.Any]:
    return value if isinstance(value, list) else []


def _dict(value: object) -> dict[str, typing.Any]:
    return value if isinstance(value, dict) else {}


# ---------------------------------------------------------------------------
# Derived facts
# ---------------------------------------------------------------------------


def needs_group(session: dict[str, typing.Any]) -> str:
    """The one Needs-you group for a waiting session.

    First match wins, in this order: ``outside_step``; ``moot`` (whatever
    ``task_done`` says); ``real_decision``; a ``closeout`` gate with
    ``task_done``; a ``merge`` gate; then any other ask (``simple_yes`` or
    ``choose``). Every ask kind is covered, so no session is left out.
    """
    ask = _dict(session.get("ask"))
    kind, gate = ask.get("kind"), ask.get("gate")
    if kind == "outside_step":
        return "outside"
    if kind == "moot":
        return "closeout"
    if kind == "real_decision":
        return "decision"
    if gate == "closeout" and session.get("task_done") is True:
        return "closeout"
    if gate == "merge":
        return "merge"
    return "reply"


def staleness(
    session: dict[str, typing.Any],
    prs: dict[str, typing.Any],
    generated: datetime.datetime | None,
) -> list[str]:
    """Why a card needs checking before its reply is sent; empty if fresh.

    A card is stale when it has no evidence, when its evidence or any locked
    PR's check is more than 24 hours older than the snapshot, or when any
    lock's head SHA differs from the PR's recorded head.
    """
    reasons: list[str] = []
    verified = session.get("verified")
    if not isinstance(verified, dict):
        reasons.append("no evidence recorded")
    else:
        age = hours_before(verified.get("at"), generated)
        if age is not None and age > STALE_HOURS:
            reasons.append("evidence is more than 24 h old")
    for lock in _list(_dict(session.get("ask")).get("locks")):
        lock = _dict(lock)
        key = lock.get("pr")
        pr = _dict(prs.get(key)) if isinstance(key, str) else {}
        age = hours_before(pr.get("checked_at"), generated)
        if age is not None and age > STALE_HOURS:
            reasons.append(f"{key} was checked more than 24 h ago")
        if head_moved(lock.get("head_sha"), pr.get("head_sha")):
            reasons.append(f"{key} head moved since the reply was written")
    # Locking the same PR twice must not repeat a reason.
    return list(dict.fromkeys(reasons))


def head_moved(locked: object, recorded: object) -> bool:
    """True when a lock's SHA and the PR's recorded head name different commits.

    The schema does not fix SHA length, so a short SHA that prefixes the
    other (``aaaaaaa`` and ``aaaaaaa1234...``) is the same commit.
    """
    if not isinstance(locked, str) or not isinstance(recorded, str):
        return False
    if not locked or not recorded:
        return False
    return not (locked.startswith(recorded) or recorded.startswith(locked))


def thread_tree(
    threads: list[dict[str, typing.Any]],
) -> tuple[list[str], dict[str, list[str]], dict[str, dict[str, typing.Any]]]:
    """Roots, children by parent, and threads by id, in declared order."""
    by_id = {t["id"]: t for t in threads if isinstance(t.get("id"), str)}
    children: dict[str, list[str]] = {thread_id: [] for thread_id in by_id}
    roots: list[str] = []
    for thread_id, thread in by_id.items():
        parent = thread.get("parent")
        if isinstance(parent, str) and parent in by_id:
            children[parent].append(thread_id)
        else:
            roots.append(thread_id)
    return roots, children, by_id


def subtree_counts(
    thread_id: str,
    children: dict[str, list[str]],
    sessions_by_thread: dict[str, list[dict[str, typing.Any]]],
) -> dict[str, int]:
    """Lifecycle counts for a thread and all its descendants."""
    counts: dict[str, int] = {}
    stack = [thread_id]
    while stack:
        current = stack.pop()
        for session in sessions_by_thread.get(current, []):
            lifecycle = str(session.get("lifecycle"))
            counts[lifecycle] = counts.get(lifecycle, 0) + 1
        stack.extend(children.get(current, []))
    return counts


def _counts_html(counts: dict[str, int]) -> str:
    if not counts:
        return '<span class="counts muted">no sessions</span>'
    items = []
    for lifecycle, (shape, label) in LIFECYCLE_DISPLAY.items():
        if counts.get(lifecycle):
            items.append(
                f'<span class="count status-{lifecycle}">'
                f'<span class="shape" aria-hidden="true">{shape}</span> '
                f"{counts[lifecycle]} {esc(label.lower())}</span>"
            )
    return f'<span class="counts">{"".join(items)}</span>'


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------


class _Context:
    """Lookups shared by the section renderers."""

    def __init__(self, snapshot: dict[str, typing.Any], *, link_sessions: bool) -> None:
        self.snapshot = snapshot
        self.link_sessions = link_sessions
        self.generated = steward_snapshot.parse_timestamp(snapshot.get("generated_at"))
        self.prs: dict[str, typing.Any] = _dict(snapshot.get("prs"))
        self.sessions = [
            s for s in _list(snapshot.get("sessions")) if isinstance(s, dict)
        ]
        self.threads = [
            t for t in _list(snapshot.get("threads")) if isinstance(t, dict)
        ]
        self.roots, self.children, self.threads_by_id = thread_tree(self.threads)
        self.sessions_by_id = {s.get("session_id"): s for s in self.sessions}
        self.sessions_by_thread: dict[str, list[dict[str, typing.Any]]] = {}
        for session in self.sessions:
            thread_id = _dict(session.get("thread")).get("id")
            if isinstance(thread_id, str):
                self.sessions_by_thread.setdefault(thread_id, []).append(session)

    def thread_title(self, thread_id: object) -> str:
        thread = (
            self.threads_by_id.get(thread_id) if isinstance(thread_id, str) else None
        )
        return str(thread.get("title")) if thread else str(thread_id)

    def session_label(self, session: dict[str, typing.Any]) -> str:
        """The session's name, with its sidebar group when it has one."""
        title = session_name(session, link=self.link_sessions)
        group = session.get("sidebar_group")
        if group:
            title += f' <span class="group">in {esc(group)}</span>'
        return title

    def evidence(self, session: dict[str, typing.Any]) -> str:
        verified = session.get("verified")
        if not isinstance(verified, dict):
            return '<span class="evidence">No evidence recorded.</span>'
        age = describe_age(hours_before(verified.get("at"), self.generated))
        return (
            f'<span class="evidence">Checked by {esc(verified.get("by"))} via '
            f'{esc(verified.get("method"))}, {time_tag(verified.get("at"))} '
            f"({esc(age)}).</span>"
        )

    def pr_summary(self, key: object) -> str:
        pr = _dict(self.prs.get(key)) if isinstance(key, str) else {}
        bits = [pr_link(key)]
        if pr:
            bits.append(esc(pr.get("state")))
            ci = _dict(pr.get("ci"))
            if ci:
                bits.append(f"CI {esc(ci.get('passed'))}/{esc(ci.get('total'))}")
            if pr.get("mergeable"):
                bits.append(esc(pr.get("mergeable")))
            open_threads = pr.get("open_threads")
            if (
                isinstance(open_threads, int)
                and not isinstance(open_threads, bool)
                and open_threads > 0
            ):
                bits.append(f"{pr['open_threads']} open threads")
        return " · ".join(bits)

    def pr_lines(self, session: dict[str, typing.Any]) -> str:
        """Every PR of a session, one per line, for a table cell."""
        return "<br>".join(
            self.pr_summary(key) for key in _list(session.get("prs")) if key
        )

    def pr_paragraph(self, session: dict[str, typing.Any]) -> str:
        """Every PR of a session as one card line; empty when it has none."""
        keys = [key for key in _list(session.get("prs")) if key]
        if not keys:
            return ""
        summaries = "; ".join(self.pr_summary(key) for key in keys)
        return f'<p class="meta">PRs: {summaries}</p>'


def _section(section_id: str, title: str, body: str, count: int | None = None) -> str:
    badge = f' <span class="section-count">{count}</span>' if count is not None else ""
    return (
        f'<section id="{section_id}" class="section">'
        f"<h2>{esc(title)}{badge}</h2>{body}</section>"
    )


def _header(ctx: _Context) -> str:
    sessions = ctx.sessions
    counts = {
        "Sessions": len(sessions),
        "Waiting on you": sum(
            1 for s in sessions if s.get("lifecycle") == "waiting_on_user"
        ),
        "Working": sum(1 for s in sessions if s.get("lifecycle") == "working"),
        "Parked": sum(1 for s in sessions if s.get("lifecycle") == "parked"),
        "Ready to close": sum(
            1 for s in sessions if s.get("lifecycle") == "ready_to_archive"
        ),
        "Unsorted": sum(
            1 for s in sessions if _dict(s.get("thread")).get("id") is None
        ),
    }
    stats = "".join(
        f'<div class="stat"><span class="stat-value">{value}</span>'
        f'<span class="stat-label">{esc(label)}</span></div>'
        for label, value in counts.items()
    )
    generator = _dict(ctx.snapshot.get("generator"))
    who = "the hand-run steward" if generator.get("kind") == "hand" else "lrh steward"
    generated_at = ctx.snapshot.get("generated_at")
    return (
        '<header class="page-header"><h1>Work Dashboard</h1>'
        f'<p class="snapshot-time">Snapshot {time_tag(generated_at)} by {esc(who)}'
        f'<span class="snapshot-age" data-generated="{esc(generated_at)}"></span>.'
        "</p>"
        f'<div class="stats">{stats}</div></header>'
    )


def _nav() -> str:
    links = (
        ("needs-you", "Needs you"),
        ("threads", "Threads"),
        ("parked", "Parked"),
        ("ready-to-close", "Ready to close"),
        ("unsorted", "Unsorted"),
        ("ready-to-start", "Ready to start"),
    )
    items = "".join(f'<a href="#{anchor}">{esc(label)}</a>' for anchor, label in links)
    return f'<nav class="toc" aria-label="Sections">{items}</nav>'


def _user_action_card(ctx: _Context, action: dict[str, typing.Any]) -> str:
    url = action.get("url")
    where = ""
    if isinstance(url, str) and url.startswith("https://"):
        where = f'<p class="where"><a href="{esc(url)}">{esc(url)}</a></p>'
    elif url:
        where = f'<p class="where">{esc(url)}</p>'
    unblocks = [
        ctx.sessions_by_id.get(
            session_id, {"title": session_id, "session_id": session_id}
        )
        for session_id in _list(action.get("unblocks"))
    ]
    unblocks_html = ""
    if unblocks:
        names = ", ".join(session_name(s, link=ctx.link_sessions) for s in unblocks)
        unblocks_html = f'<p class="meta">Unblocks: {names}</p>'
    verified = ""
    if action.get("verified_at"):
        age = describe_age(hours_before(action["verified_at"], ctx.generated))
        verified = (
            f'<p class="meta">Still needed as of {time_tag(action["verified_at"])} '
            f"({esc(age)}).</p>"
        )
    return (
        '<article class="card user-action"><p class="card-kicker">'
        f'{esc(action.get("id"))} · outside any session</p>'
        f'<p class="action-text">{linkify(action.get("text"))}</p>'
        f"{where}{unblocks_html}{verified}</article>"
    )


def _ask_card(ctx: _Context, session: dict[str, typing.Any], index: int) -> str:
    ask = _dict(session.get("ask"))
    reasons = staleness(session, ctx.prs, ctx.generated)
    stale = ""
    if reasons:
        items = "".join(f"<li>{esc(reason)}</li>" for reason in reasons)
        stale = (
            '<div class="stale" role="note"><strong>'
            '<span class="shape" aria-hidden="true">⚠</span> '
            "Check before sending</strong>"
            f"<ul>{items}</ul></div>"
        )
    thread_id = _dict(session.get("thread")).get("id")
    where = esc(ctx.thread_title(thread_id)) if thread_id else "Unsorted"
    kicker = f'{esc(ask.get("kind"))} · {esc(ask.get("gate"))} gate · {where}'
    reply = ""
    if isinstance(ask.get("ready_reply"), str) and ask["ready_reply"].strip():
        reply_id = f"reply-{index}"
        reply = (
            '<div class="reply"><div class="reply-head"><span>Ready reply</span>'
            f'<button type="button" class="copy" data-copy="{reply_id}">Copy</button>'
            f'</div><pre id="{reply_id}">\n{esc(ask["ready_reply"])}</pre></div>'
        )
    locks = _list(ask.get("locks"))
    locks_html = ""
    if locks:
        items = []
        for lock in locks:
            lock = _dict(lock)
            pr = _dict(ctx.prs.get(lock.get("pr")))
            items.append(
                f"<li>{pr_link(lock.get('pr'))} at "
                f"<code>{sha_text(lock.get('head_sha'))}</code>"
                f" (recorded head <code>{sha_text(pr.get('head_sha'))}</code>)</li>"
            )
        locks_html = (
            f'<div class="locks"><span>Pinned to</span><ul>{"".join(items)}</ul></div>'
        )
    prs_html = ctx.pr_paragraph(session)
    after = ""
    if ask.get("after_reply"):
        after = f'<p class="meta">After the reply: {linkify(ask["after_reply"])}</p>'
    flags = ""
    if session.get("task_done") is True:
        flags = '<p class="meta">The task itself is done.</p>'
    return (
        f'<article class="card ask{" is-stale" if reasons else ""}">'
        f'<p class="card-kicker">{kicker}</p>'
        f"<h3>{ctx.session_label(session)}</h3>"
        f'<blockquote class="question">{esc(ask.get("question"))}</blockquote>'
        f"<p>{ctx.evidence(session)}</p>{stale}{reply}{locks_html}{prs_html}{after}{flags}"
        "</article>"
    )


def session_signals(
    session: dict[str, typing.Any], generated: datetime.datetime | None
) -> list[tuple[str, str]]:
    """``(label, text)`` for each open question or offer the scan found.

    Empty for a session that waits on the maintainer, which already has its
    card, and for one whose ``verified`` judgment is at most 24 hours old. An
    older judgment may predate the question, and one dated after the snapshot
    cannot be placed against it, so neither hides anything.
    """
    if session.get("lifecycle") == "waiting_on_user":
        return []
    if session.get("triage") == "verified":
        age = hours_before(_dict(session.get("verified")).get("at"), generated)
        if age is not None and 0 <= age <= STALE_HOURS:
            return []
    signals = []
    for stop in _list(session.get("hard_stops")):
        code, _, detail = str(stop).partition(": ")
        if code in SIGNAL_LABELS:
            signals.append((SIGNAL_LABELS[code], detail))
    return signals


def _untriaged_signals(ctx: _Context) -> str:
    """Unverified hints, shown apart from the judged groups and not counted."""
    parts = []
    rows = []
    for session in ctx.sessions:
        signals = session_signals(session, ctx.generated)
        if signals:
            items = "".join(
                f"<li>{esc(label)}{': ' if text else ''}{linkify(text)}</li>"
                for label, text in signals
            )
            rows.append(f"<li>{ctx.session_label(session)}<ul>{items}</ul></li>")
    if rows:
        parts.append(
            '<details class="signals" open><summary>Sessions that ended on a question '
            f'or offer <span class="section-count">{len(rows)}</span></summary>'
            f'<ul class="plain">{"".join(rows)}</ul></details>'
        )
    items = []
    for item in _list(ctx.snapshot.get("inbox_items")):
        item = _dict(item)
        bits = [f"<code>{esc(item.get('id'))}</code>"]
        bits.extend(
            linkify(item[field])
            for field in ("text", "destination", "where")
            if item.get(field)
        )
        items.append(f"<li>{' · '.join(bits)}</li>")
    if items:
        parts.append(
            '<details class="signals"><summary>Open inbox rows with no listed session '
            f'<span class="section-count">{len(items)}</span></summary>'
            f'<ul class="plain">{"".join(items)}</ul></details>'
        )
    if not parts:
        return ""
    return (
        '<div class="group-block" id="untriaged-signals">'
        '<h3 class="group-title">Untriaged signals</h3>'
        '<p class="muted">Not verified and not counted above: found by the '
        "transcript scan and the inbox, and not yet judged by the steward.</p>"
        f'{"".join(parts)}</div>'
    )


def _needs_you(ctx: _Context) -> str:
    groups: dict[str, list[dict[str, typing.Any]]] = {
        key: [] for key, _, _ in NEEDS_GROUPS
    }
    for session in ctx.sessions:
        if session.get("lifecycle") == "waiting_on_user":
            groups[needs_group(session)].append(session)
    actions = [
        a for a in _list(ctx.snapshot.get("user_actions")) if isinstance(a, dict)
    ]
    total = len(actions) + sum(len(items) for items in groups.values())
    parts: list[str] = []
    card_index = 0
    for key, title, intro in NEEDS_GROUPS:
        cards: list[str] = []
        if key == "outside":
            cards.extend(_user_action_card(ctx, action) for action in actions)
        for session in groups[key]:
            card_index += 1
            cards.append(_ask_card(ctx, session, card_index))
        if cards:
            parts.append(
                f'<div class="group-block" id="needs-{key}"><h3 class="group-title">'
                f'{esc(title)} <span class="section-count">{len(cards)}</span></h3>'
                f'<p class="muted">{esc(intro)}</p>'
                f'<div class="cards">{"".join(cards)}</div></div>'
            )
    signals = _untriaged_signals(ctx)
    if not parts:
        empty = (
            "Nothing has been judged to need you yet."
            if signals
            else "Nothing needs you."
        )
        parts.append(f'<p class="muted">{empty}</p>')
    body = "".join(parts) + signals
    return _section("needs-you", "Needs you", body, total)


def _next_text(session: dict[str, typing.Any]) -> str:
    lifecycle = session.get("lifecycle")
    if lifecycle == "waiting_on_user":
        return esc(_dict(session.get("ask")).get("question"))
    if lifecycle == "parked":
        parked = _dict(session.get("parked"))
        return (
            f"Waits on {linkify(parked.get('waits_on'))} "
            f"until {linkify(parked.get('trigger'))}"
        )
    if lifecycle == "done":
        done = _dict(session.get("done"))
        return f"{esc(done.get('reason'))}: {linkify(done.get('evidence'))}"
    if lifecycle == "ready_to_archive":
        verdict = _dict(session.get("work_remains")).get("verdict")
        return linkify(verdict) if verdict else ""
    if lifecycle == "archived":
        return "Archived and logged."
    return linkify(session.get("next_step")) if session.get("next_step") else ""


def _session_table(ctx: _Context, sessions: list[dict[str, typing.Any]]) -> str:
    rows = []
    for session in sessions:
        verified = _dict(session.get("verified"))
        checked = (
            esc(describe_age(hours_before(verified.get("at"), ctx.generated)))
            if verified
            else "never"
        )
        rows.append(
            f"<tr><td>{ctx.session_label(session)}</td>"
            f"<td>{status_badge(session.get('lifecycle'))}</td>"
            f"<td>{_next_text(session)}</td><td>{ctx.pr_lines(session)}</td><td>{checked}</td></tr>"
        )
    return (
        '<table class="sessions"><thead><tr><th scope="col">Session</th>'
        '<th scope="col">Status</th><th scope="col">Next</th><th scope="col">PRs</th>'
        '<th scope="col">Checked</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _thread_head(ctx: _Context, thread_id: str, depth: int) -> str:
    """The opening of one thread node, up to its children."""
    thread = ctx.threads_by_id[thread_id]
    counts = subtree_counts(thread_id, ctx.children, ctx.sessions_by_thread)
    own = ctx.sessions_by_thread.get(thread_id, [])
    table = _session_table(ctx, own) if own else ""
    open_attr = " open" if depth == 0 and counts.get("waiting_on_user") else ""
    return (
        f'<details class="thread depth-{min(depth, 3)}" '
        f'id="thread-{esc(thread_id)}"{open_attr}>'
        f'<summary><span class="thread-title">{esc(thread.get("title"))}</span> '
        f"{_counts_html(counts)}</summary>"
        f'<div class="thread-body">{table}'
    )


def _thread_tree_html(ctx: _Context) -> str:
    """The nested thread tree, built without recursion.

    The validator only warns about deep nesting, so a chain of any length
    must render; an explicit stack avoids Python's recursion limit.
    """
    parts: list[str] = []
    stack: list[tuple[str, int, bool]] = [
        (root, 0, False) for root in reversed(ctx.roots)
    ]
    while stack:
        thread_id, depth, closing = stack.pop()
        if closing:
            parts.append("</div></details>")
            continue
        parts.append(_thread_head(ctx, thread_id, depth))
        stack.append((thread_id, depth, True))
        for child in reversed(ctx.children[thread_id]):
            stack.append((child, depth + 1, False))
    return "".join(parts)


def _threads(ctx: _Context) -> str:
    body = _thread_tree_html(ctx)
    return _section(
        "threads",
        "Threads",
        body or '<p class="muted">No threads declared.</p>',
        len(ctx.roots),
    )


def _parked(ctx: _Context) -> str:
    rows = []
    for session in ctx.sessions:
        if session.get("lifecycle") != "parked":
            continue
        parked = _dict(session.get("parked"))
        fired = parked.get("fired")
        fired_html = (
            '<span class="status status-fired"><span class="shape" aria-hidden="true">⚑'
            "</span> Fired: wake it</span>"
            if fired is True
            else "Not yet"
        )
        since = time_tag(parked["since"]) if parked.get("since") else ""
        rows.append(
            f"<tr><td>{ctx.session_label(session)}</td><td>{linkify(parked.get('waits_on'))}</td>"
            f"<td>{linkify(parked.get('trigger'))}</td><td>{linkify(parked.get('check'))}</td>"
            f"<td>{since}</td><td>{fired_html}</td>"
            f"<td>{ctx.pr_lines(session)}</td></tr>"
        )
    if not rows:
        return _section("parked", "Parked", '<p class="muted">Nothing parked.</p>', 0)
    table = (
        '<table class="sessions"><thead><tr><th scope="col">Session</th>'
        '<th scope="col">Waits on</th><th scope="col">Trigger</th>'
        '<th scope="col">Check</th>'
        '<th scope="col">Since</th><th scope="col">Fired</th>'
        '<th scope="col">PRs</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )
    return _section("parked", "Parked", table, len(rows))


def _ready_to_close(ctx: _Context) -> str:
    cards = []
    for session in ctx.sessions:
        if session.get("lifecycle") != "ready_to_archive":
            continue
        remains = _dict(session.get("work_remains"))
        verdict = ""
        if remains:
            text = remains.get("verdict") or "not recorded"
            checked = (
                f', checked {time_tag(remains["checked_at"])}'
                if remains.get("checked_at")
                else ""
            )
            verdict = f"<p>Work remains: {linkify(text)}{checked}.</p>"
        stops = _list(session.get("hard_stops"))
        stops_html = ""
        if stops:
            items = "".join(f"<li>{linkify(stop)}</li>" for stop in stops)
            stops_html = (
                '<div class="stale" role="note"><strong>'
                '<span class="shape" aria-hidden="true">'
                f"⛔</span> Do not archive yet</strong><ul>{items}</ul></div>"
            )
        flags = _list(session.get("review_flags"))
        flags_html = ""
        if flags:
            items = "".join(f"<li>{linkify(flag)}</li>" for flag in flags)
            flags_html = f'<div class="meta">Check when it wakes:<ul>{items}</ul></div>'
        cards.append(
            f'<article class="card"><h3>{ctx.session_label(session)}</h3>'
            f"<p>{ctx.evidence(session)}</p>{ctx.pr_paragraph(session)}"
            f"{verdict}{stops_html}{flags_html}</article>"
        )
    body = (
        f'<div class="cards">{"".join(cards)}</div>'
        if cards
        else ('<p class="muted">Nothing ready to close.</p>')
    )
    return _section("ready-to-close", "Ready to close", body, len(cards))


def _unsorted(ctx: _Context) -> str:
    rows = []
    for session in ctx.sessions:
        thread = _dict(session.get("thread"))
        if thread.get("id") is not None:
            continue
        candidates = ", ".join(
            esc(ctx.thread_title(candidate))
            for candidate in _list(thread.get("candidates"))
        )
        where = " · ".join(
            esc(session.get(field))
            for field in ("repo", "branch")
            if session.get(field)
        )
        rows.append(
            f"<tr><td>{ctx.session_label(session)}</td>"
            f"<td>{status_badge(session.get('lifecycle'))}</td>"
            f"<td>{candidates or 'none'}</td><td>{where}</td>"
            f"<td>{ctx.pr_lines(session)}</td></tr>"
        )
    if not rows:
        return _section(
            "unsorted",
            "Unsorted",
            '<p class="muted">Every session has a thread.</p>',
            0,
        )
    table = (
        '<p class="muted">Pin these in threads.yaml to place them.</p>'
        '<table class="sessions"><thead><tr><th scope="col">Session</th>'
        '<th scope="col">Status</th><th scope="col">Tied threads</th>'
        '<th scope="col">Repository</th>'
        '<th scope="col">PRs</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )
    return _section("unsorted", "Unsorted", table, len(rows))


def _ready_to_start(ctx: _Context) -> str:
    items = []
    for entry in _list(ctx.snapshot.get("ready_to_start")):
        entry = _dict(entry)
        bits = [f'<span class="task">{linkify(entry.get("task"))}</span>']
        if entry.get("pointer"):
            bits.append(f"<code>{esc(entry['pointer'])}</code>")
        if entry.get("why_ready"):
            bits.append(linkify(entry["why_ready"]))
        if entry.get("checked_at"):
            bits.append(f"checked {time_tag(entry['checked_at'])}")
        items.append(f"<li>{' · '.join(bits)}</li>")
    body = (
        f'<ul class="plain">{"".join(items)}</ul>'
        if items
        else ('<p class="muted">Nothing queued.</p>')
    )
    return _section("ready-to-start", "Ready to start", body, len(items))


def _footer(ctx: _Context) -> str:
    sources = "".join(
        f"<li>{esc(_dict(source).get('name'))}, "
        f"{time_tag(_dict(source).get('fetched_at'))}</li>"
        for source in _list(ctx.snapshot.get("sources"))
    )
    sources_html = f"<p>Read from:</p><ul>{sources}</ul>" if sources else ""
    return (
        '<footer class="page-footer">'
        "<p>Replies are copied, never sent: open the session in the app and paste. "
        "Check a reply's pinned SHA against the PR before sending.</p>"
        f"{sources_html}</footer>"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def snapshot_json(snapshot: dict[str, typing.Any]) -> str:
    """The snapshot as JSON that cannot close its ``<script>`` element."""
    encoded = json.dumps(snapshot, separators=(",", ":"), ensure_ascii=False)
    return (
        encoded.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


def render(snapshot: typing.Any, *, output_format: str = "artifact") -> str:
    """Render a snapshot to the dashboard page.

    The formats differ in two ways: ``standalone`` is a complete HTML document
    whose session titles are links, and ``artifact`` is the page body with a
    Copy session link button beside each title instead.

    Raises:
        RenderError: the format is unknown or the snapshot has validation
            errors (warnings are allowed).
    """
    if output_format not in FORMATS:
        raise RenderError(f"unknown format {output_format!r}")
    errors, _ = steward_snapshot.validate_snapshot(snapshot)
    if errors:
        raise RenderError(f"the snapshot has {len(errors)} validation error(s)")
    ctx = _Context(snapshot, link_sessions=output_format == "standalone")
    content = "".join(
        [
            _header(ctx),
            _nav(),
            _needs_you(ctx),
            _threads(ctx),
            _parked(ctx),
            _ready_to_close(ctx),
            _unsorted(ctx),
            _ready_to_start(ctx),
            _footer(ctx),
        ]
    )
    template = (
        resources.files("lrh.steward_dashboard")
        .joinpath("templates", "dashboard.html")
        .read_text(encoding="utf-8")
    )
    values = {
        "TITLE": "Work Dashboard",
        "CONTENT": content,
        "SNAPSHOT_JSON": snapshot_json(snapshot),
    }
    page = _PLACEHOLDER_RE.sub(lambda match: values[match.group(1)], template)
    if output_format == "standalone":
        page = (
            '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"</head><body>\n{page}\n</body></html>\n"
        )
    return page

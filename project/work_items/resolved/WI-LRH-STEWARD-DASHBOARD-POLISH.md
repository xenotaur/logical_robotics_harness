---
id: WI-LRH-STEWARD-DASHBOARD-POLISH
title: "Work dashboard polish: title case, session links, PRs from the scan, and untriaged signals in Needs you"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #976; session links are local only, and the artifact has a Copy session ID button.'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SESSION-STEWARD
related_design:
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
depends_on:
  - WI-LRH-STEWARD-SNAPSHOT-BUILD
  - WI-LRH-STEWARD-DASHBOARD-RENDER
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "read or write the live claude/triage store in tests (synthetic fixtures and temporary paths only)"
  - "infer a lifecycle, ask, parked or done judgment from evidence, scan or inbox (untriaged signals are shown apart and never counted as waiting on you)"
  - "link to any address taken from data other than https:// (a session link is built from a validated session id, never copied from data)"
  - "let ask.locks name a PR whose prs entry has no head_sha"
  - "implement the refresh button (WI-LRH-STEWARD-DASHBOARD-REFRESH)"
  - "add a runtime dependency"
acceptance:
  - "The page header and the document title read \"Work Dashboard\""
  - "Each session title links to claude://claude.ai/epitaxy/<session_id>, built by lrh.conversations.deeplink only when the id is local_<uuid> (amended in PR #976 review: the repository's shared, hand-verified route replaces claude://code/continue); amended 2026-12-19 by the maintainer after the manual check, in which the artifact viewer refused the link: the standalone page links titles, the artifact page shows them as plain text with a Copy session ID button, and the finding is recorded in the execution record"
  - "lrh steward snapshot build adds each scan prs_acted_on entry with a GitHub PR url and a known state to the session's prs and to the top-level prs as {state, head_sha: null, checked_at}; an entry whose state is null or NOT_FOUND is skipped with a scan_pr_no_state warning; an evidence PR for the same key wins (it has a head); schema v1 allows head_sha null, and lrh steward snapshot validate rejects an ask.locks entry whose PR has no head_sha (new error lock_pr_no_head)"
  - "Session tables in Threads, Parked, Ready to close and Unsorted all show a PRs column with a link and state for each PR"
  - "Needs you shows a separate Untriaged signals block, below the judged groups and not counted in Waiting on you: (a) sessions whose scan hard_stops carry an open_question or an open_offer, with the question or offer text and the session's name, linked or with a Copy session ID button as above; (b) open inbox rows that name no listed session, carried in a new optional top-level inbox_items list ({id, destination, text, where}) the build writes from the inbox"
  - "docs/reference/schemas/steward-snapshot.md documents head_sha null, lock_pr_no_head, inbox_items and the scan PR mapping; tests cover each change, including scan PRs whose state is null and NOT_FOUND; scripts/test passes; lrh validate reports 0 errors"
---

## Summary

Act on the maintainer's first review of the live work dashboard (2026-12-17):
title case in the header, clickable session names, PR links for every session
that acted on a PR, and a Needs you section that is not empty while steward
triage (workstream steps 5-7) is unbuilt.

## Problem / Context

The first live dashboard (private artifact, snapshot `20261217T190848Z`, 60
sessions) showed:

- **"Work dashboard"** in sentence case, hard-coded in
  `src/lrh/steward_dashboard/render.py`.
- **No session links.** `PROP-LRH-WORK-DASHBOARD` Decision 6 keeps clickable
  session links in the steward's chat digest because pages may link only to
  `https://` addresses found in data, and lists an allowed `claude://` session
  link as a vendor ask. The desktop app's URL handler already accepts
  `claude://code/continue?session=local_<id>` (it validates the id against
  `^local_…`). Built from a validated id rather than copied from data, this link
  fits the rule's purpose; whether it opens from inside an artifact page is
  untested.
  Amended in PR #976 review: the implementation uses the repository's shared
  route instead, `claude://claude.ai/epitaxy/local_<uuid>`.
- **PRs on 9 of 60 sessions.** D4 maps only the evidence `pr`, which is the PR
  for the branch currently checked out in the session's folder. Closeout
  detaches or switches branches, so most sessions' PRs are missed. The scan's
  `prs_acted_on` already records each PR's URL and state, but not its head
  commit, which schema v1 requires.
- **Empty Needs you.** By design (Decisions 3 and 5) Needs you lists only
  sessions a judgment marks `waiting_on_user` and the judgments'
  `user_actions`. No judgments exist until `/lrh-steward-triage` and
  `/lrh-steward-digest` land, so all 60 sessions read as Working. The build
  meanwhile holds signals it does not show: 44 sessions have scan hard stops,
  several of them an open closing question, and 48 open inbox rows were
  dropped with `inbox_unplaced` because they name sessions no longer listed.
- **`RV-&gt;LRH` titles.** The session-list dump carries the title with the
  entity already in it (`"RV-&gt;LRH Skill Sequencing Review"`); the page
  escapes correctly. Out of scope here; noted for the digest's dump step.

Prior art: duplication search found nothing beyond the D2 renderer and D4 build
this extends. Demand search: Decision 6's vendor ask for a `claude://` session
link; no work item or backlog entry covers the rest.

## Scope

Renderer, snapshot build, snapshot schema and validator, their docs and tests,
and amendments to `PROP-LRH-WORK-DASHBOARD` Decisions 4, 5 and 6 (filed with
this work item).

## Required Changes

1. `render.py` and the template: "Work Dashboard".
2. `session_label`: wrap the title in the link `lrh.conversations.deeplink`
   builds (`claude://claude.ai/epitaxy/<id>`) when the id is `local_<uuid>`.
   Check from the published private artifact that it opens the session. The
   check failed, so (amended 2026-12-19) only the `standalone` format links;
   the `artifact` format shows plain text plus a Copy session ID button.
3. `steward_build.py`: map scan `prs_acted_on` entries into `sessions[].prs`
   and top-level `prs` with `head_sha: null`; an evidence PR for the same key
   wins; differing scan states for one key stay a `pr_conflict`. Skip an entry
   whose state is null (lookup failed) or `NOT_FOUND`, with a
   `scan_pr_no_state` warning, since the validator requires a state.
4. Schema v1 and `steward_snapshot.py`: `head_sha` may be null;
   `lock_pr_no_head` error when `ask.locks` names such a PR.
5. Renderer: a PRs column in every session table; PR summaries without a head
   show the state only.
6. Build and schema: optional top-level `inbox_items` for open inbox rows that
   name no listed session.
7. Renderer: an Untriaged signals block at the end of Needs you, from
   `open_question` and `open_offer` hard stops and `inbox_items`, labelled as unverified and
   excluded from the Waiting on you count.
8. Docs and tests for each change.

## Non-Goals

- The refresh button (`WI-LRH-STEWARD-DASHBOARD-REFRESH`).
- Steward judgments, the digest, or any change to lifecycle values.
- Unescaping titles in the session-list dump.

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- scripts/test --log
- scripts/lint
- lrh validate
- lrh steward snapshot validate tests/fixtures/steward/snapshot_valid.json

## Risk Notes

- A `claude://` link may be blocked by the artifact sandbox; the fallback keeps
  the work item finishable either way.
- `head_sha: null` must never back a ready reply; the new validator error is
  the guard.

---
id: PROP-LRH-WORK-DASHBOARD
type: design_proposal
title: "LRH Work Dashboard — Workflows, Threads and Sessions from a Steward Snapshot"
status: proposed
created_on: 2026-12-11
updated_on: 2026-12-22
implementation_status: not_started
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "project/workstreams/proposed/WS-LRH-SESSION-STEWARD.md"
  - "project/design/proposals/proposed/activity-lanes-and-observational-dashboard.md"
  - "project/design/proposals/proposed/lrh-serve-operational-triage-mvp/00_proposal.md"
  - "project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md"
  - "src/lrh/skills/lrh-pr-explain/SKILL.md"
---

# LRH Work Dashboard

## Summary

This proposal adds a **work dashboard**: one private page that shows the
maintainer's workflows and nested threads, the Claude Code desktop sessions
working on each, and each session's lifecycle status and next step, with what
waits on the maintainer first and a ready reply to copy for each. The page is
rendered from a versioned **steward snapshot** (JSON) that the hand-run steward
writes today and `lrh steward` writes later, so the snapshot schema, not the
page, is the stable contract.

## Background / Motivation

The maintainer runs about 70 open sessions across LRH, LCATS, Taurworks,
Taurcode, Embodied AI, Replication Vector and Velumin, and thinks about them as
threads of work (the steward, the exporters, LCATS's Heinlein scores, an
outside contributor's PRs), not as a flat sidebar. The session steward
(`PROP-LRH-SESSION-STEWARD`) already triages sessions and writes needs-you
digests and ready-to-type replies, but its output is dated Markdown in a private
store (`~/.local/share/lrh/session-archive/claude/triage/`): an action batch
sorted into sections 0 and A–F, and ready-reply tables. That answers "what do I
type next" but not "where does each thread stand", and it drifts within hours.

Sidebar groups and folders are not enough to say which thread a session belongs
to. In the 2026-12-11 session list, the steward pilot itself runs in a
Taurworks worktree but works on an LRH PR; three LRH sessions live in a
Prosocial checkout; one sidebar group mixes LRH bugs with Replication Vector
work done in the LRH repo; and two groups (Taurcode, Velumin Renderer) have no
open sessions at all, though their threads are live. Embodied AI has no LRH
control plane.

The steward proposal already reserves `snapshots/` and `digests/` in its store
(`lrh-session-steward/00_proposal.md`, Decision 6) and splits work into a CLI that
emits JSON and skills that keep judgment (Decision 1). This proposal gives
`snapshots/` its format and a reader.

## Prior Art Check

### Duplication search
- In-repo: No existing implementation found. Related:
  `PROP-ACTIVITY-LANES-OBSERVATIONAL-DASHBOARD` (proposed, not started) projects
  declared per-repo lanes plus observations into derived snapshots, with one
  snapshot contract shared by the CLI and `lrh serve`
  (`activity-lanes-and-observational-dashboard.md:34,57,105,198`);
  `PROP-LRH-SERVE-OPERATIONAL-TRIAGE-MVP` defines project swimlanes for
  registered projects (`lrh-serve-operational-triage-mvp/00_proposal.md:195-221`);
  `PROP-LRH-CONSOLE-LOCAL-DOGFOOD` plans an L2 daily workspace console with a
  next action per project (`lrh-console-local-dogfood/00_proposal.md:308`).
  All three are project-centric and local; this one is session-centric, spans
  repositories (including ones without LRH), and keeps private state. The
  gather → judge → render → private-artifact pattern already exists in
  `/lrh-pr-explain` and `lrh pr-brief gather|render`
  (`src/lrh/skills/lrh-pr-explain/SKILL.md:24-28`;
  `src/lrh/skills/lrh-pr-explain/references/data-schema.md:1-3`).
- Sibling repos: None identified. Taurworks (a CLI task switcher) is one of the
  dashboard's threads, not an implementation of it.
- External libraries: None identified. The Claude artifact platform hosts the
  page; it does not supply the model.
- Recommendation: Proceed. Adopt the activity-lanes snapshot principles and
  reuse the pr-brief pattern.

### Demand search
- Work items: None found. Related: `WI-LRH-CONSOLE-WORK-ITEM-BROWSER`
  (its rule that status shows as text plus a shape, never colour alone, `:40`,
  is adopted here).
- Proposals: Found: `PROP-ACTIVITY-LANES-OBSERVATIONAL-DASHBOARD` (portfolio
  rollup) and `PROP-LRH-CONSOLE-LOCAL-DOGFOOD` L2 (daily console) ask for
  overlapping views (not satisfied).
- Backlog: No matching entries.
- Recommendation: Link both; close nothing.

## Design Decisions

### Decision 1: A declared, private thread map; workflows are root threads

Options: derive threads from sidebar groups; per-repo lane files
(`project/activity/ACT-*.md`, as activity lanes proposes); the LRH meta
workspace; a private map in the steward store.

**Chosen: `threads.yaml` in the steward store.** It is one tree: a workflow is a
thread with no `parent`; nesting is by explicit `parent`, recommended at most
three deep; ids are stable slugs. Each thread carries matching rules (`repos`,
`workstreams`, `work_items`, `pr_authors`, `sidebar_groups`) and the file
carries manual `pins` (session id → thread). Rationale: threads span
repositories and include repositories without a control plane, so they can't
live in any one repo; sidebar groups mix concerns and can't nest; the meta
workspace excludes agent orchestration today
(`project/design/meta_control_plane_mvp_spec.md:17-18`). Declared threads exist
with or without sessions. The maintainer curates the map; the steward edits it
only with the maintainer's yes.

### Decision 2: Session-to-thread assignment by precedence; ties go to "Unsorted"

Each session gets one primary thread from the first rule that yields a single
answer: (1) a pin; (2) its work item or workstream (from its PR or branch);
(3) PR author; (4) repository resolved from the worktree and branch, never the
`cwd` prefix, assigning only to that repository's root thread; (5) sidebar
group; (6) title keywords, as a suggestion only. A tie at the deciding level
assigns nothing: the session goes to an **Unsorted** list with its candidates,
for the maintainer to pin. Each assignment records `assigned_by`. Rationale:
deterministic and explainable (activity-lanes principle 4), and a wrong guess
into a child thread is worse than an honest "unsorted".

### Decision 3: Reuse the agreed lifecycle; add two side fields, not states

`lifecycle` takes exactly the steward pilot's agreed values (private
`controller.md`, "Session lifecycle", agreed 2026-12-04): `working`,
`waiting_on_user`, `parked`, `done` (with `reason`: completed, abandoned,
permanently_blocked or superseded, and evidence), `cleanup`,
`ready_to_archive`, `archived`. Beside it:

- `task_done` (bool): a session may wait on the maintainer with its task done
  (a moot question, a closeout gate). This keeps the rule that an open offer is
  unfinished work without losing that the task is done.
- `triage`: `untriaged`, `verified` or `stale` — data quality, not lifecycle.
  The app's own `state` (`needs_input`, `unread`, `idle`) is shown raw and never
  read as a lifecycle value.

A waiting session carries `ask: {kind, gate, question, ready_reply, locks,
after_reply}` with `kind` in `outside_step | simple_yes | choose |
real_decision | moot` and `gate` in `merge | closeout | plan_confirm |
review_response | chain | question | offer`. The pilot's action-batch sections
map as: 0 → a top-level `user_actions` entry listing the sessions it unblocks;
A → `moot`, `task_done`; B → `gate: closeout`, `task_done`; C → `simple_yes`,
`gate: merge`; D → `simple_yes` or `choose`; E → `real_decision`;
F → `parked`.

### Decision 4: The steward snapshot, schema version 1

A snapshot is a derived, recomputable file, never a source of truth
(activity lanes `:105`). Top level: `schema: "lrh.steward.snapshot"`,
`schema_version: 1`, `generated_at`, `generator: {kind: hand | lrh-steward,
tool_version, run_id, steward_session}`, `sources[]` (each with `fetched_at`),
`threads[]`, `user_actions[]`, `sessions[]`, `prs{}`, `ready_to_start[]`.

- **Provenance.** Each session has `verified: {at, by, method}`; each PR has
  `head_sha`, its CI result as observed (`ci: {passed, total}`), open review
  threads, mergeability and `checked_at`; `run_id` is `null` when no run
  wrote the snapshot, as for every survey and digest (steward Decision 5).
- **Identity.** PR keys are always `owner/repo#n`; session ids are copied from
  tool output, never typed.
- **Content limits.** `question` is a quote of at most 300 characters with no
  code or diffs; nothing else from transcripts is stored. Dashboard
  aggregates (status counts per thread, the number of sessions waiting on the
  maintainer) are not stored; readers derive them from `sessions`. Observed
  per-PR facts such as the CI result above are stored as reported.
- **Evolution.** Readers ignore unknown fields. Adding an optional field does
  not change the version. Adding a value to a fixed vocabulary (`lifecycle`,
  `triage`, `ask.kind`, `ask.gate`, `done.reason`, `generator.kind`,
  `assigned_by`), or renaming or removing a field, increments
  `schema_version`, so a validator for one version rejects the next instead
  of misreading it.
- **PRs seen only by the scan** (amended 2026-12-17,
  `WI-LRH-STEWARD-DASHBOARD-POLISH`). A PR a session acted on, known from the
  transcript scan but not from evidence, is stored with `head_sha: null`. One
  whose state the scan could not learn (null or `NOT_FOUND`) is left out. An
  `ask.locks` entry may never name such a PR: a ready reply is always pinned to
  a known head.
- **Open inbox rows with no listed session** go in an optional top-level
  `inbox_items` list (same amendment), so the page can show them.
- **Steward-raised issues** (amended 2026-12-19) go in an optional top-level
  `steward_issues` list: `{id, sessions, step, facts, evidence, raised_at,
  message_sent_at}`. `facts` is at most 300 characters of checked facts, with no
  transcript text; `evidence` names PRs, sessions or commits. An entry is
  dropped once the issue is settled. This is a separate list, not a new
  `ask.kind`, because the issue is the steward's and the session's own ask must
  be kept. Options: an optional field, or schema version 2 so that older readers
  fail. **Chosen: the optional field**, as for `inbox_items`. An older `lrh`
  leaves the issues out without saying so, which is acceptable for a private
  file that is rebuilt often.
- **Box or text** (amended 2026-12-19). An optional `ask.surface`, `card` or
  `text`, records whether the question is shown as a question box. The build
  takes it from the scan: `open_question` gives `card`; `open_offer` alone gives
  `text`; an uncertain finding gives neither. It is set only for an ask judged
  in this build: a carried ask (below) has none, because the scan may be showing
  a different question. `ask.surface` joins the fixed vocabularies above.
  (Amended 2026-12-22: it is also left out when the scan reports
  `user_interrupted`, because the scan still finds a question card the user
  dismissed.)
- **Hard stops from the judgment** (amended 2026-12-19). The build takes a
  session's `hard_stops` from the scan alone today, which loses
  `transcript_unidentified`, a stop only `/lrh-session-triage` can find. It
  keeps the judgment's own stops as well.
- **Missing folders and transcripts** (amended 2026-12-22,
  `WI-LRH-STEWARD-SNAPSHOT-REPORT`). Two optional session fields, `folder_status`
  and `scan_status`, copy the evidence `folder_status` and the scan `status` as
  reported. Without them the report cannot list a candidate that can't be woken
  (Decision 5), nor tell a session with no hard stops from one whose hard stops
  are unknown. Hard stops are known only when `scan_status` is `ok`, and unknown
  is never read as none. A folder is gone only when `folder_status` is
  `folder_missing`.
- **Carried judgments** (amended 2026-12-19). `lrh steward snapshot build
  --carry-from <snapshot>` keeps the earlier judgment of each session that was
  not judged again, so a survey of one thread doesn't erase the others. A
  `verified` judgment becomes `stale` when the session has been active since
  `verified.at`, or has no `verified`. A judgment that is no longer valid, such
  as one locked to a PR now missing from `prs`, is dropped with a warning and the
  session goes back to `untriaged`. A judgment for a session no longer in the
  list is dropped with a warning, and its id is removed from carried lists.
  `steward_issues`, `user_actions` and `ready_to_start` are carried too, and
  merged entry by entry: a new entry replaces the old one with the same `id`, and
  the new judgments can name entries to remove. (`ready_to_start` has no `id`
  today; D8 gives it a merge key.) The snapshot itself always covers the whole
  machine, because each build replaces `latest.json`.
- **Files.** `snapshots/<UTC-timestamp>.json` plus `snapshots/latest.json`.
- **Documentation.** `docs/reference/schemas/steward-snapshot.md`, with the
  `threads.yaml` format.

### Decision 5: A plain private artifact rendered from the snapshot

Options: a claude.ai "Data" dashboard artifact fed the snapshot as an uploaded
file; a plain artifact rendered from the snapshot; an `lrh serve` page.

**Chosen: a plain private artifact, rendered by `lrh steward snapshot render`
with the snapshot embedded as JSON, republished at the same URL on each
refresh** — the `lrh pr-brief` pattern. Rationale: the Data type cannot declare
the `desktop` capability, so the hypothesised Phase 3 would rebuild the page as
a new artifact at a new URL; the page is mostly text cards, which the Data
type's per-figure dataset marks don't fit; a plain page can still check GitHub
live through the `mcp` capability, per viewer. Lost: the Data type's built-in
sources and freshness panel, which this page draws from `verified` fields
instead. `lrh serve` stays a later consumer (Decision 9). The page orders
content as: a one-line count header with snapshot age; **Needs you** (outside
steps, merges, simple yes, choose, real decisions, moot close-outs); a
**Threads** tree with status counts at every node, drilling into a session
table; then **Parked**, **Ready to close** and **Unsorted**. Status is shown as
text plus a shape, never colour alone.

*Amended 2026-12-17 (`WI-LRH-STEWARD-DASHBOARD-POLISH`):* until steward
judgments exist, Needs you ends with an **Untriaged signals** block: open
closing questions and offers the scan found, and open inbox rows that name no listed
session. It is labelled unverified, kept apart from the judged groups, and not
counted as waiting on the maintainer. A session judged `verified` within 24
hours of the snapshot is left out: its signal has been triaged.

*Amended 2026-12-19 — a Markdown report beside the page.* `lrh steward snapshot
render --format markdown` writes the snapshot for chat, to stdout unless `--out`
is given. `--sections` picks any of:

- `table`: threads × lifecycle counts, nested as in the thread tree, plus
  Unsorted;
- `stand`: where things stand, in the order below, then Parked and Ready to
  start;
- `archive`: ready to archive, candidates not yet woken (`done`, no hard stop),
  `done` but blocked by a hard stop, and clean up first (`cleanup`, with the
  next step). A session whose only problem is a missing folder or transcript is
  listed as a candidate that can't be woken (`PROP-LRH-SESSION-STEWARD`
  Decision 11).

  *Amended 2026-12-22 (`WI-LRH-STEWARD-SNAPSHOT-REPORT`):* a `done` session whose
  hard stops are unknown (Decision 4) is listed as blocked. The one exception is
  `scan_status: transcript_missing` with no hard stop from the judgment: that is
  a candidate that can't be woken, because there is no transcript to scan. A
  `ready_to_archive` session with a hard stop, or with hard stops unknown, stays
  under ready to archive and says "Do not archive yet", in the report and in the
  page's Ready to close.

The default is all three. `--scope` filters the report by `session:<id>`,
`repository:<owner/repo>` or `thread:<id>` (with its descendants); the default
is `machine`. There is no `folder` scope, because the snapshot does not store
folders. Groups, counts, staleness and order are computed once, in code that
both renderers use, so the report and the page cannot disagree. Session titles
in the report are plain text with the session ID, until a link is shown to open
from chat.

**One order for both**, replacing the Needs you order above:

1. **Read first:** steward-raised issues, then outside steps.
2. **One click:** questions already shown as a box (`ask.surface: card`), by
   category: merges, close-outs (moot questions included), other replies. On the
   page this means opening the session and clicking its box.
3. **More involved:** typed replies in the same categories, then real decisions.

Untriaged signals stay last. A real decision is never listed as one click, even
when it is shown as a box. An ask with no `ask.surface` counts as typed. A
session named by a steward-raised issue is listed under that issue, with its own
ask and without an invitation to click, and still counts as waiting on the
maintainer. So no ask is lost, and the report never invites a click on a step
the steward has questioned.

### Decision 6: Replies are copied, never sent

The page has no path to a session: pages get no session tools, and the steward
never relays approvals (`lrh-session-steward/00_proposal.md`, Decision 4). Each
card shows the session's exact sidebar title and group, the question, its evidence
and age, and the ready reply with **Copy**; the maintainer opens the session and
pastes. Ready replies state the PR head SHA they lock, so a stale reply fails in
the session rather than acting on new code. Evidence older than 24 hours is
marked "check before sending"; once GitHub is connected, a live head check
marks a card stale. An optional "I sent it" tick is a hint for the steward to
re-read that session, never an approval. Pages may link only to `https://`
addresses found in data.

*Amended 2026-12-17 (`WI-LRH-STEWARD-DASHBOARD-POLISH`):* a session title may
link to `claude://claude.ai/epitaxy/<id>`, the route `lrh sessions deeplink`
and the LRH Console already share (`src/lrh/conversations/session_links.json`).
The link is built from a session id of the form `local_<uuid>`, never copied
from data, so the rule above still holds
for every address taken from data. Opening a session is not sending to it: the
reply is still copied and pasted.

*Amended 2026-12-19 (PR #976 link test):* the claude.ai artifact viewer refused
the link ("this link cannot be opened here"), in the desktop app and in Chrome.
So only the `standalone` page links session titles; the `artifact` page shows
them as plain text with a **Copy session ID** button. Opening sessions from an
installed dashboard is deferred to `project/design/backlog.md`.

*Amended 2026-12-20:* the button is now **Copy session link** and copies the
`claude://` address. The desktop app's search does not find a session by its
id, so a copied id could not be used directly.

### Decision 7: Refresh by phase; no timer

| Phase | Sessions and lifecycle | PRs and CI | How |
|---|---|---|---|
| 1 | Hand-run steward (session list, events) | From the snapshot; live head/CI check once GitHub is connected on claude.ai | Maintainer asks the steward; it writes a snapshot and republishes |
| 2 | `/lrh-steward-digest` dumps the session list; `lrh steward snapshot build` adds evidence, scan, inbox, parked and threads | `lrh steward evidence` | One skill run: build, validate, judge, render, publish behind a gate |
| 3 | Unchanged: only a steward session can read the session list | Refreshed from the page by a local tool | A page button refreshes evidence and parked triggers |

No scheduled refresh, matching the steward's v1 non-goal
(`lrh-session-steward/00_proposal.md`, Non-Goals); a read-only scheduled digest
stays the named later step.

### Decision 8: Phase 3 refreshes evidence only, through the narrowest local tool

Options: install the page as a desktop app with full access (it can run any
command); a small local MCP server the page reaches as `mcp host:<name>`,
exposing named read tools; no Phase 3. **Chosen: decide after a spike,
preferring the local MCP server** for least privilege. Neither option can
refresh the session list until the desktop app offers a supported read path;
reading the app's private session files is undocumented and stays out of the
dashboard.

### Decision 9: One snapshot contract, later consumers

The snapshot follows the activity-lanes principles (declared over observed,
freshness and provenance on every fact, deterministic projection). Record now
that LRH Console's L2 view and the activity-lanes rollup may read the same
contract later; neither is a phase of this proposal.

## Non-Goals

- Does not send messages, approvals or replies to sessions, or attest gates.
- Does not refresh on a schedule.
- Does not store transcript content beyond a short quoted question, and keeps
  the snapshot out of every repository.
- Does not share the artifact or publish it publicly; it starts and stays
  private unless the maintainer shares it.
- Does not change sidebar groups, pins or completion marks.
- Does not replace `PROP-ACTIVITY-LANES-OBSERVATIONAL-DASHBOARD`,
  `PROP-LRH-SERVE-OPERATIONAL-TRIAGE-MVP` or LRH Console, or create
  `project/activity/` lanes.
- Does not cover Codex or Antigravity sessions.

## Implementation Plan

Delivered inside `WS-LRH-SESSION-STEWARD` as a dashboard track (D1–D8), filed
one work item at a time:

1. **D1 `WI-LRH-STEWARD-SNAPSHOT-SCHEMA`:** schema v1 and `threads.yaml`
   reference, `lrh steward snapshot validate`, synthetic fixtures. Depends on
   `WI-LRH-STEWARD-STORE-AND-RUNS`.
2. **D2 `WI-LRH-STEWARD-DASHBOARD-RENDER`:** `lrh steward snapshot render
   [--check]` and the packaged page template. Depends on D1.
3. **D3 `WI-LRH-STEWARD-THREADS-RESOLVE`:** `lrh steward threads resolve`
   (Decision 2, JSON report of assignments and ties). Depends on D1.
4. **D4 `WI-LRH-STEWARD-SNAPSHOT-BUILD`:** `lrh steward snapshot build`.
   Depends on D1, D3 and the workstream's evidence and scan steps.
5. `/lrh-steward-digest` (workstream step 7) also writes the snapshot and,
   behind a gate, renders and publishes the dashboard. Depends on D2, D4, D7
   and D8.
6. **D5 `WI-LRH-STEWARD-DASHBOARD-POLISH`** (added 2026-12-17 after the first
   live dashboard): title case, session links, PRs from the scan, and the
   Untriaged signals block. Depends on D2 and D4.
7. **D6 `WI-LRH-STEWARD-DASHBOARD-REFRESH`** (added 2026-12-17): the Decision 8
   spike, brought into the workstream because the maintainer asked for a
   refresh button. Ends in a recommendation and a follow-up work item for the
   button. Depends on D2 and D4.
8. **D7 `WI-LRH-STEWARD-SNAPSHOT-REPORT`** (added 2026-12-19): the shared view
   code, the Markdown report with `--sections` and `--scope`, the new order on
   the page (Decision 5), and what they need in the snapshot (Decision 4):
   `steward_issues`, `ask.surface`, hard stops from the judgment, and
   `folder_status` and `scan_status`. Depends on D5.
9. **D8** (added 2026-12-19): `snapshot build --carry-from` (Decision 4).
   Depends on D7.

D8 has no work item yet.

Phase 1 runs before D2 lands: the hand-run steward writes snapshots to this
schema and publishes a prototype page that reads its embedded snapshot, which D2
turns into the template. The live-refresh spike (Decision 8) is now D6;
GitHub checks from the page stay later, outside the workstream's exit
criteria.

## Open Questions

- Is a private claude.ai artifact an acceptable home for quoted questions (at
  most 300 characters) and ready replies? (Default: yes, private, never shared.)
- The initial thread map and pins, starting from the maintainer's list: LRH
  (steward, exporters, meta dashboard, agentic improvements, skills, bug
  triage); LCATS (Heinlein scores, visualization, event monitoring, an outside
  contributor's PRs); Embodied AI; Taurcode (AI prompts); Taurworks (CLI task
  switcher); Replication Vector / Velumin (game, backing library).
- Whether to connect GitHub on claude.ai for live PR checks.
- Phase 3 trust level (Decision 8); D6 recommends one.
- Vendor asks, beside the steward's attested-approvals ask: a read-only session
  API, and an allowed `claude://` session link from pages.

## Cross-References

- Governing steward design: `project/design/proposals/proposed/lrh-session-steward/00_proposal.md`
- Delivery: `project/workstreams/proposed/WS-LRH-SESSION-STEWARD.md`
- Store and runs: `project/work_items/resolved/WI-LRH-STEWARD-STORE-AND-RUNS.md`
- Snapshot principles: `project/design/proposals/proposed/activity-lanes-and-observational-dashboard.md`
- Later consumers: `project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md`, `project/design/proposals/proposed/lrh-serve-operational-triage-mvp/00_proposal.md`
- Render-and-publish precedent: `src/lrh/skills/lrh-pr-explain/SKILL.md`
- Pilot evidence (private, outside the repository): `~/.local/share/lrh/session-archive/claude/triage/` (`controller.md`, `2026/12/2026-12-04-action-batch.md`, `2026/12/2026-12-10-ready-replies.md`)

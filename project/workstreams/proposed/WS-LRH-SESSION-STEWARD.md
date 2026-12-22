---
id: WS-LRH-SESSION-STEWARD
kind: planning_node
title: "LRH Session Steward"
status: proposed
stage: designed
origin: design_review
owner: anthony
contributors:
  - anthony
summary: "Build the session steward: /lrh-steward-* skills over a thin lrh steward CLI, plus a reusable /lrh-session-triage, so one Claude Code desktop session can triage, close and digest the maintainer's other sessions."
rationale: "A day of hand-piloting the role (2026-12-03, 17 sessions closed out of about 98 open) showed the procedure works but is laborious and error-prone by hand; PROP-LRH-SESSION-STEWARD records the resulting design."
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_design:
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "project/design/proposals/proposed/invocation-and-gate-reset/00_proposal.md"
  - "project/design/proposals/adopted/lrh-assistants/00_proposal.md"
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
work_items:
  - WI-LRH-STEWARD-STORE-AND-RUNS
  - WI-LRH-STEWARD-SNAPSHOT-SCHEMA
  - WI-LRH-STEWARD-EVIDENCE
  - WI-LRH-STEWARD-SCAN
  - WI-LRH-STEWARD-DASHBOARD-RENDER
  - WI-LRH-STEWARD-THREADS-RESOLVE
  - WI-LRH-SESSION-TRIAGE
  - WI-LRH-STEWARD-SCAN-GAPS
  - WI-LRH-STEWARD-SNAPSHOT-BUILD
  - WI-LRH-STEWARD-DASHBOARD-POLISH
  - WI-LRH-STEWARD-DASHBOARD-REFRESH
  - WI-LRH-STEWARD-START-RESUME
  - WI-LRH-STEWARD-SNAPSHOT-REPORT
exit_criteria:
  - "lrh steward init, start, status, handover, inbox add, log append, evidence and scan exist, with tests, and init is idempotent against the existing claude/triage store"
  - "lrh steward scan has been validated privately against the nine known cases in PROP-LRH-SESSION-STEWARD Decision 7 (three unapproved actions, three misjudged live sessions, three missed question phrasings) before any skill relies on it for triage"
  - "/lrh-session-triage, /lrh-steward-start, /lrh-steward-resume, /lrh-steward-triage, /lrh-steward-archive and /lrh-steward-digest are installed at user scope, each checks that a current lrh steward is available before acting, and all are listed in the CLAUDE.md skills index"
  - "At least one real batch close and one real handover between steward sessions have been run with the skills; every archived session was woken and its /lrh-work-remains report verified first (or the fallback noted in the close log), its scratchpad deliverables were rescued before the close, and no archive, gate reply or filing was made without the maintainer's yes"
  - "Documentation describes how to start, resume and run a steward, and every work item in this workstream is resolved"
---

# LRH Session Steward

## Purpose

This workstream delivers the session steward designed in
`PROP-LRH-SESSION-STEWARD`: a Claude Code desktop session that triages the
maintainer's other Claude Code sessions, gathers the ones waiting on the
maintainer into a digest of ready-to-type replies, closes finished ones with the
maintainer's approval within a scoped run, and starts sessions for queued tasks.
It groups the CLI and skill work into small steps that are each useful on their
own, so the hand-run pilot procedure can be replaced piece by piece.

## Scope

- Build the `lrh steward` CLI: store and run records, leases, scope
  resolution, inbox and close-log helpers, evidence gathering and the
  transcript scan (hard stops and review flags).
- Build the `/lrh-steward-start`, `/lrh-steward-resume`, `/lrh-steward-triage`,
  `/lrh-steward-archive` and `/lrh-steward-digest` skills and the reusable
  `/lrh-session-triage`.
- Build the work dashboard track from `PROP-LRH-WORK-DASHBOARD`: the steward
  snapshot schema, the thread map and its resolution, and the snapshot build
  and render commands.
- Validate the design in real use: a batch close and a handover between
  steward sessions.
- Document how to run a steward.

## Prior Art Check

### Duplication search
- In-repo: No existing implementation found. Related: `/lrh-closeout` resolves
  sessions through the desktop app's session tools
  (`src/lrh/skills/lrh-closeout/SKILL.md:335-342`); `/lrh-pr-triage` is the
  single-PR report-only analogue; `lrh sessions` reconciles the session archive
  but does not triage.
- Sibling repos: None identified (maintainer confirmed no session tooling exists).
- External libraries: None identified; the Claude desktop app supplies the
  session primitives.
- Recommendation: Proceed.

### Demand search
- Work items: Found: `WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME` — its acceptance
  includes triaging live sessions (this workstream supplies a tool for that;
  it does not satisfy the item).
- Proposals: Found: `PROP-INVOCATION-AND-GATE-RESET` Stage 5b, "Session and PR
  triage" (sibling, not satisfied); `PROP-LRH-SESSION-STEWARD` (governing
  design, PR #885).
- Backlog: No matching entries.
- Recommendation: Link only; close nothing.

## Work Items

Work items are filed one at a time as each becomes ready, in this order. Since
the 2026-12-19 amendment, steps 6 and 7 do not wait for step 5: surveys and
reports need no run, and an archive batch can open its own.

1. **Store and run commands:** `lrh steward init` (idempotent; adopts the
   existing `claude/triage/` store), `start`, `status`, `handover`,
   `inbox add`, `log append`; run leases and the specificity rule for
   overlapping runs.
2. **Evidence:** `lrh steward evidence`, which resolves a session's repository
   from its folder and branch, matches the PR to its head branch, and checks
   merge state, execution records, worktree dirt and branch content on main.
3. **Scan:** `lrh steward scan`, which reports hard stops (an open question
   or offer in the last turn, an open PR the session acted on, recent
   activity) and review flags (multi-day prompting, memory writes,
   self-initiated risky actions) from a transcript, with synthetic-fixture
   tests and a private validation against the nine known cases in the
   proposal's Decision 7. It supports triage; it does not replace waking a
   session before an archive proposal.
4. **`/lrh-session-triage`:** report-only judgment of one session; includes
   checking whether subagents can use the app's session tools.
5. **`/lrh-steward-start` and `/lrh-steward-resume`:** open and take over runs;
   the first real handover is their pilot.
6. **`/lrh-steward-triage`:** the read-only survey, without waking: a threads ×
   lifecycle table and the archive candidates. After D7 and D8. Two more steps
   complete closing (proposal Decision 11):
   - **6a. Archive plan check:** `lrh steward archive-plan validate`, the plan
     format, and `plans/` in the store that `lrh steward init` creates. Also
     extends `lrh steward evidence` to list the files Git ignores in a worktree.
     After steps 1 (run ownership and leases), 2 and 3.
   - **6b. `/lrh-steward-archive`:** wakes each candidate for a verified
     `/lrh-work-remains` report, writes and validates the plan, shows a batch
     table quoting each session's last lines, and archives approved rows after
     rescuing their scratchpad deliverables. Side sessions that archiving would
     take along get their own rows. Started only by the maintainer.
     Also changes `/lrh-session-triage`: it accepts hard stops the maintainer
     has lifted, lets a session whose only problem is a missing folder or
     transcript reach the "not woken" fallback, and names this skill, not
     `/lrh-steward-triage`, for archiving.
     After 6 and 6a.
7. **`/lrh-steward-digest`:** the full report: the survey table, where things
   stand with ready-to-type replies, and the archive candidates. With a typed
   `--ask` it sends the re-ask and re-offer messages (proposal Decision 4), so
   this step also extends `lrh steward scan` to recognise sessions already
   asked. It also writes the steward snapshot and, behind a gate, renders and
   publishes the work dashboard (`PROP-LRH-WORK-DASHBOARD`). After step 6.
8. **Documentation:** how-to and reference for the steward skills and CLI.

Each steward skill checks that a current `lrh steward` is available before
acting, as the proposal's implementation plan requires.

### Dashboard track (`PROP-LRH-WORK-DASHBOARD`)

Filed one at a time like the steps above. These are lettered separately so the
step numbers that other work items cite stay stable.

- **D1 Snapshot schema:** the steward snapshot (schema version 1) and the
  `threads.yaml` reference, `lrh steward snapshot validate` and
  `lrh steward threads validate`, and synthetic fixtures. After step 1.
- **D2 Render:** `lrh steward snapshot render [--check]` and the packaged
  dashboard page. After D1.
- **D3 Thread resolution:** `lrh steward threads resolve`, which assigns
  sessions to threads by precedence and reports ties. After D1.
- **D4 Snapshot build:** `lrh steward snapshot build`, from a session-list
  dump plus evidence, scan, inbox, the Parked list and threads. After D1, D3
  and steps 2-3.
- **D5 Dashboard polish** (`WI-LRH-STEWARD-DASHBOARD-POLISH`): title case,
  session links, PRs from the scan, and an Untriaged signals block in Needs
  you. After D2 and D4.
- **D6 Dashboard refresh spike** (`WI-LRH-STEWARD-DASHBOARD-REFRESH`): the
  `PROP-LRH-WORK-DASHBOARD` Decision 8 spike for a refresh button. After D2
  and D4.
- **D7 Markdown report** (`WI-LRH-STEWARD-SNAPSHOT-REPORT`): view code shared by
  the report and the page, `lrh steward snapshot render --format markdown` with
  `--sections` and `--scope`, one order for both, the snapshot fields it needs
  (`steward_issues`, `ask.surface`, `folder_status` and `scan_status`), and hard
  stops taken from the judgment as well as the scan. After D5.
- **D8 Carried judgments:** `snapshot build --carry-from`. After D7.

D2, D4, D7 and D8 land before steps 6 and 7, whose skills write the snapshot and
render the report.

Later, outside this workstream's exit criteria: a `/lrh-steward` dispatcher,
`/lrh-steward-queue`, a scheduled read-only digest, moving the store to the
LRH meta workspace. (The live-refresh spike moved into the track as D6.)

## Exit Criteria

- `lrh steward init`, `start`, `status`, `handover`, `inbox add`,
  `log append`, `evidence` and `scan` exist, with tests, and `init` is
  idempotent against the existing `claude/triage/` store.
- `lrh steward scan` has been validated privately against the nine known
  cases in the proposal's Decision 7 before any skill relies on it for triage.
- The six version-1 skills are installed at user scope, each checks that a
  current `lrh steward` is available before acting, and all are listed in the
  `CLAUDE.md` skills index.
- At least one real batch close and one real handover between steward sessions
  have run with the skills. Every archived session was woken and its
  `/lrh-work-remains` report verified first (or the fallback was noted in the
  close log), its scratchpad deliverables were rescued before the close, and
  no archive, gate reply or filing was made without the
  maintainer's yes.
- Documentation describes how to start, resume and run a steward, and every
  work item in this workstream is resolved.

## Non-Goals

- Does not cover Codex or Antigravity sessions.
- Does not relay or attest gate approvals.
- Does not move steward state into a repository or the LRH meta workspace.
- Does not carry out Stage 5b of `PROP-INVOCATION-AND-GATE-RESET`; that stage
  may use the steward but stays in its own workstream.
- Does not store transcript content in any repository.

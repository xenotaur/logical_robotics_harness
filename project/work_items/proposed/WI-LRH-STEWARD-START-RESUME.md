---
id: WI-LRH-STEWARD-START-RESUME
title: "/lrh-steward-start and /lrh-steward-resume: open a steward run and hand it over"
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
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
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "docs/reference/cli/steward.md"
depends_on:
  - WI-LRH-STEWARD-STORE-AND-RUNS
  - WI-LRH-SESSION-TRIAGE
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - write_docs
forbidden_actions:
  - force_push
  - merge_pr
  - "run lrh steward init, start, renew or handover against the live store without the maintainer's yes in that session"
  - "archive, stop, rename or delete any session, or answer a gate or question in another session"
  - "send another session anything but a read-only request"
  - "export a transcript without the maintainer's yes"
  - "commit real transcript content, real session ids, run ids or excerpts from real sessions to the repository"
  - "install the skills at user scope without the maintainer's yes"
  - "implement /lrh-steward-triage, /lrh-steward-archive or /lrh-steward-digest"
acceptance:
  - "src/lrh/skills/lrh-steward-start/SKILL.md and src/lrh/skills/lrh-steward-resume/SKILL.md (and any references/) follow the LRH skill pattern, their rendered copies are regenerated, `lrh skills check` reports no drift for them, and CLAUDE.md's skills index lists both"
  - "Each skill stops before acting when a current lrh steward (with start, status, renew and handover) is not available, and says what to install"
  - "/lrh-steward-start shows the planned scope and lrh steward status for it before one confirm gate, creates the store with init only when it is missing, and on an overlap refusal shows the conflicting run and asks before any --allow-overlap"
  - "/lrh-steward-resume --hand-over RUN_ID, run in the outgoing steward, drafts the handoff (in flight, linked sessions, last questions asked), shows it, and only after the maintainer's yes closes the run with lrh steward handover and offers, as a separate yes, to export its own transcript"
  - "/lrh-steward-resume RUN_ID, run in the new steward, reads the run and its handoff, opens a successor run with --predecessor and the same scope after one confirm, reads each linked session with list_events only, and reports what is in flight and which questions are still open; it does not take over a run that is still open unless the maintainer says to continue"
  - "One real handover between steward sessions has run with the skills, with the maintainer's yes at each gate; the execution record reports only the outcome"
  - "`lrh validate` reports 0 errors and `scripts/test` passes"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-steward-start/SKILL.md
  - src/lrh/skills/lrh-steward-resume/SKILL.md
  - src/lrh/skills/lrh-steward-resume/references/
  - .claude/skills/lrh-steward-start/
  - .claude/skills/lrh-steward-resume/
  - .agents/skills/lrh-steward-start/
  - .agents/skills/lrh-steward-resume/
  - .gemini/plugins/lrh/skills/lrh-steward-start/
  - .gemini/plugins/lrh/skills/lrh-steward-resume/
  - plugins/lrh/skills/lrh-steward-start/
  - plugins/lrh/skills/lrh-steward-resume/
  - CLAUDE.md
---

## Summary

Build `/lrh-steward-start` and `/lrh-steward-resume`, step 5 of
`WS-LRH-SESSION-STEWARD`. `/lrh-steward-start` opens a long-lived steward run
over a scope. `/lrh-steward-resume` owns both halves of a handover: in the
outgoing steward, `--hand-over RUN_ID` writes the handoff and closes the run; in
the new steward, `RUN_ID` takes the run over as its successor. The first real
handover between steward sessions is the pilot (`PROP-LRH-SESSION-STEWARD`
Decisions 3, 5 and 8).

## Problem / Context

`lrh steward start`, `status`, `renew` and `handover` exist (resolved
`WI-LRH-STEWARD-STORE-AND-RUNS`), but a steward session still runs them by
hand: it works out its own session id, picks scope strings, checks overlaps and
writes the handoff file, and the next steward has to find and read it. Decision
8 makes the handover a written record and one command for the maintainer to
type, and Decision 10 asks that a fresh steward can take over from the files
alone.

Since the 2026-12-19 amendment, runs are for acting, not for looking (Decision
5). Surveys and digests need no run, and an archive batch can open its own
short-lived one. These two skills therefore serve long-lived stewardship and
handover, and no other steward skill waits for them.

Decision 3 lists no separate handover skill, and fewer skills mean fewer
near-duplicate descriptions. So the outgoing half lives in
`/lrh-steward-resume` as a `--hand-over` mode: both halves of one handover sit
in one skill and share one reference for the handoff format.

**Prior art: duplication search.** No skill opens or hands over a steward run.
`lrh steward` supplies the mechanical commands; `/lrh-session-id-claude`
resolves the steward's own session id; `/lrh-export-claude` exports a
transcript; `/lrh-session-triage` judges one session. Verdict: not a duplicate;
reuse them.

**Prior art: demand search.** Demanded by `PROP-LRH-SESSION-STEWARD`
Decision 3 and Implementation Plan item 5, and by the workstream's third and
fourth exit criteria (skills installed; one real handover). No other work item
or backlog entry covers it.

## Scope

- Two new skills with their references and rendered copies.
- The CLAUDE.md index entries.
- One real handover as the pilot.

## Required Changes

1. **Availability check (both skills).** Before acting, check that
   `lrh steward start`, `status`, `renew` and `handover` exist (for example,
   `lrh steward renew --help`); stop and say what to install if not.
2. **`/lrh-steward-start [scope ...]`.**
   - Resolve this session's id with `/lrh-session-id-claude`.
   - Turn the maintainer's words into `--scope KIND:VALUE` entries (session,
     folder, repository, machine), asking when a scope is ambiguous.
   - Show the planned scope and `lrh steward status` for it (active runs,
     owners, delegations) before one confirm gate.
   - On yes: run `lrh steward init` only when the store is missing, showing its
     result, then `lrh steward start`. On an overlap refusal (exit `1`), show
     the conflicting run and ask before retrying with `--allow-overlap`.
   - Report the run id, scope and lease, and say that the steward renews its
     lease with `lrh steward renew` while it works. The yes to open a run
     covers renewing that run's own lease.
3. **`/lrh-steward-resume --hand-over RUN_ID` (outgoing steward).**
   - Draft the handoff in the format in `references/handoff.md`: what is in
     flight, linked sessions (from the app's linked-session list), last
     questions asked and whether they were answered, and store files touched.
   - Show the draft. On the maintainer's yes, write it to the scratchpad and
     run `lrh steward handover RUN_ID --handoff-file <file>`.
   - Offer, as a separate yes, to export this session's transcript with
     `/lrh-export-claude`.
   - End with the exact command for the new session:
     `/lrh-steward-resume RUN_ID`. Archiving the old steward session is left to
     the normal close flow.
4. **`/lrh-steward-resume RUN_ID` (new steward).**
   - Find the run with `lrh steward status` and read its record. If it is still
     open, stop and point to `--hand-over` in the outgoing session. Continue
     only if the maintainer says to, for example because that session is gone;
     then close the run first with `lrh steward handover`, using a handoff that
     says the outgoing steward left none.
   - Show the handoff. After one confirm, run `lrh steward start` with the same
     scope, `--steward-session <this session>` and `--predecessor RUN_ID`.
   - Read each linked session with `list_events` only, and report what is in
     flight, which questions are still open, and what changed since the
     handoff.
5. **Rendering and index.** Regenerate the `.claude/`, `.agents/`,
   `.gemini/` and `plugins/lrh/` copies with the repo's export tooling, and
   add both skills to CLAUDE.md's skills index.
6. **Install.** Install at user scope only after the maintainer's yes.
7. **Pilot.** Run one real handover: start a run, hand it over, and resume it in
   a new session. The execution record reports only the outcome, never run
   ids, session ids or session content.

## Non-Goals

- Surveying sessions (`/lrh-steward-triage`, step 6), archiving them
  (`/lrh-steward-archive`, step 6b), or the digest and dashboard
  (`/lrh-steward-digest`, step 7).
- Changing `lrh steward` commands. Gaps found are listed as proposed
  follow-ups.
- A `/lrh-steward` dispatcher or a scheduled steward.

## Acceptance Criteria

- Both skills follow the LRH skill pattern; rendered copies are in sync
  (`lrh skills check`); CLAUDE.md lists both.
- Each stops when a current `lrh steward` is not available.
- `/lrh-steward-start` shows scope and status before one gate, runs `init`
  only for a missing store, and asks before any `--allow-overlap`.
- `--hand-over` shows the handoff before closing the run, and asks separately
  before exporting the transcript.
- `/lrh-steward-resume RUN_ID` opens the successor run after one confirm, reads
  linked sessions with `list_events` only, and reports open questions. It does
  not take over a run that is still open unless the maintainer says to.
- One real handover has run with the skills, with the maintainer's yes at each
  gate.
- `lrh validate` reports 0 errors; `scripts/test` passes.

## Validation

- `lrh validate`
- `scripts/test --log`
- `lrh skills check --local --target claude --source current-repo`
- `lrh steward status --archive-root <temporary directory>` after a dry run of both skills against a temporary store

## Risk Notes

- **Live store writes.** `start` and `handover` write to the real store. The
  skills gate them, and dry runs use `--archive-root` with a temporary
  directory.
- **Two stewards at once.** Taking over a run whose steward is still working
  would leave two sessions acting on one scope, so an open run needs the
  maintainer's explicit yes and is closed before its successor starts.
- **Handoff leaks.** The handoff lives in the private store, never in the
  repository. The skill writes it to the scratchpad only on its way into
  `lrh steward handover`.

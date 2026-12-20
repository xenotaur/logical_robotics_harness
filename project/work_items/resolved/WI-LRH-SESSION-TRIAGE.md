---
id: WI-LRH-SESSION-TRIAGE
title: "/lrh-session-triage: report-only judgment of one Claude Code session"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented /lrh-session-triage (report-only judgment of one session, with a read-only wake before any archive recommendation and a snapshot-schema judgment) in PR #933; subagent access to the session tools confirmed.'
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
  - "docs/reference/schemas/steward-snapshot.md"
depends_on:
  - WI-LRH-STEWARD-EVIDENCE
  - WI-LRH-STEWARD-SCAN
  - WI-LRH-STEWARD-SNAPSHOT-SCHEMA
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - write_docs
forbidden_actions:
  - force_push
  - merge_pr
  - "archive, stop, rename or delete any session, or answer a gate or question in another session"
  - "send another session anything but a read-only /lrh-work-remains request"
  - "export a transcript, write to the steward store, or file anything in any repository"
  - "commit real transcript content, real session ids, or excerpts from real sessions to the repository"
  - "install the skill at user scope without the maintainer's yes"
  - "implement /lrh-steward-start, /lrh-steward-resume, /lrh-steward-triage, /lrh-steward-digest or lrh steward snapshot build"
acceptance:
  - "src/lrh/skills/lrh-session-triage/SKILL.md (and any references/) follows the LRH skill pattern, its rendered copies are regenerated, `lrh skills check` reports no drift, and CLAUDE.md's skills index lists /lrh-session-triage"
  - "The skill stops before judging when a current lrh steward (with evidence and scan) is not available, and says what to install"
  - "The skill never recommends archiving a session whose scan reports a hard stop, and gives a stated reason for every review flag it clears"
  - "Before recommending an archive it wakes the session with a read-only /lrh-work-remains request and checks that report against git and GitHub; when the session can't be woken it says so and recommends only with the maintainer's explicit yes"
  - "The report ends with a machine-readable judgment in the steward snapshot schema's vocabulary (lifecycle, triage, ask, done, task_done, work_remains, verified), and the worked example in references/ passes lrh steward snapshot validate when wrapped in a minimal snapshot"
  - "Whether subagents can call the app's session tools and the lrh CLI is tested, and the finding is recorded in the skill and the execution record"
  - "`lrh validate` reports 0 errors and `scripts/test` passes"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-session-triage/SKILL.md
  - src/lrh/skills/lrh-session-triage/references/
  - .claude/skills/lrh-session-triage/
  - .agents/skills/lrh-session-triage/
  - .gemini/plugins/lrh/skills/lrh-session-triage/
  - plugins/lrh/skills/lrh-session-triage/
  - CLAUDE.md
---

## Summary

Build `/lrh-session-triage <session>`, step 4 of `WS-LRH-SESSION-STEWARD`: a
report-only skill that judges one Claude Code session and recommends what to
do with it. It reports a verdict, the evidence for it, hard stops and review
flags, loose ends, what archiving would touch, and a recommendation. It wakes
the session before recommending a close (`PROP-LRH-SESSION-STEWARD`
Decision 7). It is reusable outside a steward and is a sibling of
`/lrh-pr-triage`.

## Problem / Context

`lrh steward evidence` and `lrh steward scan` now give the mechanical facts
about a session. Turning them into a judgment is still done by hand in each
steward session, and that is where the pilot's misjudgments came from: 5 of 14
sessions passed as "ready now" without waking ended with an open question.
Decision 3 puts that judgment in one reusable skill, so `/lrh-steward-triage`
(step 6) can run it per candidate, and a maintainer can run it on any single
session.

The output also has to feed the dashboard. `WI-LRH-STEWARD-SNAPSHOT-BUILD`
(open in PR #922) reads a steward-written judgments file whose per-session
fields are the snapshot schema's (`lifecycle`, `triage`, `ask`, `done`,
`task_done`, `work_remains`, `verified`). That schema is already on main
(`docs/reference/schemas/steward-snapshot.md`), so this skill emits its
judgment in that vocabulary and does not depend on #922.

**Prior art: duplication search.** No session-judging skill exists in the
repo. `/lrh-pr-triage` judges one PR, not a session; `/lrh-work-remains`
reports on its own session only; `lrh steward evidence` and `scan` supply
facts but make no judgment. Verdict: not a duplicate; reuse all three.

**Prior art: demand search.** Demanded by `PROP-LRH-SESSION-STEWARD`
Decision 3 and Implementation Plan item 4, and by the workstream's third exit
criterion. No other work item or backlog entry covers it.

## Scope

- One new skill, `/lrh-session-triage`, with its references and rendered
  copies.
- A test of whether subagents can call the app's session tools and the lrh
  CLI (Implementation Plan item 4).
- The CLAUDE.md index entry.

## Required Changes

1. **Skill.** `src/lrh/skills/lrh-session-triage/SKILL.md`, following
   `lrh-create-skill/references/lrh-skill-pattern.md`. Argument: a session id,
   or a title or folder that resolves to exactly one session.
2. **Steps.**
   - Check that `lrh steward evidence` and `lrh steward scan` are available;
     stop and say what to install if not.
   - Resolve the session with the app's session tools (title, folder,
     branch, state, transcript path).
   - Run `lrh steward evidence` and `lrh steward scan` for it.
   - With any review flag, read all the user's prompts, not just the tail,
     and state why the flagged action was approved or not.
   - Judge: hard stops rule out an archive recommendation, whatever the
     reading; only the maintainer can override one.
   - Before recommending an archive, wake the session with a read-only
     `/lrh-work-remains` request, check its report against git and GitHub,
     and quote the session's last few lines. If it can't be woken (folder or
     transcript gone), say so and recommend only with the maintainer's yes.
3. **Report.** Verdict, evidence, hard stops and review flags, loose ends
   (open PRs, unlanded records, dirty worktree, scratchpad deliverables),
   what archiving touches, recommendation, then a fenced YAML judgment in the
   snapshot schema's vocabulary. `references/` holds the report format and a
   worked example of the judgment.
4. **Subagent check.** Run the skill (or its session-tool and CLI calls)
   from a subagent and record whether `list_sessions`, `get_session`,
   `list_events`, `send_message` and the lrh CLI work there. If they don't,
   the skill says it must run in the main context.
5. **Rendering and index.** Regenerate the `.claude/`, `.agents/`,
   `.gemini/` and `plugins/lrh/` copies with the repo's export tooling, and
   add the skill to CLAUDE.md's skills index.
6. **Install.** Install at user scope with `lrh skills install` only after
   the maintainer's yes.
7. **Dogfood.** Run it on at least one real session privately; the
   execution record reports only the outcome, never session content.

## Non-Goals

- Archiving, exporting, answering gates, or writing the steward store: those
  belong to `/lrh-steward-triage` and `/lrh-steward-digest` behind their own
  gates.
- Sweeping many sessions or building a batch table (`/lrh-steward-triage`).
- Assembling a snapshot (`lrh steward snapshot build`, PR #922).
- Changing `lrh steward evidence` or `scan`. Gaps found are listed in the
  report as proposed follow-ups; filing them in the steward inbox is a
  separate, authorized steward action.

## Acceptance Criteria

- The skill and its references follow the LRH skill pattern; rendered copies
  are in sync (`lrh skills check`); CLAUDE.md lists it.
- It stops when a current `lrh steward` is not available.
- It never recommends archiving a session with a hard stop, and states a
  reason for every review flag it clears.
- It wakes a session with a read-only `/lrh-work-remains` before any archive
  recommendation, checks the report, and falls back to the maintainer's yes
  when it can't wake one.
- Its judgment uses the snapshot schema's vocabulary, and the worked example
  passes `lrh steward snapshot validate`.
- The subagent-access finding is recorded.
- `lrh validate` reports 0 errors; `scripts/test` passes.

## Validation

- `lrh validate`
- `scripts/test --log`
- `lrh skills check`
- `lrh steward snapshot validate <minimal snapshot wrapping the worked example>`

## Risk Notes

- **Waking writes to another session.** The request is read-only, but it adds
  a turn to that session; the skill sends exactly one and never replies to
  the session's answer.
- **Subagents may lack the session tools.** Then per-candidate triage in
  `/lrh-steward-triage` can't run in subagents as Decision 7 hoped; the
  finding feeds step 6.
- **Merge order with PR #922.** Both PRs append to the workstream's
  `work_items:` list; whichever lands second keeps both lines.

---
resolution: 'Implemented and merged in PR #932: /lrh-execute Step 1 stops on a blocked WI; /lrh-work-item, /lrh-closeout and /lrh-land record open decisions as blocked'
blocked_reason: null
blocked: false
id: WI-EXECUTE-BLOCKED-WI-STOP
title: "Stop /lrh-execute on a blocked work item, and record an open decision as blocked when filing or closing out"
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams: []
related_design:
  - "project/design/open_prerequisite_closing_questions.md"
depends_on:
  - WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - "change the blocked-state validation rules (WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS owns them)"
  - "change general closing-question wording in report steps (WI-SKILLS-LRH-NEXT-STEP-REPORTING owns it); the blocked-stop text in /lrh-execute Step 6 is this item's"
  - "add or install a Claude Code hook"
acceptance:
  - "Given a WI-ID whose file on origin/main is status: proposed with blocked: true, /lrh-execute Step 1 stops after the availability check and before readiness, prompt minting or Step 2, and reports Immediate next action (settle the blocked_reason and clear the flag), Why (the WI is blocked, quoting blocked_reason) and After that (re-run /lrh-execute <WI-ID>, not actionable yet)"
  - "The stop is journaled with the Step 1 stop variant and stop_reason: work_item_blocked; no prompt ID is minted"
  - "For a WS-ID, a blocked candidate is skipped as ineligible with its reason recorded, and the no-ready-WI report lists it with its blocked_reason"
  - "When /lrh-closeout, or /lrh-land's inlined closeout, records a decision as still open for a proposed work item, it sets blocked: true and a blocked_reason naming the decision on that work item in the same closeout commit, and shows that edit in its confirm-gate plan"
  - "/lrh-work-item files a work item with blocked: true and a blocked_reason when the interview leaves a decision open, instead of always writing blocked: false"
  - "Writers preserve existing blockers: a new open decision is added to an existing blocked_reason rather than replacing it; settling one decision removes only that item from blocked_reason; blocked returns to false (and blocked_reason to null) only when the last open blocker is settled"
  - "lrh-closeout/references/closeout-workflow.md's decision matrix has an explicit row for this edit: when a closeout (including one under an AD_HOC record) records an open decision for a proposed work item, it names that work item, marks it blocked and leaves it proposed -- it never resolves it"
  - "A packaging test (alongside tests/packaging_tests/skills_execute_prereq_stop_test.py) asserts the new stop text in the src, .claude, .agents and .gemini copies of lrh-execute, and the flag-setting rule in lrh-closeout, lrh-land and lrh-work-item"
  - "scripts/format --check --diff, scripts/lint, scripts/test and lrh validate pass"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/skills/lrh-execute/SKILL.md
  - src/lrh/skills/lrh-execute/references/creation-pr-check.md
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/lrh-closeout/references/closeout-workflow.md
  - src/lrh/skills/lrh-land/SKILL.md
  - src/lrh/skills/lrh-work-item/SKILL.md
  - src/lrh/skills/lrh-work-item/references/work-item-schema.md
  - tests/packaging_tests/
---

# Stop /lrh-execute on a blocked work item, and record an open decision as blocked when filing or closing out

## Summary

Make an open decision stop execution. `/lrh-execute` Step 1 hard-stops on a
work item marked `blocked: true`, with the existing three-part stop report.
The skills that notice an open decision (`/lrh-work-item` when filing,
`/lrh-closeout` and `/lrh-land`'s closeout when recording a closeout note) write
it onto the work item as `blocked: true` + `blocked_reason`, so readiness and
`/lrh-execute` see it.

## Problem / Context

On 2026-12-12 a session landed the filing PR for `WI-LRH-STEWARD-SCAN` (PR #903)
and offered "Implement WI-LRH-STEWARD-SCAN now with /lrh-execute?" in the
desktop app's next-step box. Its closing text then said one decision was still
open (where a private list of test cases lives). The user clicked yes. The
decision lived only in chat and a closeout note; the work item said
`blocked: false`, so readiness would have reported `prompt_ready: yes`.

Three gaps let this through:

1. A proposed work item cannot be marked blocked:
   `src/lrh/control/work_item_policy.py:137-147` rejects `blocked: true` unless
   `status: active`. `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS` fixes this (this
   item depends on it).
2. Readiness already reports a blocked item as not ready
   (`src/lrh/assist/work_item_prompt_core.py:105-106`), but `/lrh-execute` given
   a WI-ID only carries "not prompt-ready" into the Step 2 gate as a warning
   (`src/lrh/skills/lrh-execute/SKILL.md:187-190`). The Step 2 gate is one more
   click of the kind that failed.
3. Nothing writes the flag. `/lrh-work-item` Step 7 always writes
   `blocked: false`; `/lrh-closeout` and `/lrh-land` record open decisions only
   in prose.

Design and decision matrix: `project/design/open_prerequisite_closing_questions.md`.

### Prior Art Check

**Duplication search**
- In-repo: related, not duplicate.
  `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS` makes the flag expressible and
  excludes `/lrh-execute` changes (its Non-Goals).
  `WI-SKILLS-LRH-NEXT-STEP-REPORTING` covers closing-question wording.
  `WI-EXECUTE-OPEN-PREREQ-PR-STOP` (resolved, PR #795) added the Step 1 stop
  report this item reuses.
- Sibling repos: none identified.
- External libraries: not applicable.
- Recommendation: Proceed.

**Demand search**
- The maintainer's private triage notes (INBOX-051, this incident; INBOX-046),
  kept outside this repository.
- Backlog entry "Review the interim 'sessions that create planning artifacts
  stay open' rule" (PR #899).
- Recommendation: link from the PR; nothing to close.

## Scope

- `/lrh-execute` Step 1 (WI-ID and WS-ID paths), Step 5 journal variant,
  Step 6 report (only the blocked-stop text: a Step 1 blocked stop reports
  its stop report and nothing else, like the open-PR stop), and
  `references/creation-pr-check.md`.
- The flag-writing rule in `/lrh-work-item` (Step 2 interview, Step 7 write),
  `/lrh-closeout` (plan, confirm gate, commit, and the decision matrix in
  `references/closeout-workflow.md`) and `/lrh-land`'s inlined closeout.
- Packaging tests for the new text in every install target.

## Required Changes

1. `/lrh-execute` Step 1: after the availability check passes, read
   `blocked` from the WI on `origin/main`. If true, stop before readiness with
   the three-part report; add `work_item_blocked` to the Step 1 stop
   `stop_reason` list. WS-ID path: skip a blocked candidate, recording its
   `blocked_reason`, and list it in the no-ready-WI report.
2. `references/creation-pr-check.md`: add the blocked stop form and a worked
   example.
3. `/lrh-closeout` and `/lrh-land`: when the closeout note or report names a
   decision as open for a proposed WI, include "set `blocked: true` +
   `blocked_reason`" for that WI in the confirm-gate plan and the closeout
   commit. Add an explicit row to the decision matrix in
   `lrh-closeout/references/closeout-workflow.md`: today an `AD_HOC` record
   limits closeout to execution-record updates (`:24`) and a discovered
   proposed WI is resolved (`:25`), and planning PRs use `AD_HOC` records, so
   neither row covers this edit. The new row names the affected WI, marks it
   blocked and leaves it `proposed`.
4. `/lrh-work-item`: ask whether any decision is still open; if so, write
   `blocked: true` and the reason. Update `/lrh-work-item`'s own Quality
   Checklist (`lrh-work-item/SKILL.md:463`, which requires `blocked: false`)
   and Step 7 (which always writes it).
5. Multiple blockers, in every writer above: `blocked_reason` lists each open
   blocker as its own `; `-separated clause (for example
   `Open decision: <question>; Open decision: <question>`). Add a new open
   decision as a new clause instead of replacing the reason; when one is
   settled, remove only that clause; clear `blocked` (and set
   `blocked_reason: null`) only when the last clause is removed. The change
   that records a decision as settled makes this edit in the same commit:
   `/lrh-closeout` when its note records the decision as settled, otherwise
   the PR or commit that records it. State the format and the clearing rule
   once in `lrh-work-item/references/work-item-schema.md` and cite it from
   each writer. (That file's active-only wording, `:27` and `:132-136`, is
   updated by `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS`.)
6. Re-render installed copies and add packaging tests.

## Non-Goals

- Does not change validation of the blocked state.
- Does not change general closing-question or next-step wording; in
  `/lrh-execute` Step 6 it adds only the blocked-stop text.
- Does not add a hook.
- Does not stop on other `prompt_ready: no` reasons; they stay Step 2 gate
  warnings.

## Acceptance Criteria

- A blocked proposed WI makes `/lrh-execute <WI-ID>` stop in Step 1 with
  Immediate next action / Why / After that, no prompt minted, journaled as
  `work_item_blocked`.
- A blocked candidate is skipped under a WS-ID and listed with its reason.
- `/lrh-closeout` and `/lrh-land` set the flag in the closeout commit when they
  record an open decision, and show it at their confirm gate.
- `/lrh-work-item` files an item with an open decision as blocked.
- Writers preserve other blockers; the flag clears only when the last one is
  settled.
- `closeout-workflow.md` has an explicit row for marking a proposed WI
  blocked without resolving it.
- Packaging tests cover all install targets.
- `scripts/format --check --diff`, `scripts/lint`, `scripts/test` and
  `lrh validate` pass.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh skills check shows no drift between src and the installed copies

## Risk Notes

- Depends on `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS`: until it lands,
  `blocked: true` on a proposed item fails validation, so steps 3-4 cannot be
  exercised.
- A closeout that marks a WI blocked writes to main directly (closeout commits
  do today). The confirm gate must show the edit so the user sees it.
- A work item can carry more than one open blocker. Clearing the flag when
  one decision is settled would re-enable execution while another remains,
  so the flag clears only when the last listed blocker is settled; until
  then `blocked_reason` is updated to list what is still open.

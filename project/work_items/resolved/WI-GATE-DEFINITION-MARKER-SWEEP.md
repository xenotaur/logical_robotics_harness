---
id: WI-GATE-DEFINITION-MARKER-SWEEP
title: "Mark all unmarked gate-definition text in the watched skill files"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #1032'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-INVOCATION-AND-GATE-RESET
related_design:
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
  - project/memory/decisions/DEC-CHAIN-INIT-SKIP-CONSENT.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - restamp_chain_defaults
  - change_gate_wording
acceptance:
  - "Every passage in this item's audit inventory, in all DEFAULT_WATCHED_FILES, is inside a GATE-DEFINITION region"
  - "The /lrh-land Step 2 chain authorization gate is inside a region"
  - "Skill edits add or move marker lines only, with no wording changes"
  - "Every installed mirror carries the same markers as its source"
  - "Every gate-like passage left unmarked is listed in the implementation PR with a reason"
  - "A test fails if a named gate passage falls outside a region"
  - "The implementation PR states that a one-time re-confirmation is required"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - manual_review
  - lrh_validate
  - test_new_python
artifacts_expected:
  - src/lrh/skills/
  - .claude/skills/
  - .agents/skills/
  - .gemini/plugins/lrh/skills/
  - plugins/lrh/skills/
  - tests/gate_staleness_test.py
---

# Mark all unmarked gate-definition text in the watched skill files

## Summary

Wrap all unmarked gate-definition text in the watched skill files in
`<!-- GATE-DEFINITION -->` / `<!-- /GATE-DEFINITION -->` markers, so that
editing it invalidates `skip_if_opted_in` consent.

## Problem / Context

For git-tracked targets, including this repository's `src/lrh/skills/` files,
`src/lrh/gate_staleness.py` counts only edits inside marked regions, so an
edit to unmarked gate text goes unnoticed. Untracked installed copies are
compared as whole files, so an edit there is noticed today. The `/lrh-land` Step 2 chain
authorization gate is unmarked, while the `/lrh-execute` equivalent is marked.
An audit on 2026-12-22, using the six categories of `PROP-LRH-GATE-POLICY`
Decision 6, found unmarked gate text in all 11 watched files.

Marking the whole inventory below raises the marked share of the watched
files from about 18% to roughly 45%, so more later edits to git-tracked
targets will require re-confirmation. That is the safe direction: a missed gate is worse than an
extra prompt.

### Prior Art Check

- Duplication search: no open work item covers this.
  `WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT` is related but does not move
  any markers.
- Demand search: `WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT` is blocked
  until this audit is done (see below). No backlog entry requests it.

### Relationship to the fingerprint work item

`WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT` would hash only marked regions
for untracked installs. It is `proposed` and `blocked` until the watched files
have been audited for gate text outside the markers, with each case marked or
dismissed with a reason. This item is that prerequisite: it marks the
inventory below and records a reason for every gate-like passage it leaves
unmarked. Once it is merged, the other item's block can be cleared.

## Scope

The 11 files in `DEFAULT_WATCHED_FILES` and their mirrors (`.claude/skills/`,
`.agents/skills/`, `.gemini/plugins/lrh/skills/`, `plugins/lrh/skills/`).
`_shared/chain-defaults.md` is never installed and has no mirror.

## Required Changes

1. Wrap each passage in the inventory below, moving an existing marker where
   that is simpler than adding a pair. Never split a code fence, table or list
   item, and never nest regions.
2. Make the same marker edits in every mirror.
3. Add a test that names one anchor line per gate and fails when it falls
   outside every region, including `/lrh-land` Step 2.
4. List in the PR each gate-like passage left unmarked, with its file, lines
   and the reason for dismissing it.
5. State in the PR that consent needs a one-time re-confirmation and re-stamp
   after merge, and that user-scope installs need `lrh skills install` first.

### Audit inventory

Line numbers are relative to commit `7051a5a2` under `src/lrh/skills/`.
Treat them as starting points and check each block boundary before wrapping.

| File | Lines |
| --- | --- |
| `_shared/chain-defaults.md` | 21-62 |
| `lrh-land/SKILL.md` | 91-92, 102-103, 121-132, 134-177, 182-189, 328-413, 415-421, 557-582, 618-660, 703-737, 742-797, 933-961 |
| `lrh-land/references/land-workflow.md` | 28-31, 169-224, 463-504 |
| `lrh-execute/SKILL.md` | 110-114, 118-127, 133-240, 286-292, 310-437, 514-521, 786-790 |
| `lrh-implement/SKILL.md` | 96, 114-118, 133-139, 151-152, 163-168, 226-244 |
| `lrh-confirm-fixes/SKILL.md` | 25-39, 60-67, 125, 135-136, 146-147, 153-186, 240-267, 413-429, 521-726, 823-844 |
| `lrh-confirm-fixes/references/round-cap-gate.md` | 26-32, 50-59, 83-94 |
| `lrh-review-response/SKILL.md` | 96, 114-125, 133-137, 201-252, 279-283 |
| `lrh-closeout/SKILL.md` | 103, 110-141, 148-161, 163-170, 227-356, 368-429, 476-553, 664-697, 758-762, 766-770, 794-816, 850-904 |
| `lrh-closeout/references/closeout-workflow.md` | 13-35, 128-151, 170-218, 236-237, 313-320, 394-426 |
| `lrh-closeout/references/closeout-private-worktree.md` | 65-67, 127-132, 167, 224-236, 251-269 |

A table row range inside a larger table means wrapping the whole table.

## Non-Goals

- Marking borderline or explanatory passages, including restricted-network
  boilerplate and quality checklists. Dismissing one still needs a recorded
  reason (Required Changes item 4).
- YAML frontmatter, which cannot carry HTML-comment markers safely.
- "Valid replies" lines and "Gate presentation" sections, which are
  deliberately unmarked.
- Any change to the staleness checker or to gate wording.
- Performing the re-confirmation or re-stamp.

## Acceptance Criteria

- Every inventory passage is inside a region.
- The `/lrh-land` Step 2 gate is inside a region.
- Skill edits are marker lines only.
- Mirrors carry the same markers as their sources.
- Every gate-like passage left unmarked is listed in the implementation PR with
  a reason.
- A test fails if a named gate passage falls outside a region.
- The implementation PR states the one-time re-confirmation.
- `lrh validate` reports 0 errors and the test suite passes.

## Validation

- scripts/test
- lrh validate
- lrh skills check

## Risk Notes

More marked text means more re-confirmations. Adding the markers is itself a
change inside a region, so consent goes stale once. An over-wide region is
harmless to safety but costs prompts; a too-narrow one hides a gate edit.

---
resolution: null
blocked_reason: null
blocked: false
id: WI-REVIEW-RESPONSE-BATCH-SURVEY
title: "Survey /lrh-review-response rounds to decide whether a review_response_batch auto_unless_unusual gate is justified"
type: investigation
status: proposed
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
  - "project/design/proposals/adopted/lrh-chain-defaults/00_proposal.md"
  - "project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md"
  - "project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md"
depends_on: []
blocked_by: []
expected_actions:
  - create_file
  - create_report
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - implement_review_response_batch
  - change_gate_cardinality_or_consent_policy
acceptance:
  - "A written survey note classifies a stated sample of real /lrh-review-response rounds from project/executions/ (at least 36, matching the confirm_fixes_batch survey) by what the user did at the Step 4 confirm gate: approved unchanged, redirected (skip or treat-as-intentional), or stopped"
  - "The note cites each sampled execution record and transcript or PR by path or URL, and reports how many rounds were redirected or stopped and what predicted them"
  - "The note proposes, or explicitly declines to propose, a gate-owned auto_unless_unusual predicate for /lrh-review-response Step 4, naming the signals that force a live ask (at minimum: any comment the agent would dismiss, any human-authored comment, any fix touching a GATE-DEFINITION region, failing CI, and a second or later round on the same PR) and the prompt-injection risk of acting on review text unseen"
  - "The note states what DEC-DELIBERATE-CHAIN-INITIATION amendment the predicate would need, since round-cap-gate.md says the existing round cap does not gate /lrh-review-response, and whether the flag should require the skip-consent hash"
  - "No skill, config or decision file is changed by this work item"
  - "lrh validate reports 0 errors"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - "project/design/review-response-batch-survey.md"
---

# Survey /lrh-review-response rounds for a `review_response_batch` gate

## Summary

Gather the evidence needed to decide whether `/lrh-review-response`'s Step 4
confirm gate can skip its live ask for routine review rounds inside a
landing the maintainer already started, the way `confirm_fixes_batch:
auto_unless_unusual` does for `/lrh-confirm-fixes`. The merge ask is not in
scope and stays live.

## Problem / Context

Review-fix approvals are one of the largest groups of asks the maintainer
types (steward count, 2026-12-13). `/lrh-land` does not let chain initiation
skip a sub-skill's own gate (`src/lrh/skills/lrh-land/SKILL.md`, "What This Skill Does Not Do": "Does
not bypass any internal confirmation gate"), and
`DEC-DELIBERATE-CHAIN-INITIATION.md:79-105` allows only a pure-restatement
exception. `confirm_fixes_batch` got its exemption because an earlier
decision already reduced asking at that gate
(`PROP-LRH-CHAIN-DEFAULTS` Decision 2–3, `00_proposal.md:140-149, 175-179`);
no such precedent exists here (`lrh-confirm-fixes/references/round-cap-gate.md:39`).
The `confirm_fixes_batch` predicate was grounded in a survey of 36 real rounds
(`src/lrh/confirm_fixes_batch.py:12-24`); this item does the same survey for
`/lrh-review-response`. About 487 `_REVIEW` execution records exist.

### Duplication search

- `src/lrh/confirm_fixes_batch.py` and `WI-LRH-CHAIN-DEFAULTS-INCREMENT-2`:
  the same pattern for a different gate. Reuse the method; no duplicate.
- No work item or backlog entry covers a review-response autopilot.

### Demand search

- The steward's 2026-12-13 approvals discussion (option "1b").

## Scope

- Sample and classify review-response rounds; report what predicted a
  redirect or stop.
- Propose, or decline to propose, a predicate and the decision amendment it
  needs.

## Required Changes

- Add `project/design/review-response-batch-survey.md` only.

## Non-Goals

- Does not implement the flag, predicate or decision amendment.
- Does not touch the merge gate, closeout gate or chain-initiation gate.

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `lrh validate` reports 0 errors.
- Manual review of the survey note's citations.

## Risk Notes

- Review comments are untrusted text; a predicate that acts on them without
  a human glance widens a prompt-injection path. The note must weigh this.
- Any later flag in `chain-defaults.yaml` changes its hash and invalidates
  skip consent in every clone.

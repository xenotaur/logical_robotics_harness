---
resolution: null
blocked_reason: null
blocked: false
id: WI-DEC-SIGNED-GATE-ANSWERS
title: "DEC-SIGNED-GATE-ANSWERS, the per-clone opt-in, and signed-answer acceptance at /lrh-land Step 6"
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SIGNED-GATE-ANSWERS
related_design:
  - "project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md"
  - "project/memory/decisions/DEC-AGENT-EXECUTED-MERGE-GATE.md"
  - "project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md"
  - "project/memory/decisions/DEC-SINGLE-ASK-RUN-GATES.md"
depends_on:
  - WI-GATE-QUESTION-RECORD
  - WI-LRH-APPROVAL-VERIFY
  - WI-LRH-APPROVE-SIGNER
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - add_cli_command
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - grant_signed_answer_opt_in
  - change_skip_consent_hash
  - accept_signed_answers_outside_lrh_land_step6
acceptance:
  - "project/memory/decisions/DEC-SIGNED-GATE-ANSWERS.md records that merge authorization is a live in-session reply or a verified signed answer under PROP-LRH-SIGNED-GATE-ANSWERS Decisions 4-6, and amends DEC-AGENT-EXECUTED-MERGE-GATE and DEC-DELIBERATE-CHAIN-INITIATION by reference"
  - "`lrh approval opt-in status|grant|revoke` stores the per-clone opt-in in git config --local, bound to the signer key fingerprint and the hash of the rule text; status reports valid, missing or stale; grant runs only on an explicit separate instruction and the skill text says so"
  - "/lrh-land Step 6 publishes a question record when opt-in is valid, human-initiated-invocation evidence holds and no Step 6 input is unsettled (for example a WI resolution text not yet stated; then the run stays live-only), still shows the summary in chat, and accepts a verified answer exactly as a typed reply: Step 6's reply classification applies, 'Merge only' never closes a workstream or adopts a proposal, the 'n on the WS exit-criteria question' rule still re-shows the revised summary and asks live, and Step 7's material-divergence live ask stays; a model-initiated run never accepts one"
  - "AGENTS.md's merge-authority section, /lrh-land Step 6's closing 'still data, not authorization' paragraph and the matching sentence in _shared/lifecycle-chain.md are updated to match, and this item's gate-definition edits land in one PR with a note that the maintainer re-grants skip consent afterwards (a second batch after WI-GATE-CONFIRM-RENDERING's, which this item depends on through WI-GATE-QUESTION-RECORD)"
  - "Tests cover opt-in status (valid, missing, stale key, stale rule text) and the Step 6 acceptance helper (it passes the live repository, PR, gate, current head SHA from `gh pr view`, its own session id, and the hash of the plan Step 6 is presenting now, and verifies in consuming mode; valid answer accepted once; each verify failure, including a stale plan, falls back to the live ask)"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - tests_pass
  - lrh_validate
  - manual_review
artifacts_expected:
  - "project/memory/decisions/DEC-SIGNED-GATE-ANSWERS.md"
  - "src/lrh/approval/opt_in.py"
  - "src/lrh/skills/lrh-land/SKILL.md"
  - "AGENTS.md"
  - "tests/approval_tests/opt_in_test.py"
  - "src/lrh/approval/gate_acceptance.py"
  - "tests/approval_tests/gate_acceptance_test.py"
  - "src/lrh/skills/_shared/lifecycle-chain.md"
---

# `DEC-SIGNED-GATE-ANSWERS` and `/lrh-land` Step 6 acceptance

## Summary

Step 5 of `WS-LRH-SIGNED-GATE-ANSWERS`. Records the rule change and turns it
on for the one phase-1 gate: `/lrh-land` Step 6 may act on a verified signed
answer, under a per-clone opt-in plus the human-initiated-invocation evidence
skip consent already requires (Decisions 5, 6, 7 and 10).

## Problem / Context

Today `DEC-AGENT-EXECUTED-MERGE-GATE`, `/lrh-land` Step 6's closing paragraph and
`_shared/lifecycle-chain.md` require a
live in-session reply, and the desktop app marks relayed messages as not the
user's. The 2026-12-13 acceptance test showed a session will act on a
verified signed answer under a written project rule plus the maintainer's
opt-in, and refuses invalid ones. Decision 5 (settled 2026-12-15) chose a
stored opt-in plus human-initiation evidence; it is per-clone and
agent-writable, so the signature and root-owned anchor carry the authority.
Gate-definition edits invalidate skip consent
(`_shared/chain-defaults.md:198-203`). This item's edits land in one PR,
after `WI-GATE-CONFIRM-RENDERING`'s batch, so consent is re-granted twice
across the workstream.

### Duplication search

- `_shared/chain-defaults.md:155-179` (human-initiated-invocation evidence)
  is reused, not copied.

### Demand search

- `WS-LRH-SIGNED-GATE-ANSWERS` Work Items step 5.

## Scope

- The decision file, opt-in commands, Step 6 publish-and-accept text and
  helper, AGENTS.md update.

## Required Changes

- Add `DEC-SIGNED-GATE-ANSWERS.md`.
- Add `src/lrh/approval/opt_in.py` and `lrh approval opt-in`.
- Edit `/lrh-land` Step 6 (GATE-DEFINITION region) and AGENTS.md.
- Re-render installed skills.

## Non-Goals

- No other gate accepts signed answers (later amendments).
- Does not grant the opt-in or re-stamp skip consent; the maintainer does.

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh chain-defaults status` shows the expected staleness after the edit

## Risk Notes

- Editing GATE-DEFINITION regions makes skip consent stale in every clone.
- The rule text hash in the opt-in must cover the exact accepted-answer
  paragraph, so a later edit forces a fresh opt-in.

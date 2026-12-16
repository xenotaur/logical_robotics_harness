---
resolution: null
blocked_reason: null
blocked: false
id: WI-LRH-STEWARD-GATE-NUDGES
title: "Steward gate nudges: show pending question records and tell a session when its signed answer is ready"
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
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
depends_on:
  - WI-DEC-SIGNED-GATE-ANSWERS
  - WI-LRH-STEWARD-SNAPSHOT-BUILD
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - sign_gate_answers
  - relay_approval_text
  - grant_signed_answer_opt_in
acceptance:
  - "The steward snapshot build links each session's ask to its pending question record and marks whether a signed answer file exists, and the dashboard shows both"
  - "When a signed answer exists for a pending record, the steward sends that session only a plain nudge naming the question record id; the nudge carries no approval wording and the session verifies the answer itself"
  - "PROP-LRH-SESSION-STEWARD gets a note (Decision 4 and the gate-relay Non-Goal) that the steward carries questions and nudges but never signs or relays approvals"
  - "At least one real PR is merged and closed out through /lrh-land on a signed answer delivered by a steward nudge, and one deliberately invalid answer is refused, both recorded in execution records"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - tests_pass
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/steward_snapshot.py"
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "src/lrh/steward_dashboard/render.py"
  - "src/lrh/skills/lrh-session-triage/SKILL.md"
---

# Steward gate nudges

## Summary

Step 6 of `WS-LRH-SIGNED-GATE-ANSWERS`, and its dogfood. The steward shows
which sessions have a pending gate question and which have a signed answer
waiting, and sends a plain nudge so the waiting session reads and verifies
its answer (Decision 7).

## Problem / Context

In the 2026-12-13 acceptance test the file-plus-plain-nudge case (C4)
worked: plain nudges relay, while approval text inside a relayed message is
refused by design. `PROP-LRH-SESSION-STEWARD` Decision 4 and its Non-Goal say
the steward does not relay or attest approvals; that stays true, and this
item adds a note saying so. The workstream's last exit criterion (a real PR
landed on a signed answer, plus a refused invalid one) is met here.

### Duplication search

- `WI-LRH-STEWARD-SNAPSHOT-BUILD` assembles the snapshot this item extends;
  this item depends on it rather than duplicating it.

### Demand search

- `WS-LRH-SIGNED-GATE-ANSWERS` Work Items step 6.

## Scope

- Snapshot and dashboard fields, nudge wording and sending path in the
  steward's own workflow, steward proposal note, dogfood run.

## Required Changes

- Extend `src/lrh/steward_snapshot.py` and the dashboard render.
- Add the nudge step to the steward workflow with its confirm gate where the
  steward proposal requires one.
- Edit the steward proposal note.

## Non-Goals

- The steward never signs, never writes answer files, and never sends
  approval text.
- No scheduled or automatic nudging in version 1.

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- Dogfood evidence in execution records.

## Risk Notes

- A nudge that quotes the answer would look like a relayed approval and be
  refused; keep it to the record id.

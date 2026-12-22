---
resolution: 'Implemented and merged in PR #1012 (commit d65b74dd)'
blocked_reason: null
blocked: false
id: WI-GATE-QUESTION-RECORD
title: "Gate question records: schema, canonical plan hash, and the publish command /lrh-land Step 6 will use"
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
related_workstreams:
  - WS-LRH-SIGNED-GATE-ANSWERS
related_design:
  - "project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md"
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
depends_on:
  - WI-GATE-CONFIRM-RENDERING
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
  - implement_approval_verify
  - implement_approve_signer
  - accept_signed_answers_in_any_gate
acceptance:
  - "A documented schema (docs/reference/schemas/gate-question-record.md) defines a question record: schema version, repository, PR, head SHA, gate, session id, question text, the full presented plan, the plan hash over its canonical serialization, the declared valid replies, a nonce, created_at and expires_at (default 2 hours)"
  - "A library function and `lrh approval publish` write a record atomically under ~/.local/state/lrh/gates/ and print its id; canonical serialization and the plan hash are deterministic and covered by unit tests (same plan, same hash; any changed field, different hash)"
  - "The reply sets are defined for /lrh-land Step 6 both with and without a workstream closeout on offer, reusing WI-GATE-CONFIRM-RENDERING's declared replies. 'Merge only' (merge without accepting the criteria) is a signed reply; an explicit criteria 'n' is not, because /lrh-land Step 6's 'n on the WS exit-criteria question' rule changes the plan and requires a re-shown summary, so the session withdraws the record and asks live (or publishes a new record for the revised plan)"
  - "`lrh approval list` shows pending records (id, repository, PR, gate, created_at, expiry) read-only, and is covered by a test"
  - "No record is published while Step 6 still has an unsettled input (for example a WI resolution text not yet stated); the gate stays live-only for that run, and this rule is in the schema doc"
  - "The steward snapshot ask gains an optional question_record field (record id) documented in docs/reference/schemas/steward-snapshot.md, with schema validation and a test"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - tests_pass
  - lrh_validate
  - manual_review
artifacts_expected:
  - "docs/reference/schemas/gate-question-record.md"
  - "src/lrh/approval/question_record.py"
  - "tests/approval_tests/question_record_test.py"
  - "docs/reference/schemas/steward-snapshot.md"
---

# Gate question records

## Summary

Step 2 of `WS-LRH-SIGNED-GATE-ANSWERS`. A gate that may accept a signed
answer publishes a question record holding the full plan it showed, so the
maintainer can read exactly what an answer authorizes and the verifier can
check the answer covers that plan (Decision 1). This item builds the record
format, its canonical hash and the publish command. It does not make any
gate accept signed answers.

## Problem / Context

`PROP-LRH-SIGNED-GATE-ANSWERS` Decision 1, as amended in PR #921 after
Copilot review: a plan hash alone cannot stand in for `/lrh-land` Step 6's
preview (`src/lrh/skills/lrh-land/SKILL.md`, "Present both halves together"),
so the record carries
the plan itself. Records live in a user-level directory so one tool can scan
across worktrees; they carry no authority, so agent-writable storage is
acceptable. The steward snapshot's `ask` (`docs/reference/schemas/steward-snapshot.md`,
`#### ask`) gets a pointer to the record.

Findings carried from the PR #921 and #935 reviews: Step 6 may still ask
for a WI resolution text at the gate, which a fixed signed reply cannot
supply; Decision 9 defined replies only for the WS-closeout case.

### Duplication search

- `WI-GATE-CONFIRM-RENDERING` declares valid replies per gate; this item
  reuses that list rather than defining its own.
- The steward snapshot schema (`WI-LRH-STEWARD-SNAPSHOT-SCHEMA`, resolved)
  describes asks but stores no plan; no duplicate.

### Demand search

- `WS-LRH-SIGNED-GATE-ANSWERS` Work Items step 2.

## Scope

- Record schema doc, canonical serialization, plan hash, atomic write.
- `lrh approval publish` (and a matching `lrh approval list` for pending
  records, read-only).
- Reply sets for `/lrh-land` Step 6 with and without a WS closeout.
- Optional `question_record` field on the steward snapshot `ask`.

## Required Changes

- Add `src/lrh/approval/` with the record model and serializer.
- Add the CLI subcommands under `lrh approval`.
- Add the schema doc and the snapshot schema field.
- Tests for hashing, round-trip and the unsettled-input rule.

## Non-Goals

- No signing and no verification (steps 3 and 4).
- No change to any SKILL.md gate text; `/lrh-land` starts publishing in
  `WI-DEC-SIGNED-GATE-ANSWERS`.
- No Codex or Antigravity support.

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`

## Risk Notes

- The plan text is shown to the maintainer at signing; it must be the same
  text the session presented, so serialization must not reorder or drop
  fields. Hash tests guard this.

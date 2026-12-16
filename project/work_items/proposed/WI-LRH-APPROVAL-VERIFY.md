---
resolution: null
blocked_reason: null
blocked: false
id: WI-LRH-APPROVAL-VERIFY
title: "lrh approval verify: fail-closed verification of signed gate answers against a root-owned trust anchor"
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
depends_on:
  - WI-GATE-QUESTION-RECORD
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
  - write_or_change_etc_lrh_allowed_signers
  - accept_signed_answers_in_any_gate
acceptance:
  - "`lrh approval verify <answer> --repo <r> --pr <n> --gate <g> --head-sha <sha> --session-id <id> --plan-hash <h>` runs `ssh-keygen -Y verify` with namespace lrh-gate-answer against /etc/lrh/allowed_signers and exits 0 only when every check passes; the caller supplies its live values (repository, PR, gate, the PR's current head SHA, its own session id, and the hash of the plan it is presenting now), every one is required, and verify compares each with the record and the signed answer, requiring the plan hash to equal both the record's plan hash and the hash recomputed from the record's plan text; any failure exits non-zero with a reason and the caller falls back to the live ask"
  - "Tests cover: a valid answer; a bad signature; an unknown signer; a wrong namespace; a record and answer that agree with each other but not with the caller's live repository, PR, gate, head SHA or session id; a plan hash that does not match the plan text recomputed from the record; a validly signed answer whose plan differs from the caller-supplied current plan hash (a stale plan at the same head and session); an answer that is not one of the record's valid replies; an expired answer; and a replayed nonce"
  - "verify refuses when the anchor file is missing, not owned by root, or writable by group or others, and reports why"
  - "A single-use nonce store under ~/.local/state/lrh/gates/ records a nonce only in consuming mode (`--consume`, used only by gate acceptance) and only after every other check passes, so a rejected answer never spends one; the default check mode never writes the store, so the signer's self-check does not spend the answer, and a test shows a check followed by one consuming acceptance succeeds and a second consuming acceptance is rejected as a replay"
  - "docs/how-to/set-up-signed-gate-answers.md explains creating /etc/lrh/allowed_signers with sudo, its ownership and mode, and that sessions must never edit it"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - tests_pass
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/approval/verify.py"
  - "tests/approval_tests/verify_test.py"
  - "docs/how-to/set-up-signed-gate-answers.md"
---

# `lrh approval verify`

## Summary

Step 3 of `WS-LRH-SIGNED-GATE-ANSWERS`. A session acts on a signed answer
only after this command accepts it; every failure falls back to today's live
ask (Decision 4). It checks the signature against a root-owned trust anchor
(Decision 3) and binds the answer to one repository, PR, gate, head SHA,
session and plan.

## Problem / Context

The 2026-12-13 acceptance test showed a session refusing a wrong-SHA answer
and a replay, using a throwaway shell verifier. This item makes that verifier
real and tested. Every session runs as the maintainer's macOS user and
sandboxing is not a security boundary, so the anchor must be root-owned; a
user-owned file could be swapped for an agent's key.

The PR #921 self-review noted the WS exit criterion's test list missed the
namespace check and that Decision 1's session id was never checked; both are
in this item's acceptance.

### Duplication search

- No signature verification exists in `src/lrh/`. `ssh-keygen -Y verify` is
  used rather than a new crypto dependency.

### Demand search

- `WS-LRH-SIGNED-GATE-ANSWERS` Work Items step 3.

## Scope

- Verify command and library function, with a non-consuming check mode
  (default) and a consuming mode for gate acceptance; nonce store; anchor
  permission check; comparison against the caller's current plan hash.
- How-to guide for the trust anchor.

## Required Changes

- Add `src/lrh/approval/verify.py` and the `lrh approval verify` subcommand.
- Add the nonce store.
- Add the how-to guide.

## Non-Goals

- Does not create or edit `/etc/lrh/allowed_signers`; the maintainer does
  that with sudo.
- Does not make any gate accept signed answers (step 5).

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`

## Risk Notes

- Tests must use a temporary anchor path, never the real one; the anchor
  path is injectable for tests only, and the CLI's default is fixed.
- The nonce store is agent-clearable; replay stays bounded by the SHA and
  plan binding and the expiry.

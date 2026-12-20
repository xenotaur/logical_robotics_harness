---
resolution: null
blocked_reason: null
blocked: false
id: WI-LRH-APPROVE-SIGNER
title: "lrh approve: terminal signer that shows each pending gate question and its full plan, then signs with a Secretive Touch ID key"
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
  - WI-LRH-APPROVAL-VERIFY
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
  - sign_without_interactive_choice
  - store_private_key_material
  - accept_signed_answers_in_any_gate
acceptance:
  - "`lrh approve` lists pending, unexpired question records; for the chosen one it prints the question and the full presented plan from the record, then the valid replies, and signs only the reply the maintainer picks interactively"
  - "Signing uses `ssh-keygen -Y sign -n lrh-gate-answer` with a key held by an SSH agent (Secretive Secure Enclave key, created with authentication required); the answer file is written next to its record and self-checked with lrh approval verify in its non-consuming check mode, passing the record's own values (the signer has no live session to compare with), before reporting success, so the nonce stays unspent for the waiting session"
  - "lrh approve refuses to run without an interactive terminal on stdin and stdout, and never accepts the reply as a command-line argument"
  - "The how-to guide documents creating the Secretive key with authentication required, adding its public key to /etc/lrh/allowed_signers, and what happens when Touch ID is unreachable (for example a docked laptop with its lid closed), as observed on the maintainer's Mac"
  - "Tests cover listing, expiry filtering, the TTY refusal, and an end-to-end path with a throwaway key: sign, self-check, then one consuming gate acceptance succeeds and a replay is rejected"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - tests_pass
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/approval/approve.py"
  - "tests/approval_tests/approve_test.py"
  - "docs/how-to/set-up-signed-gate-answers.md"
---

# `lrh approve`, the terminal signer

## Summary

Step 4 of `WS-LRH-SIGNED-GATE-ANSWERS`. The maintainer answers pending gate
questions from one terminal: each question is shown with the full plan it
authorizes, and the chosen reply is signed with a Touch ID key (Decisions 2
and 8).

## Problem / Context

Decision 2 (settled 2026-12-15, PR #935) chose a Secretive Secure Enclave
key: no extra hardware, works with the system `ssh`; the macOS `ssh-keygen`
has no FIDO provider. The Touch ID dialog's text is supplied by the caller
(`LAContext.h:153`), so the rule until an LRH-owned signer exists is: never
touch a prompt you did not start. Requiring a TTY and an interactive choice
keeps agent Bash calls (which have no TTY) from driving the signer; it is a
guard, not a security boundary — the Touch ID press is.

### Duplication search

- Nothing in `src/lrh/` signs. Secretive and `ssh-keygen` do the key work.

### Demand search

- `WS-LRH-SIGNED-GATE-ANSWERS` Work Items step 4.

## Scope

- `lrh approve` list, show, choose, sign, self-check (non-consuming).
- Key setup and lid-closed behaviour in the how-to guide.

## Required Changes

- Add `src/lrh/approval/approve.py` and the subcommand.
- Extend the how-to guide from `WI-LRH-APPROVAL-VERIFY`.

## Non-Goals

- No batch signing of several questions in one Touch ID press (later, with
  the Console window).
- No LRH Console window (follow-on workstream).
- No FIDO key support beyond documenting it as the multi-machine fallback.

## Acceptance Criteria

See frontmatter `acceptance`.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- Manual: sign one answer on the maintainer's Mac with Touch ID, lid open
  and lid closed.

## Risk Notes

- An agent can still run `ssh-keygen -Y sign` itself and raise a Touch ID
  prompt; the maintainer must only approve prompts they started.

---
resolution: null
blocked_reason: null
blocked: false
id: WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING
title: "Bind skip consent to chain-defaults policy values instead of the file blob hash"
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
  - WS-INVOCATION-AND-GATE-RESET
related_design:
  - project/design/proposals/proposed/chain-defaults-multi-clone/00_proposal.md
  - project/memory/decisions/DEC-GATE-POLICY-CASCADE.md
  - project/memory/decisions/DEC-CHAIN-INIT-SKIP-CONSENT.md
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - create_file
  - add_cli_command
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - weaken_fail_closed_staleness
  - modify_closeout_with_merge
  - bundle_consent_grant_with_other_confirm
  - store_consent_in_tracked_file
acceptance:
  - "Skip consent is a SHA-256 of the YAML-loaded profile with `confirmed_commit` and `confirmed_at` removed, serialized with sorted keys, stored under the git-config key `lrh.chainDefaults.skipConsentPolicyHash`"
  - "A re-stamp or a comment-only edit leaves `consent.valid` true; a change to any other field makes it false"
  - "`lrh chain-defaults grant-consent --project-root ROOT` writes the key for the clone that contains ROOT, is the only grant path the skills name, and is listed in the skills' CLI preflight"
  - "The old `skipConsentHash` key never makes consent valid; `status` reports that it is present and that one regrant is needed"
  - "A new decision record states the binding, and every current-state statement of the blob binding in the skills, docs, code messages, `DEC-GATE-POLICY-CASCADE` and `PROP-LRH-GATE-POLICY` is updated"
  - "`lrh validate` reports 0 errors, the test suite passes, and rendered skill copies are up to date"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/chain_defaults_status.py
  - src/lrh/cli/main.py
  - project/memory/decisions/DEC-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING.md
  - project/memory/decisions/DEC-GATE-POLICY-CASCADE.md
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
  - src/lrh/skills/_shared/chain-defaults.md
  - src/lrh/skills/lrh-land/references/land-workflow.md
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - docs/reference/cli/chain-defaults.md
  - tests/chain_defaults_status_test.py
  - tests/cli_tests/main_tests/chain_defaults_test.py
  - rendered copies of the changed skills under .claude/skills, .agents/skills, .gemini/plugins/lrh/skills and plugins/lrh
---

# WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING
## Summary

Bind `skip_if_opted_in` consent to the policy values in
`project/config/chain-defaults.yaml` instead of the file's blob hash, so a
re-stamp stops invalidating consent in every clone.

## Problem / Context

Consent is the git blob hash of the profile (`read_consent_hash`,
`src/lrh/chain_defaults_status.py:212`; `hash_object`, `:229`;
`DEC-GATE-POLICY-CASCADE.md:57`). The `confirmed_commit`/`confirmed_at` stamp is
in that file, so each re-stamp invalidates consent in every clone even though
the values the human agreed to are unchanged. The owner decided on 2026-11-13
not to accept that. `DEC-CHAIN-INIT-SKIP-CONSENT.md:89` originally bound consent
to the condition values.

Changed gate text is still guarded by the staleness check, which forces
`always_confirm` until a live confirmation clears it.

### Duplication search
- In-repo: No existing implementation found. Related: the blob binding in `src/lrh/chain_defaults_status.py`
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: Found: WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS (resolved), which deferred this as a Non-Goal
- Proposals: Found: PROP-CHAIN-DEFAULTS-MULTI-CLONE, Decision 1 (this item implements it)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- A policy-value hash, a new git-config key, and a `grant-consent` command.
- A decision record, and updates to every live statement of the old binding.
- A notice for clones that still hold the old key.

## Required Changes

1. `src/lrh/chain_defaults_status.py`:
   - Hash the loaded profile without the two stamp fields: JSON with sorted
     keys, dates converted to ISO strings. Every other field counts, including
     ones added later.
   - `compute_status` compares it with the new key and reports whether the old
     key is present.
   - Add the grant, writing with `git -C ROOT config --local`.
   - Drop the re-stamp message that says consent is now invalid (`:699`).
2. `src/lrh/cli/main.py`: add `grant-consent` with `--project-root` and
   `--format`; exit 2 and write nothing if the profile is missing or invalid.
   Add it to `CLI_CAPABILITIES`.
3. Decision record: add
   `DEC-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING.md` with the binding, the reason,
   and the accepted consequence in the proposal's Decision 1. Correct the
   blob-hash clause in `DEC-GATE-POLICY-CASCADE.md:57` and in
   `lrh-gate-policy/00_proposal.md:118`.
4. Skill text, keeping the shared file and its inlined copy in sync. In
   `_shared/chain-defaults.md` the statements are at lines 61, 123-126, 137,
   148-155, 181 and 359. In `lrh-config-gates/SKILL.md` they are in Step 2
   (Consent), Step 3b (including the paragraph that withholds Step 4 on a
   checkout with an old stamp) and Step 4. Search for `skipConsentHash`,
   `hash-object` and `blob hash` rather than relying on these numbers.
   Also add `grant-consent` to the "CLI/skill preflight" paragraph
   (`_shared/chain-defaults.md:392` and its inlined copy) and to the preflight
   in `lrh-config-gates/SKILL.md:185`, so an older CLI is caught before the
   grant is attempted.
5. `docs/reference/cli/chain-defaults.md`: document `grant-consent` and the new
   binding (lines 45 and 171 state the old one).
6. Re-render the changed skills for every target.
7. Tests: key order and comments do not change the hash; each policy field and
   an unknown extra field do; a re-stamp keeps consent valid; the old key alone
   is not valid consent; the grant targets `--project-root`, not the current
   directory; and a missing profile exits 2 with nothing written.

## Non-Goals

- Do not change staleness, fingerprints or re-stamping.
- Do not convert the old consent value. One regrant per clone is intended, so
  the human agrees to the new binding.
- Do not combine the grant with another confirmation.
- Do not add per-person acknowledgement of re-stamps; that is an open question
  in the proposal.

## Acceptance Criteria

- Consent is the policy-value hash under the new key, and the old key never
  validates.
- Re-stamps and comments leave it valid; any other field change invalidates it.
- `grant-consent` is the only grant path the skills name, and the skills' CLI
  preflight requires it.
- The decision record exists and no live statement of the blob binding remains.
- `lrh validate` reports 0 errors, tests pass, rendered copies are up to date.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `lrh chain-defaults status --project-root . --format json`
- `git grep -n "skipConsentHash\|hash-object" -- src/lrh docs`
- `lrh skills check --target all --local --source current-repo`

## Risk Notes

- A collaborator's re-stamp will clear git-tracked staleness without
  invalidating anyone else's consent. The proposal accepts this while one person
  runs chains; the decision record must say so and name the revisit condition.
- Installed skills older than this change still run the old grant command, which
  the new CLI ignores. The result is an extra question, not a wrong skip.
- The edits touch GATE-DEFINITION regions, so this repository reads stale once
  after merge.

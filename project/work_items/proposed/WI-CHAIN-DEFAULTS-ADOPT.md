---
resolution: null
blocked_reason: null
blocked: false
id: WI-CHAIN-DEFAULTS-ADOPT
title: "Add an adopt step that records this machine's baseline against the existing stamp"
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
  - src/lrh/skills/_shared/chain-defaults.md
depends_on:
  - WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING
  - WI-CHAIN-DEFAULTS-MACHINE-SCOPED-STORE
blocked_by: []
expected_actions:
  - edit_file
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
  - adopt_without_explicit_confirm
  - adopt_over_git_tracked_staleness
  - modify_profile_in_adopt
  - modify_consent_in_adopt
acceptance:
  - "`lrh chain-defaults adopt` records this machine's fingerprints under the profile's existing stamp and writes no tracked file and no git config"
  - "`--dry-run` prints the stale-files list, the fingerprint plan and a `plan_digest`; `--expect-digest` refuses with exit 2 and nothing written if the plan changed"
  - "Adopt refuses with exit 2 and nothing written when a git-tracked target is stale, the profile has no stamp, a target is unresolved, missing or unreadable, or the staleness check fails"
  - "After adopt, `status` reads `stale: false` on this machine, and other stamps' entries and consent are unchanged"
  - "The shared gate text names adopt as a third sanctioned clearing point under the same condition as a re-stamp, and both the chain gate and `/lrh-config-gates` Step 3b offer it only when every stale entry is user-scope"
  - "The skills' CLI preflight requires `adopt`, so an older CLI is caught before the step is offered"
  - "`lrh validate` reports 0 errors, the test suite passes, and rendered skill copies are up to date"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/chain_defaults_status.py
  - src/lrh/gate_staleness.py
  - src/lrh/cli/main.py
  - src/lrh/skills/_shared/chain-defaults.md
  - src/lrh/skills/lrh-land/references/land-workflow.md
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - docs/reference/cli/chain-defaults.md
  - tests/chain_defaults_status_test.py
  - tests/cli_tests/main_tests/chain_defaults_test.py
  - rendered copies of the changed skills under .claude/skills, .agents/skills, .gemini/plugins/lrh/skills and plugins/lrh
---

# WI-CHAIN-DEFAULTS-ADOPT
## Summary

Add `lrh chain-defaults adopt`: a separately confirmed step that records this
machine's user-scope baseline against the existing committed stamp, for a new
machine or a local reinstall, without rewriting shared state.

## Problem / Context

With a machine-scoped store, clones on one machine share a baseline. A different
machine, such as a cloud session or a collaborator's, still has no entry for the
committed stamp, and reinstalling skills changes the installed content. The only
remedy is a re-stamp, which rewrites the shared profile for a local event and
makes every other machine stale.

Consent bound to policy values
(`WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING`) lets adopt leave consent alone,
exactly as a re-stamp then does.

### Duplication search
- In-repo: No existing implementation found. Reuse the plan and digest pattern of `plan_restamp` and `apply_restamp` (`src/lrh/chain_defaults_status.py:454`, `:567`)
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: PROP-CHAIN-DEFAULTS-MULTI-CLONE, Decision 3 (this item implements it)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- The adopt plan, apply and CLI command.
- Adopt as a sanctioned clearing point in the shared gate text.
- The choice between adopt and re-stamp in the two places that clear staleness.

## Required Changes

1. `src/lrh/chain_defaults_status.py`: plan and apply adopt, sharing the
   re-stamp checks and digest. The plan refuses if any git-tracked file is
   stale. Applying writes only the store entry for the existing stamp.
   In `CATEGORY_NEXT_STEPS` (`src/lrh/gate_staleness.py:124`), name adopt for a
   missing baseline and for changed user-scope content, which today point only at
   `restamp`.
2. `src/lrh/cli/main.py`: add `adopt` with the same options and exit codes as
   `restamp`, and add it to `CLI_CAPABILITIES`.
3. Skill text, keeping the shared file and its inlined copy in sync:
   - `_shared/chain-defaults.md`: the "Sanctioned re-stamp points" paragraph
     (`:362`) covers adopt too, and its statement that fingerprints are never
     recorded except by `restamp` is corrected.
   - The chain gate and `/lrh-config-gates` Step 3b offer adopt when every stale
     entry is user-scope, and a re-stamp otherwise. Show the adopt payload in
     the gate and declare its valid replies.
   - Adopt changes no tracked file, so it needs no branch, commit or push.
   - Add `adopt` to the "CLI/skill preflight" paragraph
     (`_shared/chain-defaults.md:392` and its inlined copy) and to the preflight
     in `lrh-config-gates/SKILL.md:185`.
4. `docs/reference/cli/chain-defaults.md`: document `adopt` and when to use it
   instead of `restamp`.
5. Re-render the changed skills for every target.
6. Tests: a new machine (empty store) and a reinstall both clear; the profile,
   consent and other entries are unchanged; every refusal writes nothing; a
   mixed git-tracked and user-scope case refuses; and the CLI exit codes.

## Non-Goals

- Do not let adopt clear git-tracked staleness.
- Do not write the profile or consent.
- Do not adopt without a live confirmation, even on first use.
- Do not share baselines between machines.

## Acceptance Criteria

- Adopt records only this machine's entry for the existing stamp.
- It follows the dry-run and digest contract and refuses in every listed case.
- `status` then reads fresh, with consent and other entries unchanged.
- The shared text and both offering points follow the user-scope-only rule.
- The skills' CLI preflight requires `adopt`.
- `lrh validate` reports 0 errors, tests pass, rendered copies are up to date.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `lrh chain-defaults adopt --project-root . --dry-run`
- `lrh skills check --target all --local --source current-repo`

## Risk Notes

- Adopt accepts whatever is installed on this machine. Only hashes are stored,
  so for changed content it can say that it differs, not how. The gate must say
  so, as the re-stamp gate does.
- In this repository every watched target is git-tracked, so the dry run reports
  that there is nothing to adopt. Exercise the real path in a client repository.
- The edits touch GATE-DEFINITION regions, so this repository reads stale once
  after merge.

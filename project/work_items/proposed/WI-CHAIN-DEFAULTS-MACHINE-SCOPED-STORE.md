---
resolution: null
blocked_reason: null
blocked: false
id: WI-CHAIN-DEFAULTS-MACHINE-SCOPED-STORE
title: "Move installed-target fingerprints to a machine-scoped store with one entry per stamp"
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
  - project/work_items/resolved/WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - weaken_fail_closed_staleness
  - modify_closeout_with_merge
  - commit_fingerprint_file
  - record_fingerprints_without_restamp
acceptance:
  - "The store is `chain-defaults-fingerprints.json` in the directory returned by `xdg_state_path`, holds one entry per stamp keyed by full commit and canonical `confirmed_at`, and keeps the 20 most recently recorded entries"
  - "`check_gate_staleness` uses only the entry for this checkout's profile stamp; a missing store, malformed store or missing entry fails every user-scope target closed"
  - "After a re-stamp in one clone, a second clone on the same machine reads fresh once its profile carries the new stamp, with no action there"
  - "Two checkouts whose profiles carry different stamps can both read fresh at the same time"
  - "The old store in the git common dir is never read, and the first `status` after upgrading reports a missing baseline with a next step"
  - "Overlapping writes never leave a malformed store: each write uses its own temp file"
  - "No test reads or writes the developer's real state directory"
  - "`lrh validate` reports 0 errors, the test suite passes, and rendered skill copies are up to date"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/gate_staleness.py
  - src/lrh/chain_defaults_status.py
  - src/lrh/skills/_shared/chain-defaults.md
  - src/lrh/skills/lrh-land/references/land-workflow.md
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - docs/reference/cli/chain-defaults.md
  - tests/gate_staleness_test.py
  - tests/chain_defaults_status_test.py
  - tests/cli_tests/main_tests/chain_defaults_test.py
  - rendered copies of the changed skills under .claude/skills, .agents/skills, .gemini/plugins/lrh/skills and plugins/lrh
---

# WI-CHAIN-DEFAULTS-MACHINE-SCOPED-STORE
## Summary

Move the user-scope fingerprint store from the clone's git common dir to LRH's
machine state directory, with one entry per stamp, so clones on one machine stop
invalidating each other's baselines.

## Problem / Context

The store is at `<git-common-dir>/lrh/chain-defaults-fingerprints.json` and
holds one stamp (`fingerprint_store_path`, `src/lrh/gate_staleness.py:672`;
`FingerprintStore`, `:693`). A re-stamp in one clone moves the committed stamp,
so every other clone's store mismatches and fails closed, even though all of
them fingerprint the same installed files. This happened in LCATS on 2026-10-27.

### Duplication search
- In-repo: No existing implementation found. Reuse `xdg_state_path` (`src/lrh/meta/paths.py:44`), which already returns the `lrh` state directory
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: Related: WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT (PR #978, filed as blocked) changes what is hashed in the same store
- Proposals: Found: PROP-CHAIN-DEFAULTS-MULTI-CLONE, Decision 2 (this item implements it)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- Relocate the store and key it by stamp.
- Look up only this checkout's stamp, with unchanged fail-closed behaviour.
- Update the text that describes the location.

## Required Changes

1. `src/lrh/gate_staleness.py`:
   - `fingerprint_store_path` returns the state-directory path.
   - The file holds a format version and a map of stamp to fingerprints and
     recording time.
   - Reading returns the entry for a requested stamp. Writing replaces that
     entry, prunes to 20 by recording time, and keeps the atomic replace.
   - Each write uses its own temp file in the same directory. Today every write
     uses one fixed `.tmp` name (`src/lrh/gate_staleness.py:875`), so with a
     shared store one writer could rename another's half-written file into
     place. Remove the temp file if the write fails.
   - An unreadable or unknown-version store is never treated as fresh. A write
     may replace it, since every entry can be recorded again.
   - Keep the reason categories: no entry is a missing baseline, and different
     content is a change. A stamp mismatch can no longer occur, so remove that
     category and its next step if nothing else produces it.
2. `src/lrh/chain_defaults_status.py`: the fingerprint plan compares with the
   entry for the profile's current stamp, so `unchanged`, `changed` and
   `removed` keep their meaning. A stamp with no user-scope targets writes no
   entry.
3. Text that describes the old store. The known places are below; line numbers
   may drift, so also search for `common dir`, `clone-local`,
   `baseline_stamp_mismatch` and `different confirmation stamp`:
   - Location: the comments and docstrings in `src/lrh/gate_staleness.py` (from
     line 77), `_shared/chain-defaults.md:338` and its inlined copy,
     `lrh-config-gates/SKILL.md:243`, and
     `docs/reference/cli/chain-defaults.md:158`.
   - Single stamp and the mismatch category: `_shared/chain-defaults.md:235` and
     `:408` and their inlined copies (`land-workflow.md:677` and `:850`),
     `lrh-config-gates/SKILL.md:108`, and
     `docs/reference/cli/chain-defaults.md:54`, `:102` and `:122`.
   - The empty map: `docs/reference/cli/chain-defaults.md:160` and the docstring
     at `src/lrh/gate_staleness.py:900` say one is written when no user-scope
     targets remain. No entry is written now.
4. Re-render the changed skills for every target.
5. Tests, all with a temporary `XDG_STATE_HOME`: two separate clones share a
   baseline; two stamps coexist; pruning; missing, malformed and
   unknown-version stores; two overlapping writes never leave a malformed
   store; a re-stamp whose profile is never committed stays
   unmatched; and the old store is ignored.

## Non-Goals

- Do not share the store between machines, or commit it.
- Do not migrate the old store. One missing baseline per machine is intended.
- Do not change consent or add adopt.
- Do not change what content is hashed.

## Acceptance Criteria

- The store is in the state directory, keyed by stamp, pruned to 20 entries.
- Only this checkout's stamp is used; anything else fails closed.
- A second clone on the machine reads fresh without its own confirmation.
- Different stamps coexist, and the old store is ignored.
- Overlapping writes never leave a malformed store.
- Tests never touch the real state directory.
- `lrh validate` reports 0 errors, tests pass, rendered copies are up to date.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `lrh chain-defaults status --project-root . --format json`
- `lrh skills check --target all --local --source current-repo`

## Risk Notes

- Sandboxed agents may not be able to write outside the repository. A failed
  write must refuse cleanly, as it does today, and say which path failed.
- With a temp file per write, two clones writing at once cannot corrupt the
  store, but the later write can drop the earlier one's entry. That fails
  closed.
- PR #978's item adds a hashing-scheme marker to the store. Whichever lands
  second should put the marker in each entry.
- Any clone that carries the same stamp trusts this machine's entry. That is
  intended: they run the same installed files.

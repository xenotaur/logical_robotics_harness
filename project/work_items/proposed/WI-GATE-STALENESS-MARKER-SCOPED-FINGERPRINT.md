---
id: WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT
title: "Fingerprint only gate-definition regions for untracked installed skill targets"
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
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
  - project/work_items/resolved/WI-GATE-STALENESS-INSTALLED-TARGET-FINGERPRINT.md
  - project/work_items/resolved/WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - ship_skip_if_opted_in_as_default
acceptance:
  - "For an untracked installed target, an edit outside every GATE-DEFINITION region reads fresh"
  - "An edit inside a region, or a marker change that alters what a region contains, reads stale"
  - "Moving a marked block unchanged, markers included, reads fresh"
  - "Malformed markers read stale, and a file with no markers is compared by whole-file hash"
  - "A store written with the old whole-file scheme reads stale with a reason that says to re-stamp"
  - "Recording and checking use one shared hashing function"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - manual_review
  - lrh_validate
  - test_new_python
artifacts_expected:
  - src/lrh/gate_staleness.py
  - tests/gate_staleness_test.py
---

# Fingerprint only gate-definition regions for untracked installed targets

## Summary

Make the staleness check for untracked (user-scope) installed skills hash
only the `GATE-DEFINITION` regions, so edits that change no gate stop
invalidating `skip_if_opted_in` consent. Priority: low.

## Problem / Context

Git-tracked targets are compared by marker-scoped diff. Untracked targets
(such as `~/.claude/skills/`) are hashed whole: `plan_fingerprints` and
`check_target_staleness` in `src/lrh/gate_staleness.py` both call
`compute_fingerprint` on the full file bytes. In the nine installed watched
files, about 770 of 6,011 lines are inside markers (measured in
`src/lrh/skills/` on 2026-12-18), so most edits to these files cannot change
a gate but still mark consent stale. The error is in the safe direction: it
over-triggers and does not miss. How often this happens in practice has not
been measured.

### Prior Art Check

- Duplication search: no open work item covers this. Reuse the existing
  `extract_marker_ranges`.
- Demand search: the resolution of
  `WI-GATE-STALENESS-INSTALLED-TARGET-FINGERPRINT` says to consider it, and
  `WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS` deferred it.

## Scope

The fingerprint path only: what is hashed, and how old stores are treated.

## Required Changes

1. Add one function that returns the hash input for a file: the marked
   regions in order, marker lines included, using `extract_marker_ranges`.
   The hash covers region contents, boundaries and order, not line
   positions, so lines added elsewhere in the file do not change it.
2. Use it in both `plan_fingerprints` and `check_target_staleness`.
3. Treat malformed markers (and undecodable text) as stale when checking,
   and refuse to record them when re-stamping.
4. Fall back to the whole-file hash when a file has no markers, so it can
   never compare as a constant empty value.
5. Record the hashing scheme in the fingerprint store and treat a store
   without the current scheme as unusable, with a clear reason.
6. Update any skill or reference text that describes whole-file
   fingerprinting, and mirror those edits as usual.

## Non-Goals

- No change to the git-tracked comparison.
- No change to the consent contract or to the restamp confirmation flow.
- No change to where markers are placed.

## Acceptance Criteria

- An edit outside every region reads fresh.
- An edit inside a region, or a marker change that alters what a region
  contains, reads stale.
- Moving a marked block unchanged, markers included, reads fresh.
- Malformed markers read stale; files with no markers use the whole-file
  hash.
- An old-scheme store reads stale and says to re-stamp.
- Recording and checking share one hashing function.
- `lrh validate` reports 0 errors and the test suite passes.

## Validation

- scripts/test
- lrh validate

## Risk Notes

Marker placement becomes load-bearing for untracked installs: an instruction
that changes gate behavior but sits outside the markers could change without
being noticed. The git-tracked path already has this limit. The git-tracked
diff may still flag a moved block that this hash reads as fresh, so the two
checks can differ there. Shipping this causes one re-confirmation for
existing user-scope stores.

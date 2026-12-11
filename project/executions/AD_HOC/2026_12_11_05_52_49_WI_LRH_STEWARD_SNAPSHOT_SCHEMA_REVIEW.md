---
execution_id: 2026_12_11_05_52_49_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_SCHEMA_REVIEW)[2026-12-11T05:48:23+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_05_41_54_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/895
commit: 042c3ad9db47e6a35fbcd8f8ff93362528998f84
created_at: 2026-12-11T05:52:49+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/895
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Second review-response round for PR #895, inside the same `/lrh-land` run.
Source: the PR-mode self-review of head `4bd85caf` (substitute review signal;
recorded at closeout). The maintainer chose to fix all five findings before
merging.

# Result

Fix commit `3c4323a7`, all in `WI-LRH-STEWARD-SNAPSHOT-SCHEMA.md`:

1. Non-blocking, `assigned_by` had no listed values: the schema doc now lists
   `pin`, `work_item`, `workstream`, `pr_author`, `repo`, `sidebar_group`
   (one per assigning rule of Decision 2), and marks every field required or
   optional, including `parked.waits_on`, `parked.trigger`, `done.evidence`
   and `close_log_row`.
2. Non-blocking, Risk Notes contradicted the rules: they now say a dangling
   `thread.id` or `ask.locks[].pr` is an error, and freshness and a missing
   session `prs` entry are warnings, matching Required Changes.
3. Nit: "no stored counts" now reads "no stored dashboard aggregates (per-PR
   `ci` results are stored as observed)".
4. Nit: the depth warning is now on threads validation too; "an unknown or
   duplicate thread id" became "a duplicate thread id".
5. Nit: Risk Notes say #892 and #893 have merged.

Nothing skipped. `rerun_of` points at the first review round of this run.

# Validation

- `scripts/version tools`: ruff 0.15.12, black 26.3.1.
- `scripts/format --check --diff`, `scripts/lint`: pass.
- `scripts/test`: OK.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-SCHEMA`: ready.
- `lrh validate`: 0 errors (1 pre-existing, unrelated warning).

# Follow-up

- Confirm-fixes and a review of the new head, then the merge gate.

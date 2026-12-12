---
execution_id: 2026_12_11_05_20_48_LRH_WORK_DASHBOARD_REVIEW
prompt_id: PROMPT(AD_HOC:LRH_WORK_DASHBOARD_REVIEW)[2026-12-11T05:14:41+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_05_05_57_LRH_WORK_DASHBOARD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/893
commit: 5a9df85528226075af1e0640b8d32465713e71bc
created_at: 2026-12-11T05:20:48+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/893
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Review response for PR #893 (`PROP-LRH-WORK-DASHBOARD`), run inside `/lrh-land`.
Two Copilot findings on `00_proposal.md`, both medium, non-blocking, valid.

# Result

- **Line 164, stored counts vs. CI counts** (Copilot): fixed. The "not
  stored" rule now covers only dashboard aggregates (status counts per
  thread, the number of sessions waiting on the maintainer). Per-PR CI
  results are named as `ci: {passed, total}`, an observed fact that is
  stored.
- **Line 166, enum additions without a version bump** (Copilot): fixed.
  Adding a value to a fixed vocabulary (listed by name), or renaming or
  removing a field, increments `schema_version`. Adding an optional field
  does not. A validator for one version therefore rejects the next instead
  of misreading it, which matches `WI-LRH-STEWARD-SNAPSHOT-SCHEMA` (PR #895).
- Nothing was skipped. Fix commit: `ab5b6bf2`.

# Validation

- `scripts/format --check --diff`: 311 files unchanged.
- `scripts/lint`: ruff and black pass.
- `scripts/test`: 2483 tests OK (254 s).
- `lrh validate`: 0 errors (1 pre-existing, unrelated warning).

# Follow-up

- `/lrh-confirm-fixes` (inline in `/lrh-land`) resolves the two threads
  against the new head.

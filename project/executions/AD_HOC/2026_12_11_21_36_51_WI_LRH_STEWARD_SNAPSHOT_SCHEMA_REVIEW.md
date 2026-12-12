---
execution_id: 2026_12_11_21_36_51_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_SCHEMA_REVIEW)[2026-12-11T21:32:03+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/900
commit: c2db30c197882009d3bea4e6557cf75ed1210249
created_at: 2026-12-11T21:36:51+00:00
agent: claude_app
instruction_source: lrh request review_response https://github.com/xenotaur/logical_robotics_harness/pull/900
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Review-response round for PR #900 (`WI-LRH-STEWARD-SNAPSHOT-SCHEMA`
implementation), inside `/lrh-land`. Six threads (three from Codex, three
from Copilot) on head `ac450015`, reducing to four distinct findings. The
maintainer approved fixing all four.

# Result

All four were present, valid and feasible; fixed in commit `c24388d2`:

1. `thread: {}` validated clean, because absent `id`/`assigned_by` read as
   null (threads `PRRT_kwDOR7l1D87DGR_3`, `PRRT_kwDOR7l1D87DGa4R`). Both keys
   must now be present, even when null (`missing_field`).
2. Optional containers were not type-checked: `work_remains: []` and non-list
   `work_items`, `inbox`, `hard_stops`, `review_flags` passed (threads
   `PRRT_kwDOR7l1D87DGR_-`, `PRRT_kwDOR7l1D87DGa3-`). Now `wrong_type`.
3. `load_threads` let PyYAML's `ValueError` (e.g. `metadata: 2026-99-99`)
   escape as a traceback (thread `PRRT_kwDOR7l1D87DGSAE`). Now a
   `LoadError`, so the CLI exits 2.
4. `parked` and `done` were only checked when the lifecycle required them,
   and `parked.fired: "false"` passed (thread `PRRT_kwDOR7l1D87DGa4g`). The
   objects are now validated whenever present, and `fired` must be a boolean.

Regression tests added for each (61 steward tests, was 56); the schema doc's
`wrong_type`, `lifecycle_detail` and `parked.fired` rows updated.

Friction: `lrh prompt check-execution --slug wi-lrh-steward-snapshot-schema-review`
reported BLOCKING on PR #895's landed `_REVIEW` records (same slug, a
different PR that only created the work item). The maintainer had explicitly
approved this round, and nothing is duplicated, so the round continued
without `rerun_of` (it is not a rerun of #895's work).

# Validation

- `scripts/version tools`: ruff 0.15.12, black 26.3.1.
- `scripts/format --check --diff`: pass. `scripts/lint`: pass.
- `scripts/test`: 2593 tests OK.
- `lrh validate`: 0 errors, 1 pre-existing warning.

# Follow-up

- Threads are resolved by the confirm-fixes pass, not here.

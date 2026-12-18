---
execution_id: 2026_12_17_03_22_51_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_REFRESH
prompt_id: PROMPT(AD_HOC:WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_REFRESH)[2026-12-17T03:22:47+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/960
commit: fff41033114e1677bb03e09f3f63130ed809160b
created_at: 2026-12-17T03:22:51+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Refreshed the planning artifact WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION, which had
fallen behind the tree since it was filed.

# Result

- Removed `setup_test.py`, which no longer exists, and classified 17 unlisted
  test files: 13 move and 4 stay. The totals are now 23 and 10.
- Listed the files whose `parents[N]` expressions need updating, including
  `parents[1]` in `steward_test.py`.
- Corrected the test discovery risk note and added a test count criterion.
- Set `depends_on` and noted two open PRs that touch `tests/cli_tests/`.

No test files were moved. The work item stays `proposed`.

# Validation

- `lrh validate` - 0 errors
- `lrh work-items readiness` - `prompt_ready: yes`
- The listed names match `tests/cli_tests/*_test.py` exactly.
- The migration itself was not tried.

# Follow-up

- Implement the migration after this PR lands.

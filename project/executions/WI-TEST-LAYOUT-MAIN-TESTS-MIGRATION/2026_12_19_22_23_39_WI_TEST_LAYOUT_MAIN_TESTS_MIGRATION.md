---
execution_id: 2026_12_19_22_23_39_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION
prompt_id: PROMPT(WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION:WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION)[2026-12-18T22:00:45+00:00]
work_item: WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/980
commit: e03ad68670bfe2315cc943532485182db9d221d7
created_at: 2026-12-19T22:23:39+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Moved the 23 per-subcommand test files from `tests/cli_tests/` into
`tests/cli_tests/main_tests/`, per WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION.

# Result

- 23 files moved with `git mv`; the 10 listed files stay at `tests/cli_tests/`.
- Path depth updated on 24 `parents[2]` lines in 18 files, and on the
  `parents[1]` fixtures path in `steward_test.py`. No other test content
  changed.
- Old-path references updated in four open work items and the adopted
  `lrh-skills-target-aware-install` proposal.
- `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` was left naming
  `tests/cli_tests/backlog_test.py`, because open PR #973 implements it there.
  This departs from the work item's list of known references.
- A cold-context subagent reviewed commit `d1f46e9a` before the first push and
  found nothing blocking.

# Validation

- `scripts/test` - 3056 tests OK before the move, 3056 OK after
- `tests/cli_tests/` discovery - 624 tests OK before and after
- `scripts/lint`, `scripts/format --check --diff` - clean
- `lrh validate` - 0 errors

# Follow-up

- Classify and, if needed, move `backlog_test.py` (PR #973) and
  `branches_test.py` (PR #700) once those PRs land.

---
execution_id: 2026_12_16_22_28_15_WI_TEST_LAYOUT_SUBDIRECTORY_CONVENTION
prompt_id: PROMPT(WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION:WI_TEST_LAYOUT_SUBDIRECTORY_CONVENTION)[2026-12-16T18:26:56+00:00]
work_item: WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/958
commit: e1aa6aa5e6ee08042dde510499cac72a7bb776f1
agent: claude_app
instruction_source: project/work_items/proposed/WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
created_at: 2026-12-16T22:28:15+00:00
---

# Summary

Implemented WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION: documented the
`<module>_tests/` test layout and moved `survey_test.py` as its first example.

# Result

- `STYLE.md` § Test Tree Layout documents
  `tests/<package>_tests/<module>_tests/<feature>_test.py`.
- Added an empty `tests/cli_tests/main_tests/__init__.py`.
- Moved `tests/cli_tests/survey_test.py` to `tests/cli_tests/main_tests/`,
  changing only `parents[2]` to `parents[3]`.
- Corrected the work item, with user approval at the chain gate: its "identical
  content" criterion would have broken the repo-root lookup. Also corrected its
  Risk Note about a missing `__init__.py`, found in self-review.

Prior-art check (absent from the work item, so run here): no duplicate
implementation found, and no open PR touched these files.

The work began in the shared main checkout, where creating this branch moved
the checkout off a branch another session had just created. The work was moved
to its own worktree before the first commit.

# Validation

- Black 26.3.1, Ruff 0.15.12, Python 3.11.15
- `scripts/format --check --diff` - 345 files unchanged
- `scripts/lint` - all checks passed
- `scripts/test` - 3007 tests, OK, at `ba6f1100`. Later commits change only
  Markdown under `project/`.
- An earlier full run in the shared checkout had 5 failures, all caused by
  another session's uncommitted `lrh-work-audit` skill files.
- `lrh validate` - 0 errors, 1 warning in an unrelated work item

# Follow-up

- `WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION` covers the remaining files. Its file
  list predates many current tests and needs refreshing first.

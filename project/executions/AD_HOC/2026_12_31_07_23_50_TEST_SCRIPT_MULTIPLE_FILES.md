---
execution_id: 2026_12_31_07_23_50_TEST_SCRIPT_MULTIPLE_FILES
prompt_id: PROMPT(AD_HOC:TEST_SCRIPT_MULTIPLE_FILES)[2026-12-31T07:14:36+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1034
commit: cafc97845cf8f24d9361f9fc14922631ed7d668a
created_at: 2026-12-31T07:23:50+00:00
agent: claude_app
instruction_source: 'ad-hoc: make scripts/test run every file argument'
session_transcript: claude-app:392e3345-8637-491d-a2db-bd1fb334c86e
---

# Summary

Make `scripts/test` run every file argument instead of only the first, and never silently ignore an argument.

# Result

`scripts/test` builds one unittest command from all its arguments and uses it for normal and `--log` runs. Several files and module names run together, and unittest flags work in any position. Several directories, a directory with other targets, or `-k` without a value exit 2 before any test runs. Added `tests/scripts_tests/test_script_arguments_test.py` (21 tests) and updated `scripts/README.md`.

Prior-art check: no duplicate found. The proposed `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` also edits `scripts/test`, but for version checks.

# Validation

- `scripts/version tools`, `scripts/format --check --diff`, `scripts/lint`: pass (Python 3.11.8, dedicated conda environment)
- Full suite as four parallel `scripts/test` calls: 3,429 tests pass, equal to the discovery total
- `lrh validate`: 0 errors
- Against the old script, 12 of the first 18 new tests fail; the other 6 cover preserved behavior

# Follow-up

None.

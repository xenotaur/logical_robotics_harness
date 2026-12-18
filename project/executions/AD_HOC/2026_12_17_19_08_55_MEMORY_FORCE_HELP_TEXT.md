---
execution_id: 2026_12_17_19_08_55_MEMORY_FORCE_HELP_TEXT
prompt_id: PROMPT(AD_HOC:MEMORY_FORCE_HELP_TEXT)[2026-12-17T18:50:00+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/967
commit: 1697eae9e63cb739cfe6c3cc7f8281ae70f82958
created_at: 2026-12-17T19:08:55+00:00
agent: claude_app
instruction_source: src/lrh/memory_workflow.py
session_transcript: claude-app:3bfe1290-c27a-4ffe-82f5-e718adbd8319
---

# Summary

Reword the `--force` help for `lrh memory import` and `transfer` so it states the
byte-identical exception, and resolve the stale thread on PR #644.

# Result

Opened PR #967. One shared constant now carries the help text for both commands,
and the two existing help tests assert the new wording. The #644 thread, already
fixed by #653, was resolved. Asked for and approved before any change.

# Validation

- Help tests fail on the old source and pass on the new one.
- `scripts/format --check` and `scripts/lint` clean; `lrh validate` 0 errors,
  1 unrelated warning.
- `scripts/test`: 3044 tests OK, started before one blank-line formatting fix;
  `tests.cli_tests.memory_test` (25 tests) re-run after it.

# Follow-up

- None.

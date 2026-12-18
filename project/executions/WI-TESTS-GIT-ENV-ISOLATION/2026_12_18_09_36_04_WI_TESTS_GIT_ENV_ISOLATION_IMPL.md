---
execution_id: 2026_12_18_09_36_04_WI_TESTS_GIT_ENV_ISOLATION_IMPL
prompt_id: PROMPT(WI-TESTS-GIT-ENV-ISOLATION:WI_TESTS_GIT_ENV_ISOLATION_IMPL)[2026-12-18T09:35:58+00:00]
work_item: WI-TESTS-GIT-ENV-ISOLATION
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/971
commit:
created_at: 2026-12-18T09:36:04+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-TESTS-GIT-ENV-ISOLATION.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Implemented `WI-TESTS-GIT-ENV-ISOLATION`: inherited `GIT_*` variables no longer reach git during test runs.

# Result

https://github.com/xenotaur/logical_robotics_harness/pull/971. Reproduced first: 15 of the 19 git-invoking test files modified a decoy repository.
After the change, `scripts/test`, `smoke` and `coverage` changed nothing in the decoy.

# Validation

`scripts/test` 3053 tests OK; format and lint pass; `lrh validate` 0 errors. `scripts/smoke`
has two errors that also occur on unmodified `main`.

# Follow-up

- Direct `unittest discover` on a subdirectory, or running a test file by path, is not
  necessarily isolated.
- `apps/desktop/scripts/run test`, run directly, does not unset `GIT_*`; not investigated.
- Removing every `GIT_*` also drops caller settings such as `GIT_CONFIG_GLOBAL`.
- Two install smoke tests error on unmodified `main`.

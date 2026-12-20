---
execution_id: 2026_12_18_09_36_05_WI_TESTS_GIT_ENV_ISOLATION_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_TESTS_GIT_ENV_ISOLATION_IMPL_SELFREVIEW)[2026-12-18T09:36:04+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_09_36_04_WI_TESTS_GIT_ENV_ISOLATION_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/971
commit: 098c3f79d757faf2fb1452d90b646bc0c6eb6b97
created_at: 2026-12-18T09:36:05+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-TESTS-GIT-ENV-ISOLATION.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Diff-mode self-review of `WI-TESTS-GIT-ENV-ISOLATION` before the first push, by a cold subagent.

# Result

No blocking findings. Fixed: the guardrail injected only `GIT_DIR` and `GIT_WORK_TREE`, so
narrowed isolation would have passed. The subagent's own mutation and bash 3.2 checks were
denied permission; the mutation check was run separately and the guardrail failed for each
of the four removals.

# Validation

Guardrail tests pass.

# Follow-up

- Direct `unittest discover` on a subdirectory, or running a test file by path, is not
  necessarily isolated.
- `apps/desktop/scripts/run test`, run directly, does not unset `GIT_*`; not investigated.
- Removing every `GIT_*` also drops caller settings such as `GIT_CONFIG_GLOBAL`.
- Two install smoke tests error on unmodified `main`.

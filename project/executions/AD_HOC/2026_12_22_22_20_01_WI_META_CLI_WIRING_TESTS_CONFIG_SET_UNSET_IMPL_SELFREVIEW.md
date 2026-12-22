---
execution_id: 2026_12_22_22_20_01_WI_META_CLI_WIRING_TESTS_CONFIG_SET_UNSET_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_META_CLI_WIRING_TESTS_CONFIG_SET_UNSET_IMPL_SELFREVIEW)[2026-12-22T22:19:38+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_22_21_10_06_WI_META_CLI_WIRING_TESTS_CONFIG_SET_UNSET
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1007
commit: f8a3e662179dde123e1ce25d30c9d29435ea9cb6
created_at: 2026-12-22T22:20:01+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/1007
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Cold-context subagent review of the local branch before its first push,
recorded at closeout. Reviewed commit `6bd334d2`.

# Result

One blocking finding, fixed in commit `9ac590b3` before the push: the new
tests could read and write a developer's real workspace when `LRH_WORKSPACE`
or `LRH_CONFIG` is set, because both take precedence over working-directory
discovery in `src/lrh/meta/workspace.py`. The fix strips `LRH_CONFIG`,
`LRH_WORKSPACE` and `LRH_PROFILE` in both `_run_lrh` helpers, resolves the
workspace in-process with `environ={}`, and asserts that the record path the
CLI reports is under the temporary root.

Non-blocking notes, not changed:

1. The older in-process tests in `TestMetaConfig` and `TestMetaSetUnset` have
   the same exposure to `LRH_WORKSPACE` and `LRH_CONFIG`.
2. `test_config_get_prints_default_value` alone cannot tell a wired `get` from
   a constant; the `set` test covers that.
3. The `_run_lrh` helpers depend on running from the repository root, as the
   existing helpers do.
4. Two error-path tests were written where the work item asked for one.
5. `--project-dir` and `--short-name` for `lrh meta set` have no CLI test.

# Validation

Run by the reviewer: the two changed test files, and a read of the workspace
resolution order in `src/lrh/meta/workspace.py`.

# Follow-up

- Note 1 is a candidate work item; it is not filed.

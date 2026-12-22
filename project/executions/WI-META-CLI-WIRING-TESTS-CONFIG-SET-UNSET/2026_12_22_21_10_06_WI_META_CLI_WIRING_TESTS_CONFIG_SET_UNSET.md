---
execution_id: 2026_12_22_21_10_06_WI_META_CLI_WIRING_TESTS_CONFIG_SET_UNSET
prompt_id: PROMPT(WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET:WI_META_CLI_WIRING_TESTS_CONFIG_SET_UNSET)[2026-12-22T20:49:05+00:00]
work_item: WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1007
commit: f8a3e662179dde123e1ce25d30c9d29435ea9cb6
created_at: 2026-12-22T21:10:06+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Added CLI wiring tests for `lrh meta config`, `lrh meta unset` and a
successful `lrh meta set`, implementing
WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET.

# Result

- `tests/meta_tests/config_test.py`: new `TestMetaConfigCli` with six
  subprocess tests (`list`, `get`, `set`, `unset`, an unknown key, an invalid
  boolean).
- `tests/meta_tests/set_unset_test.py`: two tests in `TestMetaSetUnsetCli`,
  and the existing `_run_lrh` helper now strips `LRH_CONFIG`, `LRH_WORKSPACE`
  and `LRH_PROFILE`.
- All eight new tests pass; none exposed a defect in the CLI.
- The work item asked for one error-path test; two were written.
- No file under `src/` changed and no test file was moved.

# Validation

- `scripts/test` - 3300 tests OK, run before the isolation commit; the two
  changed files were re-run after it (21 tests OK)
- `scripts/lint` and `scripts/format --check --diff` - clean
- `lrh validate` - 0 errors, 1 unrelated warning
- With `LRH_WORKSPACE` pointing at a decoy workspace, the nine CLI tests
  passed and the decoy's files were unchanged.
- A cold-context subagent reviewed commit `6bd334d2` before the first push.
  Its one blocking finding, that the tests could write to a workspace named
  by `LRH_WORKSPACE` or `LRH_CONFIG`, is fixed in the following commit.

# Follow-up

- The older in-process tests in these two files (`TestMetaConfig`,
  `TestMetaSetUnset`) resolve the workspace without an empty `environ` and
  have the same exposure. Not changed here.

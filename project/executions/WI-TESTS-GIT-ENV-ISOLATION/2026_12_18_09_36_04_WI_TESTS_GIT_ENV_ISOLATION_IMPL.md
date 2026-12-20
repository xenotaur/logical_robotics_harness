---
execution_id: 2026_12_18_09_36_04_WI_TESTS_GIT_ENV_ISOLATION_IMPL
prompt_id: PROMPT(WI-TESTS-GIT-ENV-ISOLATION:WI_TESTS_GIT_ENV_ISOLATION_IMPL)[2026-12-18T09:35:58+00:00]
work_item: WI-TESTS-GIT-ENV-ISOLATION
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/971
commit: 098c3f79d757faf2fb1452d90b646bc0c6eb6b97
created_at: 2026-12-18T09:36:04+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-TESTS-GIT-ENV-ISOLATION.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Implemented `WI-TESTS-GIT-ENV-ISOLATION`: inherited `GIT_*` variables no longer reach git during test runs.

# Result

https://github.com/xenotaur/logical_robotics_harness/pull/971. Reproduced first: 17 of the 21 test files that mention `git` modified a decoy repository.
After the change, `scripts/test`, `smoke` and `coverage` changed nothing in the decoy.

Per file on `main`, each run alone with `GIT_DIR` on a fresh decoy (every file under `tests/` that contains a `"git"` literal):

Modified the decoy (17):
- `tests/assist_tests/prompt_workflow_memory_test.py`
- `tests/chain_defaults_status_test.py`
- `tests/cli_tests/chain_defaults_test.py`
- `tests/cli_tests/memory_test.py`
- `tests/cli_tests/steward_test.py`
- `tests/gate_staleness_test.py`
- `tests/packaging_tests/skills_execute_blocked_stop_test.py`
- `tests/packaging_tests/skills_execute_prereq_stop_test.py`
- `tests/pii_tests/enumerate_test.py`
- `tests/pii_tests/layer2_test.py`
- `tests/pii_tests/output_test.py`
- `tests/pii_tests/scan_test.py`
- `tests/smoke/planning_id_check_smoke.py`
- `tests/smoke/prompt_workflow_slug_cross_pr_smoke.py`
- `tests/smoke/secrets_purge_smoke.py`
- `tests/smoke/steward_evidence_smoke.py`
- `tests/steward_evidence_test.py`

Left it untouched (4):
- `tests/cli_tests/sessions_test.py`
- `tests/dev_tests/versioning_test.py`
- `tests/guardrails_tests/test_framework_guardrails_test.py`
- `tests/secrets_tests/purge_test.py`

An earlier version of this record said 15 of 19: the search pattern missed calls split
over several lines. The PR's review found it.

# Validation

`scripts/test` 3053 tests OK; format and lint pass; `lrh validate` 0 errors. `scripts/smoke`
has two errors that also occur on unmodified `main`.

# Follow-up

- Direct `unittest discover` on a subdirectory, or running a test file by path, is not
  necessarily isolated.
- `apps/desktop/scripts/run test`, run directly, does not unset `GIT_*`; not investigated.
- Removing every `GIT_*` also drops caller settings such as `GIT_CONFIG_GLOBAL`.
- Two install smoke tests error on unmodified `main`.

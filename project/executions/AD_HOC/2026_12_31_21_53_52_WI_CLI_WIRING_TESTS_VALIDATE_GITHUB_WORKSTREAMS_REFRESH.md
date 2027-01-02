---
execution_id: 2026_12_31_21_53_52_WI_CLI_WIRING_TESTS_VALIDATE_GITHUB_WORKSTREAMS_REFRESH
prompt_id: PROMPT(AD_HOC:WI_CLI_WIRING_TESTS_VALIDATE_GITHUB_WORKSTREAMS_REFRESH)[2026-12-31T21:53:10+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1043
commit: d65842b6e34ba9a47f0f6136220aee2f31df88a5
created_at: 2026-12-31T21:53:52+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Refreshed `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`, filed in June,
against the current CLI. Planning change only; the work item stays `proposed`.

# Result

- `lrh workstreams organize` flags corrected to `--project-root`, `--dry-run`,
  `--check` and `--apply`; `--check` exit codes and the `--dry-run` with
  `--apply` conflict added to the required tests.
- `--work-items` described as a boolean switch.
- The claim that `lrh validate` has no CLI test narrowed: one test in
  `tests/cli_tests/serve_test.py` covers exit code 1 with `--project-dir`.
- The conditional `__init__.py` note replaced; non-goals updated.
- Frontmatter `acceptance` and the body's Acceptance Criteria changed together.

# Validation

- `lrh validate`: 0 errors. `lrh work-items readiness`: `prompt_ready: yes`.
- CLI behavior checked by running it in an empty temporary directory:
  `lrh workstreams` with no subcommand exits 2, `--dry-run --apply` exits 2,
  `lrh workstreams organize` exits 0.
- The slug idempotence check timed out on the network before the branch was
  pushed; it was retried after the PR was opened and found no prior record.

# Follow-up

- Run the work item.

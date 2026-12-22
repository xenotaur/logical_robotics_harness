---
resolution: null
blocked_reason: null
blocked: false
id: WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET
title: Add CLI wiring tests for lrh meta config, lrh meta unset and a successful lrh meta set
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/audits/meta-tests-layout-audit.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - move_any_test_files
  - edit_style_md
  - change_cli_behavior
acceptance:
  - "A TestMetaConfigCli class in tests/meta_tests/config_test.py runs python -m lrh.cli.main meta config for each of list, get, set and unset and asserts the exit code and the printed value"
  - "One test covers the lrh meta config error path: an invalid key or value exits 1 and prints a line starting with error:"
  - "TestMetaSetUnsetCli gains a test that a successful lrh meta set updates the project record, and a test that lrh meta unset --local-repo-path clears it"
  - "The new tests use the directory's existing _run_lrh subprocess pattern and a temporary workspace"
  - "scripts/test, scripts/lint, scripts/format --check and lrh validate pass; the test count rises and no existing test is removed"
required_evidence:
  - unit_tests
  - lrh_validate
artifacts_expected:
  - tests/meta_tests/config_test.py
  - tests/meta_tests/set_unset_test.py
---

## Summary

Add tests that invoke `lrh meta config`, `lrh meta unset` and a successful
`lrh meta set` through the CLI. The library functions behind these commands
are tested; the argument parsing and dispatch in `src/lrh/cli/main.py` are
not.

## Problem / Context

The audit in `project/design/audits/meta-tests-layout-audit.md` (PR #986)
traced which `lrh meta` subcommands are invoked through the CLI by any test:

- `lrh meta config` (`list`, `get`, `set`, `unset`): none.
  `tests/meta_tests/config_test.py` calls `workspace.get_meta_config_value`,
  `set_meta_config_value`, `unset_meta_config_value` and `read_meta_config`
  directly.
- `lrh meta unset`: none. `tests/meta_tests/set_unset_test.py` tests
  `workspace.unset_project_fields_in_workspace` directly.
- `lrh meta set`: one test, `test_set_rejects_unknown_args`, which reaches the
  dispatch branch only to be rejected at its first step. No test dispatches a
  successful `set`.

A broken argument name, a wrong `dest`, or a mis-wired handler in these
branches would pass the current suite.

Prior-art check:

- Duplication: none. No test under `tests/` invokes these commands through
  the CLI, and no open work item covers them.
- Demand: the audit above. `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`
  covers a different set of commands and explicitly excludes `meta_tests/`.

## Scope

- `lrh meta config list`, `get`, `set` and `unset` through the CLI
- One error path for `lrh meta config`
- A successful `lrh meta set` and a successful `lrh meta unset` through the CLI

## Required Changes

1. In `tests/meta_tests/config_test.py`, add a `TestMetaConfigCli` class with
   a `_run_lrh` helper matching the one in the other files in this directory
   (`subprocess.run([sys.executable, "-m", "lrh.cli.main", *args])` with a
   temporary workspace as `cwd` and an isolated environment).
2. In that class, cover each `lrh meta config` subcommand:
   - `list` prints `key=value` lines and exits 0
   - `get` prints `false` by default and exits 0
   - `set` prints the new value, exits 0, and a following `get` reflects it
   - `unset` prints `false`, exits 0, and a following `get` reflects it
3. Add one error-path test: an invalid key or an invalid boolean value exits 1
   and prints a line starting with `error:`.
4. In `tests/meta_tests/set_unset_test.py`, add to `TestMetaSetUnsetCli`:
   - a test that `lrh meta set <project> --display-name <name>` exits 0 and
     the stored project record carries the new value
   - a test that `lrh meta unset <project> --local-repo-path` exits 0 and the
     stored value is cleared

## Non-Goals

- Do not move or rename any test file. The audit recommended leaving
  `tests/meta_tests/` in place.
- Do not change `src/lrh/cli/main.py` or `src/lrh/meta/workspace.py`. If a new
  test exposes a real defect, report it and file it; do not fix it here.
- Do not add tests for `validate`, `github` or `workstreams`; that is
  `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`.
- Do not edit `STYLE.md`; that is `WI-STYLE-META-TESTS-GROUPING-NOTE`.

## Acceptance Criteria

- A `TestMetaConfigCli` class in `tests/meta_tests/config_test.py` runs
  `python -m lrh.cli.main meta config` for each of `list`, `get`, `set` and
  `unset` and asserts the exit code and the printed value.
- One test covers the `lrh meta config` error path: an invalid key or value
  exits 1 and prints a line starting with `error:`.
- `TestMetaSetUnsetCli` gains a test that a successful `lrh meta set` updates
  the project record, and a test that `lrh meta unset --local-repo-path`
  clears it.
- The new tests use the directory's existing `_run_lrh` subprocess pattern and
  a temporary workspace.
- `scripts/test`, `scripts/lint`, `scripts/format --check` and `lrh validate`
  pass; the test count rises and no existing test is removed.

## Validation

- `scripts/test`
- `scripts/lint`
- `scripts/format --check --diff`
- `lrh validate`

## Dependencies / Order

None. Independent of `WI-STYLE-META-TESTS-GROUPING-NOTE` and of
`WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`; they can land in any order.

## Risk Notes

- Subprocess tests are slower than in-process ones. Keep the count small: one
  test per subcommand plus one error path.
- The tests must not read or write the developer's real workspace or config.
  Follow the environment isolation the existing `_run_lrh` helpers use.
- A new test may fail because the command is actually broken. That is a
  finding to report, not a reason to weaken the assertion.

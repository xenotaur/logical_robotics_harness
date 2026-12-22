---
resolution: 'Added CLI wiring tests for lrh meta config, lrh meta unset and a successful lrh meta set in PR #1007 (commit f8a3e662)'
blocked_reason: null
blocked: false
id: WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET
title: Add CLI wiring tests for lrh meta config, lrh meta unset and a successful lrh meta set
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/audits/2026-12-20-meta-tests-layout-audit.md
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
  - "TestMetaSetUnsetCli gains a test that a successful lrh meta set updates the project record, and a test that lrh meta unset --local-repo-path removes a checkout binding that the test first created"
  - "The new tests use the _run_lrh subprocess helper already in set_unset_test.py and a temporary workspace passed as cwd"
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

The audit in `project/audits/2026-12-20-meta-tests-layout-audit.md` (PR #986)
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
   a `_run_lrh` helper matching the one in `set_unset_test.py`
   (`subprocess.run([sys.executable, "-m", "lrh.cli.main", *args])` with a
   temporary workspace as `cwd` and `src` prepended to `PYTHONPATH`). Build
   the workspace with `workspace.init_workspace(root, ...)` so it resolves
   under the temporary root.
2. In that class, cover each `lrh meta config` subcommand. The one supported
   key is `trusted-persistent-local-state`; `get`, `set` and `unset` take that
   hyphenated form, while `list` prints the underscore form:
   - `list` prints `trusted_persistent_local_state=false` and exits 0
   - `get` prints `false` by default and exits 0
   - `set` prints the new value, exits 0, and a following `get` reflects it
   - `unset` prints `false`, exits 0, and a following `get` reflects it
3. Add one error-path test: an invalid key or an invalid boolean value exits 1
   and prints a line starting with `error:` on stdout (not stderr).
4. In `tests/meta_tests/set_unset_test.py`, add to `TestMetaSetUnsetCli`:
   - a test that `lrh meta set <project> --display-name <name>` exits 0 and
     the stored project record carries the new value
   - a test that first runs `lrh meta set <project> --local-repo-path <repo>`,
     then `lrh meta unset <project> --local-repo-path`, and asserts exit 0 and
     the line `Updated checkout binding in ...`. Without the prior `set`,
     `unset` prints `No checkout binding found to unset.` and still exits 0,
     so the test would pass without exercising anything. `unset` removes the
     checkout binding in the workspace's local state; it does not change the
     project record.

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
  removes a checkout binding that the test first created.
- The new tests use the `_run_lrh` subprocess helper already in
  `set_unset_test.py` and a temporary workspace passed as `cwd`.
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
  The `_run_lrh` helper in `set_unset_test.py` copies the caller's
  environment; `where_test.py` shows the stricter pattern, which overrides
  `XDG_CONFIG_HOME`, `XDG_STATE_HOME` and `XDG_CACHE_HOME`. Use the stricter
  one if a test would otherwise touch a path outside the temporary root.
- A new test may fail because the command is actually broken. That is a
  finding to report, not a reason to weaken the assertion.

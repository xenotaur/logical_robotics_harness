---
id: "WI-CI-NEWER-PYTHON-TESTS"
title: "Run the test suite on Python 3.14 in CI and fix the failures there"
type: "deliverable"
status: "resolved"
blocked: false
blocked_reason: null
resolution: "Implemented and merged in PR #1018: CI runs the test suite on Python 3.14, lrh serve reports symlink loops the same way on 3.11 and 3.14, and snapshot JSON nested more than 200 levels deep is rejected with a clean error."
owner: "anthony"
contributors:
- "anthony"
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
- "docs/reference/cli/serve.md"
depends_on: []
blocked_by: []
expected_actions:
- "edit_file"
- "run_tests"
- "create_pr"
forbidden_actions:
- "force_push"
- "delete_branch"
- "merge_pr"
- "publish_package"
- "deploy_remote_service"
acceptance:
- "A separate Python 3.14 job in .github/workflows/tests.yml runs scripts/test and passes; the existing 3.11 tests job keeps its name and steps."
- "On Python 3.11 and 3.14, the no_project_directory message for a looping <repo>/project symlink with project_dir unset says 'a symlink that cannot be resolved'."
- "A 3.11 test that simulates a non-raising Path.resolve covers the loop classification."
- "On Python 3.11 and 3.14, load_snapshot raises LoadError for JSON nested 100,000 levels deep, both as the whole file and inside an object field, so lrh steward snapshot validate reports a clean error instead of a traceback."
- "docs/reference/cli/serve.md names the nested unreadable directory and other OS errors under project_path_unreadable."
required_evidence:
- "test_output"
- "lrh_validate"
artifacts_expected:
- ".github/workflows/tests.yml"
- "src/lrh/serve.py"
- "src/lrh/steward_snapshot.py"
- "tests/cli_tests/serve_test.py"
- "tests/steward_snapshot_test.py"
- "docs/reference/cli/serve.md"
---

## Summary

Add a Python 3.14 test job to CI, fix the two tests that fail there and the
`lrh steward snapshot validate` crash behind one of them, and clear two small
`lrh serve` nits left over from PR #964.

## Problem / Context

`pyproject.toml` declares `requires-python = ">=3.11"`, but every workflow
that pins a Python version pins 3.11. Newer Pythons changed path behavior.
`Path.resolve()` stopped raising on a symlink loop in 3.13. On 3.14,
`is_dir()` returns False on permission errors, where 3.13.0 still raises.
That hid two defects during PR #964, both found by reviewers rather than CI.

A full run on Python 3.14.6 (macOS, `main` at `e32e6141`) had 2 failures in
3056 tests:

1. `test_project_routes_offer_only_fixes_that_work_around_a_project_file`
   (`looping`). `_symlink_target_state` in `src/lrh/serve.py` returns
   "unresolvable" only when `resolve()` raises, so the page says "a symlink"
   instead of "a symlink that cannot be resolved".
2. `test_unparsable_json_values_are_load_errors` (`deep.json`).
   `json.loads` on 3.14 parses the 100,000-deep list instead of raising
   `RecursionError`, so `load_snapshot` does not raise `LoadError`.

The second failure is a product bug as well as a test failure. When the same
nesting sits inside an object, as in `{"schema": [[[...]]]}`,
`lrh steward snapshot validate` on 3.14 ends in an uncaught `RecursionError`:
`validate_snapshot` formats the value with `repr()` in its error message. On
3.11 the same file gives a clean "is not valid JSON" error and exit 2.

### Duplication search
- In-repo: No existing implementation found
- Sibling repos: Not searched
- External libraries: None needed (`actions/setup-python` is already used)
- Recommendation: Proceed

### Demand search
- Work items: None found. Related: WI-SCRIPTS-PYTHON-INTERPRETER-UNIFY
  (open PR #882) changes how scripts choose an interpreter, not CI versions.
- Proposals: None found
- Backlog: No matching entries
- Recommendation: No action

## Scope

- Test Python 3.14 in CI alongside 3.11.
- Fix the two known 3.14 test failures, including the snapshot crash.
- Fix the docs and docstring nits recorded in PR #964's closeout note.

## Required Changes

1. `.github/workflows/tests.yml`: add a separate Python 3.14 job that
   installs the dev dependencies and runs `scripts/test`. Leave the `tests`
   job as it is.
2. `src/lrh/serve.py`: make `_symlink_target_state` detect a loop without
   relying on `resolve()` raising, for example by checking `os.stat()` for
   `ELOOP`. Dangling links must keep their current result.
3. `tests/cli_tests/serve_test.py`: cover that on 3.11 by patching
   `Path.resolve` not to raise.
4. `src/lrh/steward_snapshot.py`: make `load_snapshot` raise `LoadError` for
   JSON nested too deeply, without relying on `json.loads` raising
   `RecursionError`. The check must not itself recurse. Rejecting the file at
   load time keeps later `repr()` calls safe.
5. `tests/steward_snapshot_test.py`: keep the existing `deep.json` case as it
   is, and add one with the same nesting inside an object field.
6. `docs/reference/cli/serve.md`: name an unreadable directory nested inside
   a readable checkout, and other OS errors such as a too-long path.
7. `src/lrh/serve.py`: reflow the `_config_for_project_selector` docstring.

## Non-Goals

- Do not change `requires-python` or the classifiers, or drop 3.11.
- Do not add 3.12 or 3.13 jobs, or move the other workflows off 3.11.
- Do not change which selectors return which status or error code.

## Acceptance Criteria

- The new Python 3.14 CI job passes, and the 3.11 `tests` job is unchanged.
- A looping `<repo>/project` link with `project_dir` unset gets the same
  message on 3.11 and 3.14, with a 3.11 test for the newer behavior.
- JSON nested 100,000 levels deep, as the whole file or inside an object
  field, raises `LoadError` on both versions, and
  `lrh steward snapshot validate` reports it without a traceback.
- The serve docs name both extra cases.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `PYTHON=python3.14 scripts/test`
- `scripts/check-workflows`
- `lrh validate`

## Risk Notes

- The 3.14 run was on macOS. The Linux CI job may show other failures.
- The pinned dev dependencies have not been checked on 3.14 in CI.
- A depth limit that is too low would reject real snapshots. Keep it well
  above any real snapshot's nesting.

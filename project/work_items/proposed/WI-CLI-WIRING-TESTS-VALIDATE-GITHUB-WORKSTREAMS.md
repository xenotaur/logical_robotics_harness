---
resolution: null
blocked_reason: null
blocked: false
id: WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS
title: Add CLI-level wiring tests for lrh validate, lrh github, and lrh workstreams organize
type: operation
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - create_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - modify_library_code
acceptance:
  - "tests/cli_tests/main_tests/validate_test.py exists with tests covering exit code 0 on a valid project, exit code 1 on validation errors, and the --project-dir and --work-items flags"
  - tests/cli_tests/main_tests/github_test.py exists with at least one test routing through main.py (not importing lrh.cli.github directly)
  - "tests/cli_tests/main_tests/workstreams_test.py exists with tests covering the plan-only default (no file moves without --apply), --check exit codes, the --dry-run with --apply conflict, and the missing-subcommand error"
  - scripts/test passes with 0 failures
  - lrh validate passes with 0 errors
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - tests/cli_tests/main_tests/validate_test.py
  - tests/cli_tests/main_tests/github_test.py
  - tests/cli_tests/main_tests/workstreams_test.py
---

## Summary

Add CLI-level wiring tests for `lrh validate`, `lrh github`, and
`lrh workstreams organize` — three subcommands whose `main.py` dispatch
paths have little or no test coverage.

## Problem / Context

A survey conducted during the test-layout design session found three
subcommands with almost no tests that route through `src/lrh/cli/main.py`
(one for `lrh validate`, none for the other two):

- **`lrh validate`** (dispatches `validate_project()` from `src/lrh/cli/main.py`):
  parses `--project-dir` and `--work-items`, calls `validate_project()`,
  formats the report, and exits with code 0 or 1. `--work-items` is a
  boolean switch that validates work-item files and policy rules only.
  `control_tests/validator_test.py` tests `validate_project()` directly.
  One test goes through `main.py`: `test_lrh_validate_still_fails` in
  `tests/cli_tests/serve_test.py` covers exit code 1 with `--project-dir`.
  The exit-0 path and `--work-items` have no CLI test.

- **`lrh github`** (dispatches to `github_cli.run_github_cli()` from
  `src/lrh/cli/main.py`): `cli_tests/github_cli_test.py` imports
  `lrh.cli.github` directly and never routes through `main.py`.

- **`lrh workstreams organize`** (dispatches to `workstreams_organize.*` from
  `src/lrh/cli/main.py`): parses `--project-root`, `--dry-run`, `--check`
  and `--apply`, and dispatches to `workstreams_organize.*`. Without
  `--apply` it prints the plan and moves nothing. `--check` exits 1 when
  moves are needed and 0 otherwise. `--dry-run` with `--apply` is a parser
  error (exit 2), and so is `lrh workstreams` with no subcommand.
  `workstreams_tests/organize_test.py` tests the library directly.

This is the same class of gap fixed for `lrh setup` in PR #346. Tests that
bypass `main.py` do not verify argument parsing, exit-code contracts, or
dispatch correctness in the wiring layer.

## Scope

- Add wiring-layer tests for `lrh validate`, `lrh github`, and
  `lrh workstreams organize` at `tests/cli_tests/main_tests/`
- Tests should route through `cli_main.main()` (in-process with mocked argv)
  or `subprocess.run([sys.executable, "-m", "lrh.cli.main", ...])` — not
  via direct library imports
- Minimum coverage: exercise the dispatch path, verify exit codes, and test
  at least one argument-parsing edge case per subcommand

## Required Changes

1. Create `tests/cli_tests/main_tests/validate_test.py`:
   - Test that `lrh validate` exits 0 on a valid project and 1 on a project
     with validation errors.
   - Test that the `--work-items` switch is accepted and reaches
     `validate_project()` as `work_items_only=True`.
   - Test that `--project-dir` is accepted and points to the right directory.
   - Do not move or duplicate `test_lrh_validate_still_fails` in
     `tests/cli_tests/serve_test.py`; it tests a dependency-map view rule.

2. Create `tests/cli_tests/main_tests/github_test.py`:
   - Add at least one test routing through `cli_main.main()` with
     `sys.argv = ["lrh", "github", ...]`.
   - Test one argument-parsing edge case that needs no network, such as
     `lrh github` with no further arguments exiting 2.
   - The test may mock `github_cli.run_github_cli` to avoid network calls;
     the goal is to verify the dispatch path in `main.py`, not re-test
     `github_cli` behavior already covered in `github_cli_test.py`.

3. Create `tests/cli_tests/main_tests/workstreams_test.py`:
   - Pass `--project-root` pointing at a temporary directory in every test.
   - Test that `lrh workstreams organize --dry-run` exits 0 and prints a
     plan report.
   - Test that `lrh workstreams organize` without `--apply` moves no files.
   - Test that `--check` exits 1 when moves are needed and 0 when none are.
   - Test that `--dry-run` with `--apply` exits 2 with an error.
   - Test that `lrh workstreams` with no subcommand exits 2 with an error.

`tests/cli_tests/main_tests/__init__.py` already exists
(`WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION`, resolved).

## Non-Goals

- Do not modify `github_cli_test.py`, `workstreams_tests/organize_test.py`,
  or `control_tests/validator_test.py` — those library-level tests remain
  valid and complementary.
- Do not add exhaustive coverage for every argument; the goal is to close the
  wiring gap, not replace the library tests.
- Do not address `meta_tests/` — that was `WI-META-TESTS-LAYOUT-AUDIT`
  (resolved).
- Do not move existing test files. The layout moves are done
  (`WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION` and
  `WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION`, both resolved).
- Do not test `lrh workstreams check-id`.

## Acceptance Criteria

- `tests/cli_tests/main_tests/validate_test.py` exists with tests covering
  exit code 0 on a valid project, exit code 1 on validation errors, and the
  `--project-dir` and `--work-items` flags.
- `tests/cli_tests/main_tests/github_test.py` exists with at least one test
  routing through `main.py` (not directly importing `lrh.cli.github`).
- `tests/cli_tests/main_tests/workstreams_test.py` exists with tests covering
  the plan-only default (no file moves without `--apply`), `--check` exit
  codes, the `--dry-run` with `--apply` conflict, and the missing-subcommand
  error.
- `scripts/test` passes with 0 failures.
- `lrh validate` passes with 0 errors.

## Validation

- `lrh validate`
- `scripts/test`
- `scripts/lint`

## Risk Notes

- `lrh validate` tests require a temporary project directory fixture; use
  `tempfile.TemporaryDirectory`, as
  `tests/cli_tests/main_tests/work_items_test.py` does. An empty directory
  is not a valid project: full validation exits 1 with `FILE_NOT_FOUND` for
  `focus/current_focus.md`. The exit-0 test needs at least a valid focus
  file; `_seed_valid_focus` in `tests/control_tests/validator_test.py` is a
  model. `--work-items` exits 0 on an empty directory, so it does not prove
  the full exit-0 path.
- `main.py` imports `validate_project` by name, so a patch must target
  `lrh.cli.main.validate_project`.
- `lrh github` makes network calls; mock `github_cli.run_github_cli` at the
  boundary to keep tests hermetic.
- `lrh workstreams organize` reads `project/workstreams/` under
  `--project-root`, which defaults to the current directory; use a temp
  directory with a minimal workstream fixture so no test reads or moves the
  repository's own workstreams. The fixture must be schema-valid (`id`,
  `kind: planning_node`, `title`, `status`, `stage`) with a `status` that
  differs from its bucket; a file without `kind` is reported as skipped and
  `--check` exits 0. `_write_workstream` in
  `tests/workstreams_tests/organize_test.py` is a model.

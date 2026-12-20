---
execution_id: 2026_12_17_18_55_53_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
prompt_id: PROMPT(WI-SERVE-PROJECT-PATH-ERRORS-FRAMED:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED)[2026-12-16T22:11:41+00:00]
work_item: WI-SERVE-PROJECT-PATH-ERRORS-FRAMED
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/964
commit: d7734ac56eb3681a5e7ed4f234d854206fc16eb8
created_at: 2026-12-17T18:55:53+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SERVE-PROJECT-PATH-ERRORS-FRAMED.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Implement `WI-SERVE-PROJECT-PATH-ERRORS-FRAMED` through `/lrh-execute`, which
runs `/lrh-implement` inline. The change makes `lrh serve` project routes
return a framed 409 `project_path_unreadable` in three cases where they used
to drop the connection with no HTTP status:

- a record whose explicit `project_dir` is a symlink loop;
- an unreadable checkout;
- a project directory with mode `000` that passes `is_dir()`.

# Result

PR https://github.com/xenotaur/logical_robotics_harness/pull/964, fix commit
`dd3ca75b193d3c6df67b7ede85ea8cfaeeaeedf2`.

`src/lrh/serve.py`:

- `_config_for_project_selector` catches `OSError`, and catches
  `RuntimeError` only for a symlink loop, around Meta's inspect call.
- It guards `is_dir()` and adds an `os.access(R_OK | X_OK)` check after it.
- It checks search access on the checkout only after the project directory
  fails, so a search-only checkout still serves.
- New helpers: `_registered_record_for`, `_failed_checkout_unsearchable`
  (derives the checkout from the record's `project_dir`), `_path_error_reason`,
  `_is_symlink_loop`, and `_project_path_unreadable_error`.
- `render_project_selector_error_page` gets a "Project path can't be used"
  branch.

`tests/cli_tests/serve_test.py` has three new tests:

- an explicit loop with `project` and with `control`, plus a regression test
  for the unset `project_dir` loop;
- five unreadable-path cases: a locked checkout with an explicit
  `project_dir`, a locked checkout with no `project_dir`, a link into a
  sealed parent, a mode-`000` target, and a nested `a/b` path;
- a regression test that a search-only checkout still serves.

`docs/reference/cli/serve.md`: documents `project_path_unreadable` and
replaces the "not yet handled" sentence.

Self-review: the diff-mode pass found one BLOCKING issue (a search-only
regression) and three non-blocking issues. All four were fixed before the
push. See `2026_12_17_18_55_54_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_SELFREVIEW`.

The run was interrupted by a usage limit after the self-review reported.
The uncommitted work was intact. The owner chose "Fix and continue".

# Validation

Validation ran in the `LrhLocalAgent` env with `PYTHONPATH=src`, on the
branch from `e1aa6aa5`.

- `scripts/format --check --diff` exit 0
- `scripts/lint` exit 0
- `scripts/test`: 3010 tests, OK
- `lrh validate`: 0 errors. The 1 warning (`OWNER_NOT_IN_CONTRIBUTORS` on
  `WI-LRH-DURABLE-MANUAL-RUN-STATE`) comes from `main`.

# Follow-up

- Land through `/lrh-land`, which `/lrh-execute` Step 4 runs inline.
  Closeout resolves the work item.

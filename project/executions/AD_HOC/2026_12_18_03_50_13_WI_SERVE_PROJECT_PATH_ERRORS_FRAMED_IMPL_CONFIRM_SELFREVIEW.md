---
execution_id: 2026_12_18_03_50_13_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_CONFIRM_SELFREVIEW)[2026-12-18T03:49:44+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_18_55_53_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/964
commit: d7734ac56eb3681a5e7ed4f234d854206fc16eb8
created_at: 2026-12-18T03:50:13+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/964
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

PR-mode `/lrh-self-review` passes for PR 964, run by `/lrh-confirm-fixes`
from `/lrh-land` inside `/lrh-execute`. The hosted bots review only a PR's
first push, so a cold-context subagent reviews each later head instead.

# Result

## Round 1: head `9d6aca83`, VERDICT 1 blocking

**B1, blocking, fixed in `c0cd0a1e`.** On Python 3.13 and later,
`Path.is_dir()` and `Path.exists()` return False on any `OSError`, `EACCES`
included. So a locked checkout, or a nested directory that could not be
read, fell through to `no_project_directory`. That page suggests
`lrh project init`, which cannot work there.

- The reviewer saw 20 subtests fail on Python 3.14.
- The invoking session re-verified it on Python 3.14.6: `is_dir()` returned
  False while `os.stat()` raised errno 13. On 3.11.16 both raised.
- The fix: when `is_dir()` is False, `os.stat()` the path. Any errno other
  than `ENOENT` or `ENOTDIR` maps to `project_path_unreadable`. `ELOOP` maps
  only when the record sets `project_dir` explicitly.
- A new test,
  `test_unreadable_project_path_when_path_checks_swallow_errors`, patches
  `is_dir` and `exists` to swallow `OSError`. Run against the previous
  `serve.py`, it fails with 5 failures and 15 errors.

The owner approved the fix after the stop-work gate ("go ahead").

Non-blocking findings from round 1:

- The tests fail without the fix.
- Unchanged outcomes are verified on both 3.11 and 3.14: dangling symlink,
  a file at the path, `ENOTDIR`, a missing directory, a loop with no
  `project_dir`, and a search-only checkout.
- HTML escaping is OK.
- The docs line about an unreadable checkout was untrue on 3.13 and later.
  The fix makes it true.
- The loop message is worded differently on 3.11 and on 3.13+. This is
  cosmetic.
- `_failed_checkout_unsearchable` falls back safely when `project_dir`
  contains `..`.

## Round 2: head `c0cd0a1e`, VERDICT no blocking findings

The subagent executed a probe on Python 3.11.16 and 3.14.6, each with and
without the `is_dir`/`exists` patch, and got identical outcomes across all
four runs.

- **Unchanged outcomes:** a missing directory, a file at the path,
  `ENOTDIR`, a dangling symlink, and a loop with no `project_dir` still get
  `no_project_directory`. The `main` fallback still returns 200, an unknown
  selector still returns 404, and a search-only checkout still returns 200.
- **New 409s:** an explicit loop, `ENAMETOOLONG`, a locked checkout (with
  or without `project_dir`), a nested `a/b` path, and a mode-`000` project
  directory get `project_path_unreadable`.
- `--local-repo-path` is offered only when the checkout itself cannot be
  entered. HEAD matches GET.
- The patched test reaches the new stat branch, not Meta's inspect catch.
  It fails against the pre-fix `serve.py`.
- Serve suite: 154 tests OK on 3.11. On 3.14 the only failure is the
  pre-existing `looping` one.

Non-blocking findings, left for follow-up:

1. `docs/reference/cli/serve.md:198-207` does not name two more cases that
   the 409 covers: a nested directory that cannot be read inside a readable
   checkout, and other OS errors such as `ENAMETOOLONG`. The opening phrase
   "cannot be resolved or read" covers both.
2. The `_config_for_project_selector` docstring has a line break in the
   middle of a sentence. This is cosmetic.

# Validation

After the fix:

- `scripts/format --check --diff`: exit 0.
- `scripts/lint`: exit 0.
- `scripts/test`: 3012 tests, OK.
- `lrh validate`: 0 errors.
- The serve suite on Python 3.14.6 has one failure,
  `test_project_routes_offer_only_fixes_that_work_around_a_project_file`
  (the `looping` case). It fails identically on `origin/main`, so it
  predates this PR.

# Follow-up

- Pre-existing: on Python 3.13 and later,
  `test_project_routes_offer_only_fixes_that_work_around_a_project_file`
  (`looping`) fails on `main`. CI runs only Python 3.11, so nothing catches
  3.13+ path behavior. A candidate follow-up work item is a 3.13+ CI job
  and that test fix.

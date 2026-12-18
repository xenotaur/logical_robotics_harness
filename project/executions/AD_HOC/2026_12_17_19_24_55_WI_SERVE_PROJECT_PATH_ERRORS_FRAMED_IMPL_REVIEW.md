---
execution_id: 2026_12_17_19_24_55_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_REVIEW)[2026-12-17T19:09:55+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_18_55_53_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/964
commit: d7734ac56eb3681a5e7ed4f234d854206fc16eb8
created_at: 2026-12-17T19:24:55+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/964
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Review-response round 1 for PR 964, run inline from `/lrh-land` Step 4 within
`/lrh-execute`. It addresses the single first-push bot thread. Codex reacted
+1, and CI passed 7 of 7 checks on `dd3ca75b`.

# Result

Fix commit `9373fa4dad1fd10394d16c5097c00075a4cf1149`.

**copilot-pull-request-reviewer `PRRT_kwDOR7l1D87FwPu9`, serve.py:2941.** The
fix relied on `resolve()` raising `RuntimeError` for a symlink loop. From
Python 3.13, non-strict resolution no longer raises, so an explicit
`project_dir` self-loop reached `no_project_directory`.

- **Verified:** on Homebrew Python 3.14.6, `resolve()` returned the path
  unchanged, `is_dir()` returned False, and `os.stat()` raised `ELOOP`. The
  package declares `requires-python >=3.11`, and CI runs only 3.11.
- **Fixed:** when `is_dir()` is False and the record has an explicit
  `project_dir`, `os.stat()` the path. `ELOOP` maps to
  `project_path_unreadable` with the reason "a symlink loop at <path>".
  - The 3.11 `RuntimeError` path is kept.
  - A loop with no `project_dir` stays `no_project_directory`.
- **Test:** the new
  `test_explicit_project_dir_loop_is_reported_when_resolve_does_not_raise`
  patches `Path.resolve` so it does not raise, simulating 3.13+ on the 3.11
  CI. It asserts the stat branch's own wording and the unset-loop regression.
  Run against a scratch copy of `src` with the ELOOP block removed, the test
  fails. With the fix in place, it passes.

# Validation

All runs used the `LrhLocalAgent` env with `PYTHONPATH=src`.

- `scripts/format --check --diff`: exit 0.
- `scripts/lint`: exit 0.
- `scripts/test`: 3011 tests, OK.
- `lrh validate`: 0 errors. The one warning comes from `main`.

# Follow-up

- Confirm-fixes resolves the thread.

---
execution_id: 2026_12_16_04_24_56_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CONFIRM_SELFREVIEW)[2026-12-16T04:24:56+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_20_43_49_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/928
commit: b8fa6f3b76995d1055d787f8a004dfb98984ab08
created_at: 2026-12-16T04:24:56+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/928
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

PR-mode `/lrh-self-review` for PR 928. It is the substitute review signal for
the `_CONFIRM` commit `9534c5c0081f87a5cde5a10b554bf9797a78950c`, run because
hosted bots review only a PR's first push.

# Result

The cold-context subagent judged the PR **safe to merge as-is**, with
**nothing blocking**. It confirmed:

- **Validation:** `lrh validate` reports 0 errors. The one warning is
  pre-existing and comes from `main`.
- **Readiness:** the work item is prompt-ready.
- **Merge:** the PR is `MERGEABLE`, and `git merge-tree` exits 0 against
  `origin/main` at `e7ecb502`.
- **Workstream:** the entry was added exactly once.
- **`index.jsonl`:** the merged tree has 68 rows, the same host set as
  `main`. Only this session's row changes, with no duplicates and nothing
  lost.
- **Code citations:** all are accurate at HEAD.
- **Failure modes:** all four reproduced on Python 3.11.16:
  - the explicit symlink-loop `RuntimeError`;
  - a `000` checkout, where `is_dir()` raises `PermissionError`;
  - a symlink into a `000` parent;
  - a `000` target with searchable parents, which passes `resolve()`,
    `exists()`, and `is_dir()` but fails `os.access` and `iterdir()`.

Five NON-BLOCKING findings, recorded here as closeout follow-ups:

1. **Route counts differ.** The frontmatter acceptance names three HTML
   routes and one JSON route. Required Change 6 says "all four HTML
   routes". The code also has the work-item browser
   (`render_work_item_browser_page`) and `/api/project/<id>/work-items`.
   The fix in the shared selector covers all of them.
2. **Indirect `_normalize_path` path.** The work item says
   `inspect_registered_project_in_workspace` resolves through
   `_normalize_path`. In fact the call goes through
   `local_state_model.resolve_project_context`, then
   `_resolve_project_path`, then `_normalize_path`.
3. **Unspecified checkout test.** Required Change 3's "checkout itself
   can't be read" needs a way to distinguish that case, for example
   `os.access` on the repo path. The implementer chooses.
4. **Broad `RuntimeError` catch.** Catching `RuntimeError` around the whole
   inspect call could relabel unrelated Meta errors. The Risk Notes already
   ask for narrow catching.
5. **Cosmetic timestamp mismatches.** Two execution records have a
   `prompt_id` timestamp that differs from the filename timestamp.

# Validation

- The subagent ran `lrh validate`, the readiness check, and `merge-tree`,
  and probed the failure modes in the scratchpad. All permissions were
  restored afterwards.

# Follow-up

- Record findings 1 through 4 for the implementer in the closeout note.
- This record stays off the PR branch. It lands with the closeout commit on
  `main`.

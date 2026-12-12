---
execution_id: 2026_11_09_05_12_50_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW)[2026-11-09T05:12:50+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_24_21_29_28_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-11-09T05:12:50+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

PR-mode `/lrh-self-review` round 2 for PR 850. It is the substitute review
signal for the round-2 `_CONFIRM` commit
`8a4986696b43683740655ddedaee7615b80d5d9e`, made after the owner chose to
fix the dangling-symlink wording.

# Result

The cold-context subagent judged the PR **safe to merge as-is**, with no
blocking defects and every acceptance criterion met. It checked:

- merge state: `MERGEABLE`, and `git merge-tree` exits 0;
- `tests.cli_tests.serve_test`: 133 tests, OK;
- `lrh validate`: 0 errors.

It also probed edge cases against the real server, using a scratch probe
script.

It raised three low-severity items:

1. **An explicit `project_dir = "project"` whose `<repo>/project` is a
   dangling symlink pointing outside the repo still gets the "No local
   checkout" 409.** That page's `--local-repo-path` fix would not clear it.
   The cause predates this PR: `local_state_model._resolve_project_path`
   returns None when the resolved path leaves the repo. The same happens
   for an absolute or `../` `project_dir`. But the docs line this PR added
   says a broken symlink at `<repo>/project` gets the new page, which
   overstates it.
2. **A custom `project_dir`, when `<repo>/project` is a symlink to a
   directory outside the repo, is offered
   `lrh meta set <name> --project-dir project`.** That command would trade
   this 409 for the no-checkout 409. The code at `serve.py:2786` checks
   `is_dir()` only, not containment. This is in this PR's new code.
3. **Wording nit, which the reviewer did not count as a defect.** For a
   dangling symlink, "exists but is not a directory" is said of a path whose
   `exists()` is False. For an explicit dangling `project`, the resolved
   target is named. The message as a whole is still true.

The invoking session re-verified item 2 directly by reading `serve.py`.
These items are not Clear-satisfied, so they fire this run's stop-work
condition again. The decision is surfaced to the owner.

# Validation

- The invoking session re-checked the `next_actions` branch in
  `_no_project_directory_error`.

# Follow-up

- Owner decision: fix items 1 and 2 in this PR (containment check, narrowed
  docs), or record them as follow-ups and merge.
- This record stays off the PR branch. It lands with the closeout commit on
  `main`.

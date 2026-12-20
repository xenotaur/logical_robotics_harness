---
execution_id: 2026_11_09_05_49_21_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW)[2026-11-09T05:49:20+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_11_09_05_12_50_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-11-09T05:49:21+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

PR-mode `/lrh-self-review` round 3 for PR 850, the substitute review signal
for the round-3 `_CONFIRM` commit
`0c497305890ef8872deb6fbb78d25d2057cddbff`. The commit followed the
escaping-symlink containment fix and the docs narrowing. Under the owner's
option-1 rule, only DEFECT-class items block from this round on, and the
subagent was told to classify every item as DEFECT or NOT-A-DEFECT.

# Result

The cold-context subagent judged the PR **safe to merge as-is**, with **no
DEFECT-class issues**. It confirmed:

- The PR merges cleanly into `origin/main` (77 commits behind, with
  unrelated `serve.py` changes only).
- `tests.cli_tests.serve_test` passed 133 tests, OK, and `lrh validate`
  reported 0 errors.
- Every acceptance criterion is met, with each case's commands checked
  against the code.
- Every statement in the docs is accurate, including the stated
  limitation.
- The `no_local_checkout` payload is unchanged, and the Non-Goals are
  respected.

It also noted four NOT-A-DEFECT items, all recorded as closeout follow-ups:

1. **Symlink loop (low, hypothetical, read from code only).** If
   `<repo>/project` is a symlink loop and `project_dir` is unset,
   `default_path.resolve()` in `_no_project_directory_error` can raise
   `RuntimeError` on Python 3.11, giving a 500 rather than the 409.
2. **Pre-existing, untouched.** If `project_dir` is unset and
   `<repo>/project` is a symlink to an existing directory outside the
   checkout, `is_dir()` passes and that project is served.
3. **Pre-existing, documented.** For an explicit `project_dir` that
   resolves outside the checkout, the `no_local_checkout` message is
   misleading.
4. **Hypothetical.** For a custom `project_dir`, `meta set --project-dir
   project` is offered whenever `<repo>/project` is any directory, whether
   or not it holds an LRH control plane. This is consistent with `/meta`'s
   `is_dir` check.

REVIEW-LANDED (clean, no defects) for HEAD `0c497305`.

# Validation

- The subagent ran the serve tests and `lrh validate`.
- The invoking session re-verified item 1's code path: the
  `default_path.resolve()` call sits inside the escape check.

# Follow-up

- Record items 1-4 in the closeout note as follow-up candidates.
- This record stays off the PR branch. It lands with the closeout commit on
  `main`.

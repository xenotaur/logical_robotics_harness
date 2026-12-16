---
execution_id: 2026_12_12_01_46_16_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW)[2026-12-12T01:46:14+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_11_09_05_44_48_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-12-12T01:46:16+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Review-response round 4 for PR 850. The PR-mode self-review round 3 of
`0c497305` labeled the symlink-loop case NOT-A-DEFECT, from reading the code
only. The invoking session then reproduced it on Python 3.11.16:
`Path.resolve()` raises `RuntimeError: Symlink loop`. That makes it a real
defect in this PR's new code. Under the owner's option-1 rule, a real defect
still blocks, and the owner answered "Fix it". That answer serves as this
round's confirm gate. The same-land-run carve-out covers the round-3
`in_progress` `_REVIEW` match.

# Result

Fix commit: `edf40594732c8b1591b4b000f43cf2fa508c10dc`.

- New `_symlink_target_state` helper in `src/lrh/serve.py`. It classifies a
  symlink at `<repo>/project` as one of:
  - `inside` the checkout;
  - `outside` the checkout;
  - `unresolvable`, meaning a loop or a link that cannot be read. This case
    catches the `OSError` and `RuntimeError` that `Path.resolve` raises.
- `_no_project_directory_error` treats `unresolvable` like an escaping
  symlink. It offers only the repoint, and its message says "a symlink that
  cannot be resolved is there; move it aside". Before this fix, that
  `resolve()` call raised and produced a 500 instead of the 409.
- Tests: `test_project_routes_offer_only_fixes_that_work_around_a_project_file`
  gains a `looping` case (unset `project_dir`, `<repo>/project` linked to
  itself). Before the fix this case returned a 500.
- Docs: the blocking-symlink bullet now names the loop case.

# Validation

All runs used the `LrhLocalAgent` env with `PYTHONPATH=src`. The branch is
329 commits behind `origin/main` but merges cleanly.

- `scripts/format --check --diff`: exit 0
- `scripts/lint`: exit 0
- `scripts/test`: 2369 tests, OK
- `lrh validate`: 0 errors, 0 warnings

# Follow-up

- Run confirm-fixes round 4, then a substitute review on the new HEAD.

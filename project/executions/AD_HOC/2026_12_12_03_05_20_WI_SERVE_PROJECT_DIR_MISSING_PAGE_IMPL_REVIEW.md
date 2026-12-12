---
execution_id: 2026_12_12_03_05_20_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW)[2026-12-12T03:05:18+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_01_46_16_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-12-12T03:05:20+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Review-response round 5 for PR 850. The PR-mode self-review round 4 of
`daac78b2` found one low-severity DEFECT. The docs this PR added claim a
symlink loop at `<repo>/project` is handled, but a record whose explicit
`project_dir` is a loop still crashes the request.

The owner chose option 1: narrow the docs now, and file the pre-existing
crashes as a follow-up. That answer served as this round's confirm gate.
The same-land-run carve-out covers the round-4 `in_progress` `_REVIEW`
match.

# Result

Fix commit `429a302289e6839dad7c362c48ee7c292f932dc4`.

The blocking-symlink bullet in `docs/reference/cli/serve.md` now says a
symlink loop gets the `no_project_directory` page only for a record
without an explicit `project_dir`. A record whose explicit `project_dir` is
a symlink loop is not yet handled by these routes. With this change,
everything this PR's docs claim is true.

No code changed. The crash predates this PR and happens on `origin/main`
too: Meta's `_normalize_path` raises `RuntimeError`, and serve's `except`
at `serve.py:2678` does not catch it.

# Validation

All runs used the `LrhLocalAgent` env with `PYTHONPATH=src`.

- `scripts/format --check --diff`: exit 0.
- `scripts/lint`: exit 0.
- `scripts/test`: 2369 tests, OK.
- `lrh validate`: 0 errors, 0 warnings.

# Follow-up

- File one follow-up work item covering two request crashes in `lrh serve`
  project routes, both seen on `main` as well as this PR:
  - an explicit `project_dir` that is a symlink loop;
  - an unreadable checkout or link target, where `is_dir()` re-raises
    EACCES on Python 3.11.

  Both should get a framed error instead of a dropped connection.

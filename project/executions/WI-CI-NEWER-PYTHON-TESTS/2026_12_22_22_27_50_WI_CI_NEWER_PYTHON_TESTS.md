---
execution_id: 2026_12_22_22_27_50_WI_CI_NEWER_PYTHON_TESTS
prompt_id: PROMPT(WI-CI-NEWER-PYTHON-TESTS:WI_CI_NEWER_PYTHON_TESTS)[2026-12-22T20:59:02+00:00]
work_item: WI-CI-NEWER-PYTHON-TESTS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1018
commit: 3a29ec3a853f56c3f873bf9aef4da76400747b3d
created_at: 2026-12-22T22:27:50+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CI-NEWER-PYTHON-TESTS.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

Implemented `WI-CI-NEWER-PYTHON-TESTS`: a Python 3.14 test job in CI, plus
fixes for the two problems a 3.14 run exposed.

# Result

Opened PR 1018 from commit `0ea303f53c4e79e2522e7185d6d65e3a136abdc4`.

- `.github/workflows/tests.yml`: new `tests-python-3-14` job. The 3.11
  `tests` job is unchanged.
- `src/lrh/serve.py`: `_symlink_target_state` detects loops with `os.stat()`.
- `src/lrh/steward_snapshot.py`: `load_snapshot` rejects JSON nested more than
  200 levels deep, using a check that does not recurse.
- Tests for both fixes, two more cases named in `docs/reference/cli/serve.md`,
  and docstring and comment corrections.

# Validation

- Tools: Python 3.11.16 and 3.14.6 on macOS, ruff 0.15.12, black 26.3.1.
- Full suite: 3350 of 3350 discovered tests passed on each version, run in
  parallel shards and not through `scripts/test`.
- `scripts/format --check --diff`, `scripts/lint` and
  `scripts/check-workflows`: exit 0.
- `lrh validate`: 0 errors, and 1 warning that is already on `main`.
- Python 3.14 on Linux was not tested before the push.

# Follow-up

Not filed as work items:

- On 3.14, a checkout path that cannot be read or resolved is reported as "no
  longer exists". This predates the PR.
- `docs/reference/cli/steward.md` and docstrings in `steward_build.py` and
  `steward_threads.py` do not mention the depth limit.
- No command-line test covers the depth limit.

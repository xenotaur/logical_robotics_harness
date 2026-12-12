---
execution_id: 2026_12_12_02_01_50_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW)[2026-12-12T02:01:50+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_11_09_05_49_21_WI_SERVE_PROJECT_DIR_MISSING_PAGE_IMPL_CONFIRM_SELFREVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-12-12T02:01:50+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

PR-mode `/lrh-self-review` round 4 for PR 850. It is the substitute review
signal for the round-4 `_CONFIRM` commit
`daac78b2682091b6aa1c75307df82047d9f49810`, made after the symlink-loop fix.
The subagent was told to execute every edge case it suspected rather than
reason from code. It ran 15 probes against a real `serve` HTTP server, using
the env's Python 3.11.16.

# Result

**Behavior is safe to merge.** The PR introduces no regression, and every
acceptance criterion is met and tested. Merge-tree is clean,
`tests.cli_tests.serve_test` passes 133 tests, and `lrh validate` reports
0 errors.

**One low-severity DEFECT: the docs claim more than the code handles.**

- `docs/reference/cli/serve.md:178-182` says a symlink loop at
  `<repo>/project` gets the 409 page. That holds only when the record has no
  `project_dir`.
- When `project_dir` is explicit (for example `"project"` or `"control"`)
  and is itself a loop, Meta's `_normalize_path` (`workspace.py:1277`)
  raises `RuntimeError` inside `inspect_registered_project_in_workspace`.
- `serve.py:2678` catches only `MetaRegistryError` and `ValueError`, so the
  handler thread dies and the client gets `RemoteDisconnected`.
- Probes A and B reproduced the crash on both this PR and `origin/main`.
  The crash itself predates this PR.
- **Re-verified directly** by the invoking session from the `except` clause
  and `_normalize_path`.

**Three NOT-A-DEFECT items:**

1. **Unreadable checkout or link target.** On both the PR and `main`, these
   crash the request (permission-error crash). On the PR the raise happens
   earlier, in `is_dir()`. This is outside the work item.
2. **Custom `project_dir` that escapes the checkout.** It gets the
   `no_local_checkout` message, which is misleading. This comes from Meta
   path resolution, is a Non-Goal, and is already documented.
3. **Explicit dangling `project`.** The message names the resolved target.
   It is accurate, and the offered command works.

The DEFECT fires this run's stop-work condition, and the owner decides the
fix.

# Validation

- The invoking session confirmed the `except` clause at `serve.py:2678` and
  `_normalize_path` at `meta/workspace.py:1277`.

# Follow-up

- Owner decision on the DEFECT.
- This record stays off the PR branch. It lands with the closeout commit on
  `main`.

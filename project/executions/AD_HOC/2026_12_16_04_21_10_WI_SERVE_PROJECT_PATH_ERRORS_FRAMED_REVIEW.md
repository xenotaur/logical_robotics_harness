---
execution_id: 2026_12_16_04_21_10_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_REVIEW)[2026-12-15T19:56:00+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_20_43_49_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/928
commit: b8fa6f3b76995d1055d787f8a004dfb98984ab08
created_at: 2026-12-16T04:21:10+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/928
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Review-response round 1 for PR 928, run inline from `/lrh-land` Step 4. It
addresses the single first-push bot thread on the new work item
`WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`.

# Result

Fix commit: `aa211e96`.

**copilot-pull-request-reviewer, WI line 118.** Suppose a symlink target
directory has mode `000` while its parents are searchable. Then `resolve()`,
`exists()`, and `is_dir()` all succeed, so catching exceptions alone lets it
through.

- **Verified:** the invoking session reproduced this in the scratchpad on
  Python 3.11.16. All three calls succeeded, `os.access(R_OK | X_OK)` was
  False, and `iterdir()` raised `PermissionError`.
- **Fixed in the work item:**
  - A new Required Change 2 requires a narrow
    `os.access(path, R_OK | X_OK)` check after `is_dir()` passes. A failed
    check maps to the same 409 `project_path_unreadable`.
  - Problem/Context gains case 3, the directory that exists but cannot be
    read.
  - The scope, the frontmatter acceptance criteria, and the body acceptance
    criteria cover inaccessible directories.
  - A new test covers a target whose own mode is `000`.
  - A Risk Note says `os.access` always succeeds as root, so those tests
    still skip under root.
  - The later Required Changes were renumbered.

# Validation

- `lrh validate`: 0 errors and 1 warning. The warning is
  `OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`, which is
  already on `main`.
- Readiness: prompt-ready.
- `scripts/format --check --diff`: exit 0.
- `scripts/lint`: exit 0.
- `scripts/test`: 2888 tests, OK.

All of these ran in the `LrhLocalAgent` env with `PYTHONPATH=src`.

# Follow-up

- `/lrh-land` Step 5 (confirm-fixes) resolves the thread.

---
execution_id: 2026_12_20_22_48_29_WI_CLOSING_QUESTION_HOOK_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_CLOSING_QUESTION_HOOK_SELFREVIEW)[2026-12-20T22:48:15+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_20_22_49_29_WI_CLOSING_QUESTION_HOOK
pr: https://github.com/xenotaur/logical_robotics_harness/pull/983
commit: 125efe847b1f537d68b8bb51663b7529b69380b3
created_at: 2026-12-20T22:48:29+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLOSING-QUESTION-HOOK.md
session_transcript: claude-app:b6200e71-5fed-4818-a217-c1f777be47f6
---

# Summary

`/lrh-self-review` diff-mode pass for WI-CLOSING-QUESTION-HOOK, run as
`/lrh-implement` Step 7.5 before the PR's first push. One cold-context
subagent read the whole change (commit f6ca1d12 on origin/main 05e146df)
against the work item spec, not only the diff. Report-only; the invoking
session verified and applied the fixes.

# Result

No blocking findings; every acceptance criterion judged met. Seven findings:

1. Should-fix: the how-to's `"onFailure": "block"` and 600-second default
   were unverified. Kept: the Claude Code hooks docs, read in this session by
   a separate docs check, state both.
2. Should-fix: the hook set `GIT_SSH_COMMAND`, which overrides a user's
   `GIT_SSH` and `core.sshCommand`. Verified against `git help config` and
   `man git`; fixed, only `GIT_TERMINAL_PROMPT=0` is set now.
3. Nit: `blocked_reason` was JSON-escaped, so inner quotes showed as `\"`.
   Verified; fixed, it is now wrapped in plain quotes as written.
4. Nit: a non-text `blocked_reason` was reported as missing. Fixed.
5. Nit: a `cwd` with a null byte raised `ValueError`. Verified; fixed.
6. Nit: `**WI-X**`, `"WI-X"` and lowercase IDs after the command are not
   offers. Not changed: the spec counts only an ID directly after the command.
7. Nit: untested cases (the "Ask the user" sentence, an empty
   `blocked_reason`, an unreadable dependency file, a nested project). Tests
   added.

Top finding re-verified directly by the invoking session (finding 2, plus 3
and 5 by running the code).

# Validation

- `tests.closing_question_hook_test` and `tests.cli_tests.hooks_test`: 39
  tests, OK after the fixes.
- `scripts/format --check` and `scripts/lint`: clean.

# Follow-up

- None.

---
execution_id: 2026_12_20_22_49_29_WI_CLOSING_QUESTION_HOOK
prompt_id: PROMPT(WI-CLOSING-QUESTION-HOOK:WI_CLOSING_QUESTION_HOOK)[2026-12-20T03:24:22+00:00]
work_item: WI-CLOSING-QUESTION-HOOK
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/983
commit: 125efe847b1f537d68b8bb51663b7529b69380b3
created_at: 2026-12-20T22:49:29+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLOSING-QUESTION-HOOK.md
session_transcript: claude-app:b6200e71-5fed-4818-a217-c1f777be47f6
---

# Summary

Implemented WI-CLOSING-QUESTION-HOOK through `/lrh-execute` (chain gate
approved live in this session): `lrh hooks closing-question`, an opt-in Claude
Code `PreToolUse` hook on `mcp__ccd_turn__wrap_up` that denies a closing
question offering `/lrh-execute` or `/lrh-implement` (or the `/lrh:` plugin
forms) for a work item `/lrh-execute` Step 1 would stop on.

# Result

- `src/lrh/closing_question_hook.py`: offer detection (an ID directly after
  the command, in `ask` or a label), LRH-project discovery from the payload
  `cwd`, one `git fetch origin main` per call that offers an ID, and the Step 1
  checks against that one commit: present with `status: proposed`, `blocked` a
  bare YAML false, every `depends_on` entry present and resolved. Deny reasons
  quote `blocked_reason` as written and send any "After that (not actionable
  yet)" line to the closing message text.
- `src/lrh/cli/hooks.py`, `src/lrh/cli/main.py`: `lrh hooks closing-question`.
- Tests: `tests/closing_question_hook_test.py`,
  `tests/cli_tests/hooks_test.py`. Placed as module mirrors, so PR #980's
  `main_tests/` move does not affect them.
- Docs: `docs/how-to/block-unready-closing-questions.md` (opt-in
  `.claude/settings.local.json` snippet with a 30-second timeout, what a deny
  looks like, limits) and `docs/reference/cli/hooks.md`.
- D5 in `project/design/open_prerequisite_closing_questions.md` marked built;
  the backlog entry "Deferred: a PreToolUse hook on the closing-question box"
  closed.
- Not touched: the checked-in `.claude/settings.json`, `~/.claude/settings.json`
  and `~/.claude/CLAUDE.md`.
- Prior art: present in the work item (no `PreToolUse` handling existed in
  `src/`).

# Validation

- `scripts/format --check --diff`, `scripts/lint`: clean.
- `scripts/test`: 3116 tests, OK (on f6ca1d12); the hook modules' 39 tests OK
  after the self-review fixes (2232ce0b).
- `lrh validate`: 0 errors, 1 warning that was already there.
- Pre-push self-review (`_SELFREVIEW` record, same PR): no blocking findings;
  verified fixes applied.
- Manual test in a desktop session in a scratch clone under
  `~/Tempspace/Scratch` with a local bare remote (no fixtures pushed to
  GitHub), hook running this branch's code:
  - blocked fixture: the offer was denied, Claude retried once with a question
    about the quoted open decision, that box was shown, no loop;
  - after `blocked: false` was pushed to the scratch remote: the same offer was
    allowed, and the hook's own fetch moved the clone's `origin/main`.
  - Not checked: whether the app shows the user the denied call.

# Follow-up

- Whether the desktop app shows the denied `wrap_up` call to the user is still
  unobserved.

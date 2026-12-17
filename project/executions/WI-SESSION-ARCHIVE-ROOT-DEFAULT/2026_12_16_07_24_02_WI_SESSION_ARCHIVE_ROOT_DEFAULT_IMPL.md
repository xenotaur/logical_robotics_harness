---
execution_id: 2026_12_16_07_24_02_WI_SESSION_ARCHIVE_ROOT_DEFAULT_IMPL
prompt_id: PROMPT(WI-SESSION-ARCHIVE-ROOT-DEFAULT:WI_SESSION_ARCHIVE_ROOT_DEFAULT_IMPL)[2026-12-16T04:16:59+00:00]
work_item: WI-SESSION-ARCHIVE-ROOT-DEFAULT
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/949
commit: 02db374a4c6c04be24577bac275151aaf18f9f7c
created_at: 2026-12-16T07:24:02+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SESSION-ARCHIVE-ROOT-DEFAULT.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Implemented `WI-SESSION-ARCHIVE-ROOT-DEFAULT` (PR 949).

# Result

`--exports-dir` now defaults to `<archive-root>/incoming/<repository name>/`; an empty
value skips harvest. Per repository rather than the work item's example `incoming/`,
chosen by the maintainer at the run-plan gate because harvest writes into the committed
session index. The archive-root default is unchanged and recorded as Decision 7 of
`PROP-LRH-SESSION-ARCHIVE-SYNC`. The backlog entry is closed.

# Validation

`scripts/test` (2,992 tests), `scripts/format --check`, `scripts/lint` pass;
`lrh validate` reports 0 errors and 1 warning on an unrelated work item.

# Follow-up

- Repositories or submodules with the same name share an exports folder.
- If `git` fails, the folder is named after the directory itself.
- The launchd plist does not carry `LRH_SESSION_ARCHIVE_ROOT` (predates this change).
- Some existing steward tests pass an inherited `GIT_DIR` to `git`.

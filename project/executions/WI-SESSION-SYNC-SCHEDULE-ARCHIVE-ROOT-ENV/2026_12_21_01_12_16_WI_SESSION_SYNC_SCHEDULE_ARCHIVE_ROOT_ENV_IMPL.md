---
execution_id: 2026_12_21_01_12_16_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL
prompt_id: PROMPT(WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV:WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL)[2026-12-20T23:47:45+00:00]
work_item: WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/988
commit: 778b877134f8bcbc97793f7b641890f5c16ec556
created_at: 2026-12-21T01:12:16+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Implemented `WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV`: the scheduled session sync keeps the archive root in effect when `schedule` ran.

# Result

https://github.com/xenotaur/logical_robotics_harness/pull/988. `build_launchd_plist` writes the flag or `LRH_SESSION_ARCHIVE_ROOT` as an absolute
`--archive-root`; nothing when neither is set. A relative `--archive-root` flag is also made
absolute, beyond the work item's text.

# Validation

`scripts/test` 3131 tests OK before the last small change; the 36 sessions tests, format, lint and
`lrh validate` pass after it. The new tests for the variable and for relative paths fail on
unmodified `main`.

# Follow-up

- A whitespace-only `LRH_SESSION_ARCHIVE_ROOT` is treated as a path, as `resolve_archive_root` does.
- A `..` in the path is kept as written; the job resolves it, symlinks included. (An earlier
  version collapsed it lexically; Copilot's review found the problem.)
- Plists already generated keep the root they were written with; regenerate after changing it.
- `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` also touches archive-root handling and the `schedule` docs.

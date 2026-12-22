---
execution_id: 2026_12_21_01_12_16_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL_SELFREVIEW)[2026-12-21T01:12:16+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_21_01_12_16_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/988
commit: 778b877134f8bcbc97793f7b641890f5c16ec556
created_at: 2026-12-21T01:12:16+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Diff-mode self-review of `WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV` before the first push, by a cold subagent.

# Result

No blocking findings. Fixed: an unresolvable `~` in the environment variable raised a raw
traceback (now a clean error), and the docs overstated how little of the environment launchd
sees. Recorded as follow-ups: whitespace-only value, lexical `..` handling.

# Validation

Sessions tests, format, lint and `lrh validate` pass.

# Follow-up

- A whitespace-only `LRH_SESSION_ARCHIVE_ROOT` is treated as a path, as `resolve_archive_root` does.
- `..` in a relative path is collapsed lexically, without following symlinks.
- Plists already generated keep the root they were written with; regenerate after changing it.
- `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` also touches archive-root handling and the `schedule` docs.

---
execution_id: 2026_12_21_05_45_42_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV:WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL_CLOSEOUT_NOTE)[2026-12-21T05:45:42+00:00]
work_item: WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV
status: landed
rerun_of: 2026_12_21_01_12_16_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/988
commit: 778b877134f8bcbc97793f7b641890f5c16ec556
created_at: 2026-12-21T05:45:42+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/988
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Closeout note for PR 988, which implemented `WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV`. The primary record's body is
immutable, so this note carries the closeout result and CHAIN-NOTE.

# Result

Merged as `778b877134f8bcbc97793f7b641890f5c16ec556`. Four records landed and the work item was resolved.

CHAIN-NOTE: cycles=2; stops=0; gates=[chain-authorization, merge]; self_review_rounds=3; bot_rounds=0; friction="the stored skip-consent no longer validated, so the chain gate needed a live yes; the work item's test path was out of date after a test layout migration; the skill text's blocked-check snippet had its awk field references replaced by the work item ID, so an equivalent check was run"; note="lrh sessions schedule now writes the root in effect (flag, else LRH_SESSION_ARCHIVE_ROOT) into the plist as an absolute path, and a relative --archive-root flag is also made absolute, beyond the work item's text, with the maintainer's agreement. Copilot's one inline finding (abspath collapsing .. before a symlink) was valid, fixed and resolved; the diff-mode self-review had recorded the same edge case as non-blocking. Only the automatic first-push Codex and Copilot reviews ran."

# Validation

`gh pr view 988`: `MERGED`. All five CI checks passed on the merged head.
`lrh validate`: 0 errors, 1 existing warning.

# Follow-up

- A whitespace-only `LRH_SESSION_ARCHIVE_ROOT` is treated as a path, as `resolve_archive_root` does.
- A plist already generated keeps the root it was written with; regenerate it after changing the root.
- `os.getcwd()` raising for a deleted working directory is uncaught for a relative root.
- `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` also touches archive-root handling and the `schedule` docs.
- The skill's blocked-check snippet in `lrh-execute` has `$0` replaced by a work item ID in its awk.

---
execution_id: 2026_12_18_08_59_59_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV_CLOSEOUT_NOTE)[2026-12-18T08:59:59+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_08_43_00_WI_SESSION_SYNC_SCHEDULE_ARCHIVE_ROOT_ENV
pr: https://github.com/xenotaur/logical_robotics_harness/pull/970
commit: 9085274ce3f62439c879d9a989a70326e4c92e91
created_at: 2026-12-18T08:59:59+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/970
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Closeout note for PR 970, which filed `WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV`,
`WI-TESTS-GIT-ENV-ISOLATION` and a backlog entry on export-harvest limits.

# Result

Merged as `9085274ce3f62439c879d9a989a70326e4c92e91`. Three records landed. Both work
items stay `proposed`.

CHAIN-NOTE: cycles=1; stops=0; gates=[fix-or-merge, merge]; self_review_rounds=2; bot_rounds=0; friction="a throwaway GIT_DIR experiment was denied permission, so the isolation item is scoped from reading the code"; note="The chain gate used the stored conditions under valid skip consent. Only the automatic first-push Codex and Copilot reviews ran. The first self-review's four wording points were fixed before merge at the maintainer's choice."

# Validation

`gh pr view 970`: `MERGED`. All five CI checks passed on the merged head.
`lrh validate`: 0 errors, 1 existing warning.

# Follow-up

Non-blocking points from the second review, for whoever implements the items:

- `WI-TESTS-GIT-ENV-ISOLATION`: isolation in `tests/__init__.py` would take effect under
  `scripts/test` (other modules import `tests`) but not under `scripts/smoke`.
- The same item's `artifacts_expected` lists only `tests/`; the fix may belong in
  `scripts/test` and `scripts/smoke`.
- The same item's count of 19 files invoking `git` is approximate; at least
  `tests/dev_tests/versioning_test.py` only mocks git command lists.
- `WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV` does not say whether a relative
  `--archive-root` flag is also made absolute, or relative to which directory. The
  generating shell's working directory matches interactive runs.

---
execution_id: 2026_12_20_22_57_43_WI_TESTS_GIT_ENV_ISOLATION_IMPL_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-TESTS-GIT-ENV-ISOLATION:WI_TESTS_GIT_ENV_ISOLATION_IMPL_CLOSEOUT_NOTE)[2026-12-20T22:57:43+00:00]
work_item: WI-TESTS-GIT-ENV-ISOLATION
status: landed
rerun_of: 2026_12_18_09_36_04_WI_TESTS_GIT_ENV_ISOLATION_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/971
commit: 098c3f79d757faf2fb1452d90b646bc0c6eb6b97
created_at: 2026-12-20T22:57:43+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/971
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Closeout note for PR 971, which implemented `WI-TESTS-GIT-ENV-ISOLATION`. The primary record's body is
immutable, so this note carries the closeout result and CHAIN-NOTE.

# Result

Merged as `098c3f79d757faf2fb1452d90b646bc0c6eb6b97`. Three records landed and the work item was resolved.

CHAIN-NOTE: cycles=1; stops=1; gates=[chain-authorization, merge]; self_review_rounds=3; bot_rounds=0; friction="the reproduction first ran on a pattern that missed multi-line git calls, so the PR claimed 15 of 19 files; a cold review found 17 of 21 modify a decoy repository, the run stopped on that blocking finding and continued after the maintainer chose to correct the record and description; a subagent's mutation check was denied permission and was rerun separately; the maintainer's first merge reply was ambiguous and was asked again"; note="Reproduced the exposure in throwaway clones with a decoy GIT_DIR (scripts/test, smoke and coverage modified 286, 32 and 478 decoy files on main, 0 on the branch), then fixed it in the three runner scripts and tests/__init__.py, with a guardrail that fails if any of the four is removed. Only the automatic first-push Codex and Copilot reviews ran."

# Validation

`gh pr view 971`: `MERGED`. All seven CI checks passed on the merged head.
`lrh validate`: 0 errors, 1 existing warning.

# Follow-up

- Wording in PR 971's description and execution record: "17 of the 21 test files that mention `git`"
  should read "with a `"git"` literal", and "The PR's review found it" means a local subagent
  review, not a GitHub review.
- Direct `unittest discover` on a subdirectory, or running a test file by path, is not
  necessarily isolated, because it need not import `tests`.
- `apps/desktop/scripts/run test`, run directly, does not unset `GIT_*`; not investigated.
- Removing every `GIT_*` also drops caller settings such as `GIT_CONFIG_GLOBAL`.
- Two install smoke tests error on unmodified `main` and on the branch (`venv/bin/lrh` not found).

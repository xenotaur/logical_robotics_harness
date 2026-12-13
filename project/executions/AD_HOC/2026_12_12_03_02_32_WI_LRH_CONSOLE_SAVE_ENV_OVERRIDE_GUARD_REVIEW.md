---
execution_id: 2026_12_12_03_02_32_WI_LRH_CONSOLE_SAVE_ENV_OVERRIDE_GUARD_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_CONSOLE_SAVE_ENV_OVERRIDE_GUARD_REVIEW)[2026-12-12T03:01:15+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_23_05_33_32_WI_LRH_CONSOLE_SAVE_ENV_OVERRIDE_GUARD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/853
commit: 2cbdd326747fcbb4e6a8a88b4c44966ebd32f526
created_at: 2026-12-12T03:02:32+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/853
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Merged origin/main into the PR 853 branch (it was CONFLICTING) and addressed the four open Codex and Copilot review threads, run inline from /lrh-land.

# Result

Merge: one conflict, in project/design/backlog.md, where both sides appended entries; both were kept, separated by a rule. Fixes: (1) the work item now requires a distinct saved-file problem field, kept separate from the override problem that settings.js classifies as an environment-variable error, including when both fail, with a matching acceptance criterion and test case; (2) stale shell.rs line numbers in the work item and the proposal replaced with function names plus the current lines (get_settings 2108, save_settings 2123, store.save 2134, override check 2138); (3) WS-LRH-PROFILES Work Items paragraph now says one work item exists and the rest are planned; (4) the warning wording now says the values come from the saved file, the override still controls the session's program and workspace, Save updates the saved file, and browser and appearance changes apply immediately, aligned across frontmatter acceptance, Required Changes, and body acceptance. Threads are left for /lrh-confirm-fixes to resolve.

# Validation

lrh validate: 0 errors, 1 warning (OWNER_NOT_IN_CONTRIBUTORS on WI-LRH-DURABLE-MANUAL-RUN-STATE, a file that came from main); scripts/format --check --diff clean; scripts/lint exit 0. scripts/test not run locally; this PR adds only planning documents, and CI runs the suite on the new head.

# Follow-up

Run /lrh-confirm-fixes; the merge changed the PR head, so a substitute self-review is needed for the new head (hosted bots review only the first push).

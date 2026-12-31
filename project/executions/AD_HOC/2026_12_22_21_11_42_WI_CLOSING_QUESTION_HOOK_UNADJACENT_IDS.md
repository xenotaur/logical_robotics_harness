---
execution_id: 2026_12_22_21_11_42_WI_CLOSING_QUESTION_HOOK_UNADJACENT_IDS
prompt_id: PROMPT(AD_HOC:WI_CLOSING_QUESTION_HOOK_UNADJACENT_IDS)[2026-12-22T20:59:42+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1008
commit: 58c0b5b41d392fa0e005890ed800a5970a6c6ea8
created_at: 2026-12-22T21:11:42+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS.md
session_transcript: claude-app:fe0ce6ad-78fb-46be-a6d1-64776d19d86a
---

# Summary

Filed `WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS`: have the closing-question hook
check a work-item ID that is not written directly after the command.

# Result

Wrote `project/work_items/proposed/WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS.md`
after the user's "Write it", and opened its PR. The user's approval included the
fallback rule, so the item is not blocked.

# Validation

`lrh validate`: 0 errors, 1 pre-existing warning. `lrh work-items readiness`:
ready.

# Follow-up

Land the PR before implementing the item.

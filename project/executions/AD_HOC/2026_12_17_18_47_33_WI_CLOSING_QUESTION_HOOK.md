---
execution_id: 2026_12_17_18_47_33_WI_CLOSING_QUESTION_HOOK
prompt_id: PROMPT(AD_HOC:WI_CLOSING_QUESTION_HOOK)[2026-12-17T18:41:57+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/963
commit: 734842fbc64b03912433475e20daacec0020a4df
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLOSING-QUESTION-HOOK.md
session_transcript: claude-app:125fec3b-9757-484f-9234-42a89f4808cf
created_at: 2026-12-17T18:47:33+00:00
---

# Summary

Created work item WI-CLOSING-QUESTION-HOOK via /lrh-work-item: an opt-in
PreToolUse hook (an `lrh` subcommand) that denies a `wrap_up` closing question
offering /lrh-execute or /lrh-implement for a work item that /lrh-execute
Step 1 would stop on. It follows D5's recommendation from PR #950.

# Result

- Wrote `project/work_items/proposed/WI-CLOSING-QUESTION-HOOK.md`
  (deliverable, proposed, no workstream, no depends_on). Filing PR #963.
- The user confirmed the draft as shown ("File it").
- Prior art: no duplicate; demand is the backlog entry "Deferred: a
  PreToolUse hook on the closing-question box" and D5.

# Validation

- `lrh validate`: 0 errors (1 warning already on main).
- `lrh work-items readiness WI-CLOSING-QUESTION-HOOK`: prompt_ready yes.

# Follow-up

- The backlog entry stays open until the work item lands; the work item
  closes it.
- No workstream offer: none applies.

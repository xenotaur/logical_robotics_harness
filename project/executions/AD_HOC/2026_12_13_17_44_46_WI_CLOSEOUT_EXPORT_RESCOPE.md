---
execution_id: 2026_12_13_17_44_46_WI_CLOSEOUT_EXPORT_RESCOPE
prompt_id: PROMPT(AD_HOC:WI_CLOSEOUT_EXPORT_RESCOPE)[2026-12-13T17:43:40+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/520
commit: d58d06972e7d4a047cb7385675a6ca8d21079b35
created_at: 2026-12-13T17:44:46+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/520
session_transcript: claude-app:423f0b9e-7ce7-4649-b101-63f539975e37
---

# Summary

Re-scoped `WI-CLOSEOUT-EXPORT-SCOPE` and
`WI-CLOSEOUT-EXPORT-WORK-REMAINS-CHAIN` against current `main`, at the user's
request.

# Result

Both work items drop the `/export` wording that Step 8 no longer has, expect
all committed skill copies to be regenerated, and treat
`/lrh-work-remains` as existing. The chain item now depends on the scope item
because both edit the same Step 8 lines. No skill files changed.

# Validation

`lrh validate`: 0 errors, 1 unrelated warning. `lrh work-items readiness`
reports both items ready.

# Follow-up

Implement the two items in order; one PR could cover both.

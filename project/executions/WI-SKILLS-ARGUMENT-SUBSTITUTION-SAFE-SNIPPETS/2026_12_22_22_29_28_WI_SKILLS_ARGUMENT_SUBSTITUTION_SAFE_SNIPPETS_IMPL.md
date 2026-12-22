---
execution_id: 2026_12_22_22_29_28_WI_SKILLS_ARGUMENT_SUBSTITUTION_SAFE_SNIPPETS_IMPL
prompt_id: PROMPT(WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS:WI_SKILLS_ARGUMENT_SUBSTITUTION_SAFE_SNIPPETS_IMPL)[2026-12-22T21:00:07+00:00]
work_item: WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1019
commit: 1444cf192cbd7a2a88cd87d44119a52826cbcdbc
created_at: 2026-12-22T22:29:28+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS.md
session_transcript: claude-app:bc80892c-f46b-4e29-8a25-293f1b41d320
---

# Summary

Implemented `WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS`.

# Result

https://github.com/xenotaur/logical_robotics_harness/pull/1019. Snippets respelled in `lrh-execute` and `lrh-session-id-antigravity`, four copies
regenerated, and a packaging test added.

# Validation

`scripts/test` 3356 tests OK; format, lint and `lrh validate` pass. The new test fails without
the fix.

# Follow-up

Installed user-scope copies of the two skills stay old until reinstalled.

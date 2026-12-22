---
execution_id: 2026_12_22_21_20_56_WI_GATE_QUESTION_RECORD_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_GATE_QUESTION_RECORD_SELFREVIEW)[2026-12-22T21:20:56+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_22_21_20_56_WI_GATE_QUESTION_RECORD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1012
commit: d65b74ddd87c161fe1791185a9796630a5b431f6
created_at: 2026-12-22T21:20:56+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-GATE-QUESTION-RECORD.md
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
---

# Summary

Diff-mode self-review of WI-GATE-QUESTION-RECORD before PR #1012 was opened.

# Result

Cold-context subagent; 3 blocking and 6 non-blocking findings. The invoking session confirmed the top one against /lrh-closeout Step 2 item 5 and then fixed them, with tests:
1. Proposals without a workstream closeout got the plain "Merge it" replies: now refused.
2. Invisible characters were accepted: format, separator and Hangul-filler characters now refused.
3. `lrh approval list` could echo terminal escapes from a bad record: untrusted values are now escaped and cut.
4. False refusals for emphasis and quoted lines fixed; other Markdown escapes documented.
5-7. Doc now says the shown-text check is a consistency check, names its two exceptions, and gives the convention for records not yet created.
8. Records dated in the future are reported as invalid.
9. Missing tests added; removing each of five rules in turn now fails a test.

# Validation

Mutation spot checks of five rules; targeted tests, then the full suite (3329 passed) after the fixes.

# Follow-up

None.

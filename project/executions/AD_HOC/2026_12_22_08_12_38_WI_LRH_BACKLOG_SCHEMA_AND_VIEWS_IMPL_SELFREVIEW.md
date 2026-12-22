---
execution_id: 2026_12_22_08_12_38_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_SELFREVIEW)[2026-12-22T08:12:38+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_21_58_24_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/973
commit: f089fe2eda52d3b571781afe3f2cb26caa0b7804
created_at: 2026-12-22T08:12:38+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/973
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

PR-mode self-review of PR #973 at head `a9e90f85` by a cold-context subagent,
as the substitute review signal for a head no hosted reviewer had covered.

# Result

No blocking findings, 4 non-blocking:

1. `lrh backlog list --format json` crashed when a nested mapping key was not
   a string (for example an unquoted date under `revisit_when`), which hid
   every entry. `lrh validate` reported nothing for that entry.
2. `lrh backlog search` skipped files it could not read as UTF-8 without
   saying so.
3. Symbolic links under `backlog/` are ignored, and the docs did not say so.
4. A title with line breaks broke the one-line-per-entry text output.

The invoking session reproduced 1, 2 and 4 directly before accepting them.
The user chose "Fix all four"; the fixes are in the review-response record
that follows this one.

# Validation

- Report-only pass; the reviewer changed no files.

# Follow-up

- None.

---
execution_id: 2026_12_22_19_15_19_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_SELFREVIEW)[2026-12-22T19:15:19+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_21_58_24_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/973
commit: f089fe2eda52d3b571781afe3f2cb26caa0b7804
created_at: 2026-12-22T19:15:19+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/973
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

PR-mode self-review of PR #973 at its final head `fd9cf432` by a cold-context
subagent, as the substitute review signal for a head no hosted reviewer had
covered. It concentrated on the commits after `a9e90f85`.

# Result

No blocking findings, 2 non-blocking. The invoking session reproduced both:

1. The reference docs say `lrh validate` ignores symbolic links under
   `backlog/`. The backlog checks do, but the older frontmatter lint pass
   still reads symlinked files, and `lrh validate` aborts with a `ValueError`
   when the target is outside the project and has a lint finding. The crash
   predates PR #973: `main` before the merge fails the same way.
2. `lrh backlog search` does not find a date used as a nested mapping key
   (`revisit_when: [{2027-01-15: ...}]`), because nested values are matched
   as their Python representation.

The four fixes in `1f5b81cc` work, and the merge of `main` in `0deda816` lost
nothing from `project/sessions/index.jsonl`.

The user was shown both findings and chose to merge with them recorded.

# Validation

- Report-only pass; the reviewer changed no files.

# Follow-up

- Both findings are open. See the closeout note for PR #973.

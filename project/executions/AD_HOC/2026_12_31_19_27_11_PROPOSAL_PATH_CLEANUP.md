---
execution_id: 2026_12_31_19_27_11_PROPOSAL_PATH_CLEANUP
prompt_id: PROMPT(AD_HOC:PROPOSAL_PATH_CLEANUP)[2026-12-31T19:26:10+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1041
commit: 4286e211f1dd1d722044d0be51abcf57b9ac38b7
created_at: 2026-12-31T19:27:11+00:00
agent: claude_app
instruction_source: 'Ad-hoc user request: follow-up to the items left open on PR #1011'
session_transcript: claude-app:a31066c4-ea98-4663-b12d-97a08e4c3451
---

# Summary

Cleanup of the non-blocking items left open on PR #1011.

# Result

- Repointed 35 references in 20 files from `proposed/` to `adopted/` for
  `lrh-session-archive-sync`. The one mention in the 2026-09-22 audit is part of
  a finding about the old path and was left as written, as were execution
  records.
- Moved the `lrh-execution-sessions` proposals index entry into alphabetical
  order.
- Updated three stale phrases in `PROP-LRH-EXECUTION-SESSIONS`.

A count at the time found further `proposed/` references to other proposals
that are now under `adopted/`; they are outside this change.

# Validation

`lrh validate`: 0 errors, 1 unrelated warning. `git diff --check` clean. No
tests run locally; no code changed.

# Follow-up

Set this record to `landed` once PR #1041 merges. Repoint the references to
the other adopted proposals.

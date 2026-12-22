---
execution_id: 2026_12_22_21_16_34_WI_LRH_STEWARD_SNAPSHOT_REPORT_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_REPORT_REVIEW)[2026-12-22T21:16:33+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_22_20_44_26_WI_LRH_STEWARD_SNAPSHOT_REPORT
pr: https://github.com/xenotaur/logical_robotics_harness/pull/999
commit: d3c5463a8d9e109228f9499880d70bce63213df7
created_at: 2026-12-22T21:16:34+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/999
session_transcript: claude-app:b2bafd39-3d16-4de4-8a3c-d47facad7c22
---

# Summary

Address the 14 findings (1 blocking, 4 important, 9 minor) from an independent
cold-context review of PR #999 at `fb281320`, after the maintainer approved the
fixes ("Apply fixes"). Planning text only.

# Result

- **Blocking:** the work item both required and forbade listing a `done` session
  with a missing transcript as a candidate. `transcript_missing` with no judgment
  stop is now the one exception to "unknown hard stops are never a candidate",
  and a table decides every archive case.
- **Important:** hard stops are known only when `scan_status` is `ok`; the page
  and the report share one archive state, with the same "Do not archive yet"
  warning; only `folder_missing` means the folder is gone; `ask.surface` is left
  out when the scan reports `user_interrupted`.
- **Minor:** field types and edge cases for `steward_issues`, exact-match
  de-duplication of hard stops, `--scope repository` matching, `--check`
  behavior, the expected `recent_activity` stop after a wake, the missing
  transcript under Non-Goals, the second outdated note in `/lrh-session-triage`,
  and the names `render.py` must keep exporting.
- `PROP-LRH-WORK-DASHBOARD` Decisions 4 and 5 carry the matching rules.

The blocking finding and the four important ones were checked against the code
first. A synthetic scan confirmed that an interrupted question card is still
reported as a certain `open_question`, and that a missing transcript gives
`transcript_missing` with no hard stops.

# Validation

- `lrh validate`: 0 errors, 1 warning already on `main`.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-REPORT`: prompt-ready.
- The test suite was not run locally; no code changed.

# Follow-up

- An independent review of the new head is needed before merge.

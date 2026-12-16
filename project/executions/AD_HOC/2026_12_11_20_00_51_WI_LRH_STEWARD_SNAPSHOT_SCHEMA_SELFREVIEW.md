---
execution_id: 2026_12_11_20_00_51_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_SCHEMA_SELFREVIEW)[2026-12-11T20:00:43+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_05_09_08_WI_LRH_STEWARD_SNAPSHOT_SCHEMA
pr: https://github.com/xenotaur/logical_robotics_harness/pull/895
commit: 042c3ad9db47e6a35fbcd8f8ff93362528998f84
created_at: 2026-12-11T20:00:51+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/895
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

PR-mode `/lrh-self-review` of PR #895 at head `4bd85caf`, used as the
substitute review signal for `/lrh-confirm-fixes` Step 8: Copilot on this
repo does not review on push (`review_on_push: false`).

# Result

A cold-context subagent (given only the PR URL, the head SHA and the
instruction to verify every claim) rated the PR safe to merge, with five
issues in `WI-LRH-STEWARD-SNAPSHOT-SCHEMA.md`:

1. The `assigned_by` vocabulary was not listed, so the validator had no fixed
   set to check. **Re-verified directly** by the invoking session.
2. The schema doc did not have to mark fields required or optional
   (`parked.waits_on`, `parked.trigger`, `done.evidence`, `close_log_row`).
3. The depth rule was stated as a hard error in one place and a warning in
   another; a duplicate thread id was not named as an error.
4. The Decision 4 summary forbade stored aggregates without exempting the
   observed per-PR `ci` results.
5. Risk Notes still described #892 and #893 as open and did not split
   warnings (freshness, a session missing from `prs`) from errors (a dangling
   `thread.id` or `ask.locks[].pr`). Re-verified directly.

Disposition (maintainer, in session): fix all five before merging. Fixed in
commit `3c4323a7`, then a second review-response and confirm-fixes round
(`2026_12_11_05_52_49_..._REVIEW`, `2026_12_11_05_53_12_..._CONFIRM`). This
record was written at closeout on `main`, not pushed to the PR.

# Validation

- Subagent checked the cited files and line ranges against the PR head.
- CI on `4bd85caf`: all 5 checks passed.

# Follow-up

- None from this round; all five issues fixed in `3c4323a7`.

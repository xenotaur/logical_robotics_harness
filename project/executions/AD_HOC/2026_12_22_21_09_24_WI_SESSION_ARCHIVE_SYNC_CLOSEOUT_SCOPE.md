---
execution_id: 2026_12_22_21_09_24_WI_SESSION_ARCHIVE_SYNC_CLOSEOUT_SCOPE
prompt_id: PROMPT(AD_HOC:WI_SESSION_ARCHIVE_SYNC_CLOSEOUT_SCOPE)[2026-12-03T20:38:35+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1006
commit:
created_at: 2026-12-22T21:09:24+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SESSION-ARCHIVE-SYNC-CLOSEOUT-SCOPE.md
session_transcript: claude-app:db659fc7-8a81-42da-90e9-5a3b88550134
---

# Summary

Investigated LRH's session-archival/closeout workflow using the LCATS
WI-RELEASE-0037 (PR #537) closeout as a concrete case, per the human's
request to investigate and propose improvements beyond merely selecting the
correct archival backend. Filed the resulting planning work item,
`WI-SESSION-ARCHIVE-SYNC-CLOSEOUT-SCOPE`, as the recommended smallest
useful improvement the investigation identified.

# Result

Traced `lrh sessions closeout-sync` to `src/lrh/sessions_workflow.py:359-368`
(`_run_closeout_sync`, a thin wrapper over `_run_sync`) and
`src/lrh/prompt_workflow_sessions.py:667-711` (`discover_transcripts`,
which walks every project bucket under `~/.claude/projects` regardless of
`--project-root`). Confirmed against LCATS evidence (PR #534's 2,290-
transcript scan; PR #537's repeated one-off archive-sync exception, tagged
`friction=backend-mismatched-archive-sync`) that this is a design
limitation, not an installation mismatch — the installed `lrh-closeout`
skill is functionally current with canonical source. Confirmed via
`WS-SESSION-ARCHIVE-SYNC` (resolved), `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY`
(proposed, orthogonal path-safety hardening), and `WI-LRH-EXPORT-DISPATCHER`
(resolved, a different dispatcher for explicit user-requested export) that
no existing work item, proposal, branch, or session addresses scoping
closeout-sync to the sessions actually referenced by the records being
closed. Wrote and validated
`project/work_items/proposed/WI-SESSION-ARCHIVE-SYNC-CLOSEOUT-SCOPE.md`,
opened [PR #1006](https://github.com/xenotaur/logical_robotics_harness/pull/1006).

# Validation

`lrh validate`: 0 errors, 1 pre-existing unrelated warning
(`OWNER_NOT_IN_CONTRIBUTORS` on an unrelated resolved work item).

# Follow-up

The new work item depends on `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY`
(proposed), which the human asked to land first, unmodified. The weekly
scheduled sync's own fingerprint/checkpoint mechanism was identified as a
possible follow-up but explicitly deferred, per the human's direction, as
a separate future item rather than part of this one.

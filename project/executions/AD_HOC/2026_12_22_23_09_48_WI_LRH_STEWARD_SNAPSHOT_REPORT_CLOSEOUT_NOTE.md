---
execution_id: 2026_12_22_23_09_48_WI_LRH_STEWARD_SNAPSHOT_REPORT_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_REPORT_CLOSEOUT_NOTE)[2026-12-22T23:09:48+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_22_20_44_26_WI_LRH_STEWARD_SNAPSHOT_REPORT
pr: https://github.com/xenotaur/logical_robotics_harness/pull/999
commit: d3c5463a8d9e109228f9499880d70bce63213df7
created_at: 2026-12-22T23:09:48+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/999
session_transcript: claude-app:b2bafd39-3d16-4de4-8a3c-d47facad7c22
---

# Summary

Closeout note for PR #999, which filed `WI-LRH-STEWARD-SNAPSHOT-REPORT` (D7 of
the dashboard track) and amended `PROP-LRH-WORK-DASHBOARD` Decisions 4 and 5.

# Result

CHAIN-NOTE: `cycles=1; stops=1; gates=[chain-start, review-response, merge, merge]; friction=blocking review finding, then a conflict with PR #1001 after the first merge approval; self_review_rounds=3; note="The first review found a contradiction in the archive rules and stopped the run. Second merge approval was needed because resolving the conflict changed the commit."`

Four findings are still open. None is fixed in the work item, so **whoever
implements `WI-LRH-STEWARD-SNAPSHOT-REPORT` should settle them first**:

1. **Important: `transcript_missing` is not always a missing transcript.**
   `lrh steward scan` also gives that status when several files match a session
   id, and when an explicit path is wrong (`steward_scan.py` `_resolve_path`;
   `resolve_transcript_path_by_session_id`). The work item's table would then
   list a `done` session as "no transcript to scan" although transcripts exist,
   against `PROP-LRH-SESSION-STEWARD` Decision 11. Suggested fix: a separate scan
   status, such as `transcript_ambiguous`, for several matches. The table already
   blocks any status other than `ok` and `transcript_missing`.
   This is not rare: at closeout, 33 of the 284 session ids on the maintainer's
   machine matched several files. `/lrh-session-triage` passes explicit paths, so
   it affects scans by id.
2. **Minor:** the acceptance line that a session named by an issue "appears once"
   conflicts with Required Changes 2, where later issues also show its title and
   ID. Read it as: its ask is listed once.
3. **Minor:** with both the folder and the transcript gone, the table gives only
   the transcript reason. Show both.
4. **Minor:** `--check` with a `--scope` id that is not in the snapshot is
   undefined. Suggested: reject malformed values, but don't check that the id
   exists.

# Validation

- `lrh validate` after closeout: 0 errors.

# Follow-up

- `WI-LRH-STEWARD-SNAPSHOT-REPORT` stays `proposed`: this PR only filed it.
- `WI-CI-NEWER-PYTHON-TESTS` also plans a change in `steward_snapshot.py`; the
  work is different, but the two may touch the same file.
- D8 has no work item yet and needs the maintainer's separate yes.

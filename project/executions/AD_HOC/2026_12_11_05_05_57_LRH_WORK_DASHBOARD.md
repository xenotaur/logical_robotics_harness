---
execution_id: 2026_12_11_05_05_57_LRH_WORK_DASHBOARD
prompt_id: PROMPT(AD_HOC:LRH_WORK_DASHBOARD)[2026-12-11T05:02:35+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/893
commit: 5a9df85528226075af1e0640b8d32465713e71bc
created_at: 2026-12-11T05:05:57+00:00
agent: claude_app
instruction_source: project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

File the design proposal `PROP-LRH-WORK-DASHBOARD` through `/lrh-proposal`,
capturing a `/lrh-design` run that the maintainer approved on 2026-12-10/11. The
proposal is for a cross-project work dashboard (workflows → threads → Claude Code
desktop sessions) rendered from a versioned steward snapshot. Add its dashboard
track to `WS-LRH-SESSION-STEWARD` in the same PR.

# Result

- Added `project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md`
  (`status: proposed`, `implementation_status: not_started`), with nine
  decisions:
  - the thread map;
  - assignment precedence;
  - lifecycle reuse;
  - snapshot schema v1;
  - a plain private artifact over the Data type;
  - copy-only replies;
  - refresh by phase;
  - Phase 3 least-privilege refresh;
  - a shared snapshot contract.
- Amended `project/workstreams/proposed/WS-LRH-SESSION-STEWARD.md`:
  - linked the proposal in `related_design`;
  - added a scope bullet;
  - extended step 7 (`/lrh-steward-digest`) to publish the dashboard;
  - added a lettered Dashboard track D1–D4, leaving existing step numbers
    unchanged because other work items cite them;
  - added a live-refresh spike under "Later".

  Exit criteria are unchanged.
- Added the proposal to the index in `project/design/proposals/README.md`.
- Opened PR #893. No code changed. PR #892 was not touched.

The maintainer approved the design's main recommendation: a plain artifact
rendered from the snapshot instead of the Data type, with the snapshot schema
filed first. The remaining choices are recorded in the proposal's Open
Questions:
- whether quoted questions may sit in a private claude.ai artifact;
- the initial thread map;
- connecting GitHub on claude.ai;
- the Phase 3 trust level;
- vendor asks.

# Validation

- `lrh prompt check-execution --slug lrh-work-dashboard --work-item AD_HOC`:
  no prior record.
- `lrh validate`: 0 errors. The one warning, `OWNER_NOT_IN_CONTRIBUTORS` on
  the resolved `WI-LRH-DURABLE-MANUAL-RUN-STATE`, is unrelated and was already
  on main.
- Citation line numbers in the proposal were checked against `origin/main`
  at `37b17a21`.

# Follow-up

- File D1, `WI-LRH-STEWARD-SNAPSHOT-SCHEMA`, via `/lrh-work-item` (the
  maintainer has already asked for it). Then D2–D4 one at a time as each
  becomes ready.
- Land this PR with `/lrh-land`, then `/lrh-closeout` to mark this record
  landed.

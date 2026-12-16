---
execution_id: 2026_12_14_01_19_15_LRH_SIGNED_GATE_ANSWERS
prompt_id: PROMPT(AD_HOC:LRH_SIGNED_GATE_ANSWERS)[2026-12-13T19:28:27+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/921
commit: e99068fa39e23caa7bf08b844a20dc300ff08151
agent: claude-code (claude-opus-5-5)
instruction_source: project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
created_at: 2026-12-14T01:19:15+00:00
---

# Summary

Create PROP-LRH-SIGNED-GATE-ANSWERS via /lrh-proposal, orchestrated from /lrh-design, after a discussion of options for cutting the approvals the maintainer types into individual Claude desktop sessions.

# Result

Wrote the proposal (ten decisions; open questions on Decisions 2, 5 and 6) and its README entry. The design rests on a 2026-12-13 scratch-repo acceptance test in which a desktop session acted on a verified signed approval only after the maintainer's in-chat opt-in, and refused unsigned, pre-opt-in, wrong-SHA and replayed approvals. The maintainer confirmed the drafts before any file was written.

# Validation

`lrh validate` on the branch: 0 errors, 1 pre-existing warning (OWNER_NOT_IN_CONTRIBUTORS on resolved WI-LRH-DURABLE-MANUAL-RUN-STATE). Drafts were also validated in a throwaway checkout of origin/main before the confirm gate.

# Follow-up

Settle Decisions 2, 5 and 6; then file WS-LRH-SIGNED-GATE-ANSWERS steps 2-7 as work items. Draft the vendor feature request for app-attested batch approvals in the steward notes folder.

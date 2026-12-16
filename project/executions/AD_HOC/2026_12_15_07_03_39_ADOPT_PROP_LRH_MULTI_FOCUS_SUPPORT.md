---
execution_id: 2026_12_15_07_03_39_ADOPT_PROP_LRH_MULTI_FOCUS_SUPPORT
prompt_id: PROMPT(AD_HOC:ADOPT_PROP_LRH_MULTI_FOCUS_SUPPORT)[2026-12-15T07:03:27+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/936
commit: 4f2bf3db1240191f4c32fb27f39413d62962f3f5
created_at: 2026-12-15T07:03:39+00:00
agent: claude_app
instruction_source: project/design/proposals/adopted/lrh-multi-focus-support/00_proposal.md
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Adopt `PROP-LRH-MULTI-FOCUS-SUPPORT` on the human's explicit choice ("Adopt it now", question box, 2026-12-15). Its first work item, `WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE`, merged in PR #910.

# Result

Moved the proposal from `proposed/` to `adopted/` with `status: adopted`, `implementation_status: partial` and `implemented_by: [WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE]`. Updated the README proposal index (removed the Proposed entry, added an Adopted entry in alphabetical position). Repointed the three live references to the old path in `WS-LRH-FOCUS-MODEL`, `WI-LRH-FOCUS-STATUS-SEMANTICS` and the resolved `WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE`, and rewrote the workstream's Deferred paragraph, which still called adoption an open decision. Historical execution records that cite the old path were left unchanged.

# Validation

- `lrh validate`: 0 errors, 1 warning (`OWNER_NOT_IN_CONTRIBUTORS` on the unrelated `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh design organize`: "Design proposals already organized."
- `scripts/format --check --diff` and `scripts/lint`: pass. `scripts/test`: 2904 tests, OK.
- `lrh work-items readiness WI-LRH-FOCUS-STATUS-SEMANTICS`: `prompt_ready: yes`.

# Follow-up

- Adoption does not by itself change `design.md`, `humans.md` or `precedence_semantics.md`; the proposal says those edits follow adoption, and the singular-focus statements stay until a decision on several active foci.
- Next work item: `WI-LRH-FOCUS-STATUS-SEMANTICS`. Land this PR, then `/lrh-closeout` updates this record.

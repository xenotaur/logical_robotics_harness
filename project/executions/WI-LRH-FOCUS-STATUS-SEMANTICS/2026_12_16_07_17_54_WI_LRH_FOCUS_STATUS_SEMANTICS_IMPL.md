---
execution_id: 2026_12_16_07_17_54_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL
prompt_id: PROMPT(WI-LRH-FOCUS-STATUS-SEMANTICS:WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL)[2026-12-16T04:56:07+00:00]
work_item: WI-LRH-FOCUS-STATUS-SEMANTICS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/947
commit: c2998286bb15b058afd8735080826a10164adcda
created_at: 2026-12-16T07:17:54+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-FOCUS-STATUS-SEMANTICS.md
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Implemented WI-LRH-FOCUS-STATUS-SEMANTICS via /lrh-execute: a current focus whose status is not `active` is no active focus, through one shared rule. Opened PR #947.

# Result

Added `is_active_focus_status` in `control/models.py` and used it in core state, the precedence resolver (all three runtime cases), the focus-scoped snapshot and the dashboard project summary (which labels the title with the status). The snapshot now compares focus values without quotes or trailing comments. Updated `precedence_semantics.md` with the resolver and tests in one change, `design.md` section 15.1, `precedence-model.md`, and the `lrh-work-remains` reference with its four generated copies.

Found: `project_summary_from_core_state` has no production caller, so the dashboard part of the work item is not user-visible, and earlier statements (the proposal and PR #910) that the dashboard count and status were user-visible effects were wrong.

Run decisions: the work item lists `merge_pr` under forbidden_actions; the human approved treating their merge-gate approval as a run-scoped override. Added `control/models.py` beyond the work item's expected files, as stated in the approved run plan.

# Validation

- Python 3.11.15, ruff 0.15.12, black 26.3.1.
- `scripts/format --check --diff` and `scripts/lint`: pass. `scripts/test`: 2994 tests, OK. `lrh validate`: 0 errors, 1 pre-existing warning.
- Skill mirror sync tests: OK.
- Diff-mode self-review before the first push (see the `_SELFREVIEW` record).

# Follow-up

- /lrh-land: review-response, confirm-fixes, merge gate, closeout (resolve the work item).
- After it lands, `WS-LRH-FOCUS-MODEL` has no unresolved work items; its last exit criterion still requires the deferred decisions to be scheduled or dropped.

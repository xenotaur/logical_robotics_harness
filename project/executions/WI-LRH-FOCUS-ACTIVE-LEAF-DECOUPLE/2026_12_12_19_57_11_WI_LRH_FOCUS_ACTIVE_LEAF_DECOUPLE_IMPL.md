---
execution_id: 2026_12_12_19_57_11_WI_LRH_FOCUS_ACTIVE_LEAF_DECOUPLE_IMPL
prompt_id: PROMPT(WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE:WI_LRH_FOCUS_ACTIVE_LEAF_DECOUPLE_IMPL)[2026-12-12T03:03:25+00:00]
work_item: WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/910
commit: c4fedcf4a6890100de47a9c4c1484539c84b5152
created_at: 2026-12-12T19:57:11+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE.md
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Implemented WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE via /lrh-execute: `WorkItemState.is_active_leaf` no longer requires the work item to link to the current focus. Opened PR #910.

# Result

One-line behaviour change in `src/lrh/core_state.py` (`_work_item_states`), with a comment saying why; `is_current_focus_related` is unchanged. Four tests added: an unlinked active leaf in core state, the serve payload's `active_leaves` agreeing with `active_leaf_ids` and including it in the ready list, the dashboard count and operational status, and a guard for the children clause. Three of them failed against the previous code for the expected reason.

Second-order effects (intended, per the work item's risk notes): the serve ready list and card counts, the per-item `is_active_leaf` in the workbench payload, and the dashboard operational status now include active work not linked to the current focus.

Flaw found in the work item: its criterion "an active work item that has children is still excluded" cannot be reached from project files, because only workstreams can be planning parents. Tested by injecting a child into the planning index.

Run decisions: the work item lists `merge_pr` under forbidden_actions; the human approved treating their merge-gate approval as a run-scoped override. Branch and slug carry an `-impl` suffix to avoid colliding with the creation record.

# Validation

- `scripts/version tools`: Python 3.11.15, ruff 0.15.12, black 26.3.1.
- `scripts/format --check --diff` and `scripts/lint`: pass.
- `scripts/test` on the tree merged with `main`: 2634 tests, OK.
- `lrh validate`: 0 errors, 1 pre-existing warning on an unrelated resolved work item.
- Diff-mode self-review before the first push: no P1/P2 (see the `_SELFREVIEW` record).

# Follow-up

- /lrh-land: review-response, confirm-fixes, merge gate, closeout (resolve the work item).
- `WI-LRH-FOCUS-STATUS-SEMANTICS` is unblocked once this work item is resolved.

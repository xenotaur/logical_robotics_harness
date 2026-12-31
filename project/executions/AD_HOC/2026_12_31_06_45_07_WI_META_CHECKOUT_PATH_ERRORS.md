---
execution_id: 2026_12_31_06_45_07_WI_META_CHECKOUT_PATH_ERRORS
prompt_id: PROMPT(AD_HOC:WI_META_CHECKOUT_PATH_ERRORS)[2026-12-31T06:33:37+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1028
commit:
created_at: 2026-12-31T06:45:07+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-META-CHECKOUT-PATH-ERRORS.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

Created work item `WI-META-CHECKOUT-PATH-ERRORS`: report unreadable checkouts
correctly in `lrh meta` and `lrh serve` on every Python version.

# Result

Added `project/work_items/proposed/WI-META-CHECKOUT-PATH-ERRORS.md` and opened
https://github.com/xenotaur/logical_robotics_harness/pull/1028. Planning only.

The owner asked for an item covering two follow-ups from PR 1018. Probing the
first one showed that a single bad record drops `/meta` on Python 3.11, so the
draft added that. The owner approved the full draft before it was written.

# Validation

- `lrh validate`: 0 errors, and 1 warning that is already on `main`.
- `lrh work-items readiness`: prompt ready, no warnings.
- The behavior in the item was probed on macOS with Python 3.11.16 and 3.14.6.

# Follow-up

The item is not implemented. The `lrh steward threads validate` crash stays
unfiled and is listed as a non-goal.

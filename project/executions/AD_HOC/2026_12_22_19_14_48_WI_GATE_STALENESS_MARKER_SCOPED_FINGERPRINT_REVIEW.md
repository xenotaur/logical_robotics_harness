---
execution_id: 2026_12_22_19_14_48_WI_GATE_STALENESS_MARKER_SCOPED_FINGERPRINT_REVIEW
prompt_id: PROMPT(AD_HOC:WI_GATE_STALENESS_MARKER_SCOPED_FINGERPRINT_REVIEW)[2026-12-22T19:08:20+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_19_21_57_55_WI_GATE_STALENESS_MARKER_SCOPED_FINGERPRINT
pr: https://github.com/xenotaur/logical_robotics_harness/pull/978
commit: 7051a5a23a5fc6583aefc1d619be5246d4a6c954
created_at: 2026-12-22T19:14:48+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/978
session_transcript: claude-app:23a15fdd-6d6c-4d84-a7be-960a54769157
---

# Summary

Addressed the one Copilot review comment on PR #978: the draft hashing design could not detect relocating an intact marked block, contrary to its acceptance criterion.

# Result

Fixed. The acceptance criteria (both copies), Required Changes item 1 and Risk Notes now say the hash covers region contents, boundaries and order, not line positions, and that moving an intact block reads fresh. Nothing was skipped.

# Validation

`scripts/test`: 3056 tests OK. `scripts/lint` and `scripts/format --check`: exit 0. `lrh validate`: 0 errors, 1 pre-existing warning. `lrh work-items readiness`: prompt_ready yes. `scripts/version tools` reported pyright not installed.

# Follow-up

None deferred. The user answered "Skip" to adding the work item to WS-INVOCATION-AND-GATE-RESET's `work_items:` list, which the creation record still describes as pending.

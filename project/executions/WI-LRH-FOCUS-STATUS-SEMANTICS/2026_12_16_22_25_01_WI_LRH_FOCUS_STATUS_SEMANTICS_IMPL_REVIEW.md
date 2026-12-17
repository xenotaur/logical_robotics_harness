---
execution_id: 2026_12_16_22_25_01_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_REVIEW
prompt_id: PROMPT(WI-LRH-FOCUS-STATUS-SEMANTICS:WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_REVIEW)[2026-12-16T22:09:15+00:00]
work_item: WI-LRH-FOCUS-STATUS-SEMANTICS
status: landed
rerun_of: 2026_12_16_07_17_54_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/947
commit: c2998286bb15b058afd8735080826a10164adcda
created_at: 2026-12-16T22:25:01+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/947
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Review-response round on PR #947 via /lrh-land Step 4: one open thread from copilot-pull-request-reviewer on `snapshot_cli.py`.

# Result

Fixed, nothing skipped. The thread reported that valid YAML such as a folded `status: >-` or an escaped string read as non-active in the snapshot, disagreeing with core state. Reproduced before fixing. The snapshot now reads focus and work-item values with the control-plane parser, as the loader does, falls back to the summary parser with quote stripping only for invalid YAML, and compares ids as text so a numeric id still matches. Tests added for the folded, escaped and numeric cases. The thread is left for /lrh-confirm-fixes to resolve.

# Validation

- `scripts/format --check --diff` and `scripts/lint`: pass. `scripts/test`: 2996 tests, OK. `lrh validate`: 0 errors, 1 pre-existing warning.
- The folded, escaped and invalid-YAML reproductions all filter correctly after the fix.

# Follow-up

- /lrh-confirm-fixes: verify against the pushed diff and resolve the thread.

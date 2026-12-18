---
execution_id: 2026_12_18_03_40_07_WI_LRH_STEWARD_DASHBOARD_POLISH_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_DASHBOARD_POLISH_REVIEW)[2026-12-18T03:40:03+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_22_03_06_WI_LRH_STEWARD_DASHBOARD_POLISH
pr: https://github.com/xenotaur/logical_robotics_harness/pull/968
commit: 827e987a849575a9b8a15f6c6877199caa83be1e
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/968
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
created_at: 2026-12-18T03:40:07+00:00
---

# Summary

Review-response round for PR #968 (filing `WI-LRH-STEWARD-DASHBOARD-POLISH` and `-REFRESH`), run inline by `/lrh-land`. Copilot left two findings; both were re-verified against the code and fixed.

# Result

1. Scan PRs without a state (thread r4969898058). `steward_scan.py` keeps a PR with `state: null` when the GitHub lookup fails, or `NOT_FOUND`, and `steward_snapshot.py` requires a text state. The polish work item now skips such entries with a `scan_pr_no_state` warning (acceptance, Required Change 3) and requires tests for both cases; the Decision 4 amendment in `PROP-LRH-WORK-DASHBOARD` says they are left out.
2. Offers missed by Untriaged signals (thread r4969898128). `_open_offer` reports a closing question ending in `?` as `open_offer`. The Untriaged signals block now takes both `open_question` and `open_offer` hard stops (acceptance, Required Change 7, Decision 5 amendment).

`WI-LRH-STEWARD-DASHBOARD-REFRESH` is unchanged.

# Validation

- `lrh validate`: 0 errors.

# Follow-up

- Resolve both threads in confirm-fixes.

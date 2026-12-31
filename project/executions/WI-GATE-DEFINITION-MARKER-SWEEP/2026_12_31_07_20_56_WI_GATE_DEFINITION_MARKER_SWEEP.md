---
execution_id: 2026_12_31_07_20_56_WI_GATE_DEFINITION_MARKER_SWEEP
prompt_id: PROMPT(WI-GATE-DEFINITION-MARKER-SWEEP:WI_GATE_DEFINITION_MARKER_SWEEP)[2026-12-31T06:58:09+00:00]
work_item: WI-GATE-DEFINITION-MARKER-SWEEP
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1032
commit: 3d20c5f23cdeeee1abcf082289cf52f524ec41df
created_at: 2026-12-31T07:20:56+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-GATE-DEFINITION-MARKER-SWEEP.md
session_transcript: claude-app:884c40e4-15f9-406b-a36f-24a66ca3029c
---

# Summary

Implementation of WI-GATE-DEFINITION-MARKER-SWEEP: mark unmarked gate text in the watched skill files.

# Result

Added GATE-DEFINITION marker lines to the 11 watched files and their mirrors, covering the audit inventory plus passages found in review, and added anchor tests to tests/gate_staleness_test.py. Opened PR #1032, whose body lists the gate-like passages left unmarked with reasons.

# Validation

scripts/test: 3398 tests OK before the rebase onto origin/main; tests.gate_staleness_test: 46 OK after it. scripts/format --check and scripts/lint clean (ruff 0.15.12). lrh validate: 0 errors, 1 pre-existing warning. Removing any one marked region (116) failed the new test.

# Follow-up

Re-confirm and re-stamp chain defaults after merge; reinstall user-scope skills first. Then the block on WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT can be cleared.

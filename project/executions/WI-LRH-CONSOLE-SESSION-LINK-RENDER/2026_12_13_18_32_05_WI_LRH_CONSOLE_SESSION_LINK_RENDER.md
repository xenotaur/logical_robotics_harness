---
execution_id: 2026_12_13_18_32_05_WI_LRH_CONSOLE_SESSION_LINK_RENDER
prompt_id: PROMPT(WI-LRH-CONSOLE-SESSION-LINK-RENDER:WI_LRH_CONSOLE_SESSION_LINK_RENDER)[2026-12-12T19:42:52+00:00]
work_item: WI-LRH-CONSOLE-SESSION-LINK-RENDER
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/919
commit: 55d8cfea0f7ac350c2a4cf0e6966c0a00bcb69cf
created_at: 2026-12-13T18:32:05+00:00
agent: claude_app
session_transcript: claude-app:d71d7175-7d16-4509-8b96-cdbaa1e937b5
instruction_source: project/work_items/proposed/WI-LRH-CONSOLE-SESSION-LINK-RENDER.md
---

# Summary

TODO: Briefly summarize the intended prompt-driven work.

# Result

TODO: Fill in what happened.

# Validation

TODO: List tests or checks run.

# Follow-up

TODO: List deferred work.

## Implementation

- Read-only "Execution records" section on the project work item page.
- `load_work_item_records` with a text pre-filter in `load_execution_records`
  (not in the work item's file list; about 1.1 s per page view down to 0.15 s).
- Settings label, docs and click-check evidence
  (`project/evidence/EV-LRH-CONSOLE-SESSION-LINK-CLICK.md`).

## Validation

ruff 0.15.12, black 26.3.1. `scripts/format --check --diff`, `scripts/lint`,
`scripts/test` (2643 tests), `lrh validate` (0 errors, 1 existing warning),
`apps/desktop/scripts/run fmt --check`, `lint`, `test`: all passed. The desktop
checks ran before the last Python-only test edits. The owner's click check
passed.

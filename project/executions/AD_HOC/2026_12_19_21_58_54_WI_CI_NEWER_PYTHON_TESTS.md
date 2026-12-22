---
execution_id: 2026_12_19_21_58_54_WI_CI_NEWER_PYTHON_TESTS
prompt_id: PROMPT(AD_HOC:WI_CI_NEWER_PYTHON_TESTS)[2026-12-18T22:00:35+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/979
commit: 35992c6f95056885db6f94245722192e55ddf004
created_at: 2026-12-19T21:58:54+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CI-NEWER-PYTHON-TESTS.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

Filed `WI-CI-NEWER-PYTHON-TESTS` through `/lrh-work-item`, as a follow-up to
PR 964. It covers a Python 3.14 CI test job, the two tests that fail on 3.14,
and two small `lrh serve` nits.

# Result

- Created `project/work_items/proposed/WI-CI-NEWER-PYTHON-TESTS.md`.
- Opened https://github.com/xenotaur/logical_robotics_harness/pull/979.
- The owner approved the full draft before it was written ("Write it").

# Validation

- `lrh validate`: 0 errors. The 1 warning is already on `main`.
- `lrh work-items readiness WI-CI-NEWER-PYTHON-TESTS`: ready.
- The item is based on a full test run on Python 3.14.6 (macOS, `main` at
  `e32e6141`): 3056 tests, 2 failures.

# Follow-up

- Land the planning PR, then implement the work item.
- No workstream is linked. `WS-LRH-CONSOLE-LOCAL-DOGFOOD` was named as an
  alternative in the draft.

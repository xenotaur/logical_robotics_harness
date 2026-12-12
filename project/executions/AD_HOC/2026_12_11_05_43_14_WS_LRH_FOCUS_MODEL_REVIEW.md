---
execution_id: 2026_12_11_05_43_14_WS_LRH_FOCUS_MODEL_REVIEW
prompt_id: PROMPT(AD_HOC:WS_LRH_FOCUS_MODEL_REVIEW)[2026-12-05T02:15:56+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_11_14_01_43_14_WS_LRH_FOCUS_MODEL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/875
commit: 43099c34fbd12f6e3594d841dd1761d2bfae10ed
created_at: 2026-12-11T05:43:14+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/875
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Review-response round on PR #875 (WS-LRH-FOCUS-MODEL and two work items) via /lrh-land Step 4: one open thread from copilot-pull-request-reviewer.

# Result

Fixed, nothing skipped. The thread reported that a fenced `bash` block in `## Validation` yields no validation commands, because `_extract_bullets` (`src/lrh/assist/work_item_prompt_core.py`) reads only `- ` bullets, so prompt generation fails. Confirmed before fixing: both work items reported `prompt_ready: no` with the single blocker `missing Validation commands`. Replaced the fenced block with a bullet list of the same five commands in `WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE` and `WI-LRH-FOCUS-STATUS-SEMANTICS`. Both now report `prompt_ready: yes`. The thread is left for /lrh-confirm-fixes to resolve.

# Validation

- `lrh work-items readiness` for both work items: `prompt_ready: yes`, no blockers.
- `scripts/format --check --diff`, `scripts/lint`, `scripts/test` (exit 0) and `lrh validate` (0 errors, 0 warnings), with the LRH conda env first on PATH and PYTHONPATH=src.

# Follow-up

- /lrh-confirm-fixes: verify the fix against the pushed diff and resolve the thread.
- The authoring path produced work items that failed readiness without `lrh validate` noticing; running `lrh work-items readiness` on new work items before opening a PR would catch it.

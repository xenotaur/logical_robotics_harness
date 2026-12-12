---
execution_id: 2026_12_11_05_50_29_WS_LRH_FOCUS_MODEL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WS_LRH_FOCUS_MODEL_SELFREVIEW)[2026-12-11T05:50:29+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_11_14_01_43_14_WS_LRH_FOCUS_MODEL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/875
commit: 43099c34fbd12f6e3594d841dd1761d2bfae10ed
created_at: 2026-12-11T05:50:29+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/875
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

PR-mode /lrh-self-review of PR #875 at head `4edc2354`, dispatched from /lrh-land Step 5 as a substitute review signal: no automatic review covered this head (Codex and Copilot reviewed `bff6e894` only). Cold-context general-purpose subagent, report-only.

# Result

Verdict: safe to merge as-is; no P1, nothing blocking. One P2 and three P3.

- P2 (re-verified by the invoking session): `WI-LRH-FOCUS-STATUS-SEMANTICS` and workstream exit criterion 2 omit the dashboard, which proposal Decision 3 names as a consumer of the focus-status rule. `src/lrh/ux/dashboard.py:377` (`project_summary_from_core_state`) shows the focus title with no status check, and `dashboard.py` is not in `artifacts_expected`.
- P3: workstream exit criterion 2 requires tests for core state, resolver and snapshot, but the work item's acceptance criteria require tests only for the resolver cases.
- P3: the decoupling work item's risk notes omit that `active_leaf_work_items` also drives `execution.ready_work_items` in `serve.py` and the dashboard operational status, so both change.
- P3: `src/lrh/skills/lrh-work-remains/references/grounding-sources.md` describes the current focus-id snapshot filtering and will go stale after the status-semantics work; it is not listed in that work item.

The reviewer confirmed the other `file:line` cites and listed paths, and that both work items report `prompt_ready: yes`.

# Validation

- Top finding re-read directly in `dashboard.py` and the proposal's Decision 3.
- The review edited and pushed nothing.

# Follow-up

Human decision at the /lrh-land merge gate: fix the findings first, verify them directly, and run no further review round.

- P2 and the three P3 findings were all fixed in the commit that carries this record, and verified directly rather than by another review pass:
  - `WI-LRH-FOCUS-STATUS-SEMANTICS` and workstream exit criterion 2 now include the dashboard project summary (`dashboard.py:377`); the work item adds a required change, an acceptance criterion and `dashboard.py` plus `dashboard_test.py` to `artifacts_expected`.
  - Per-consumer tests (core state, dashboard, snapshot, resolver) are now an acceptance criterion; the work item's parsed acceptance criteria went from 5 to 7.
  - `WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE` risk notes now name `_execution_summary` (`serve.py:3566`), the card counts (`serve.py:1661`) and `_has_active_work` (`dashboard.py:549`); each cite was read before writing.
  - The stale `lrh-work-remains` reference is now a required change and an `artifacts_expected` entry, with its three rendered copies.
- One of my own new cites was wrong on first write (the meta card appends the status at `serve.py:1640-1641`, not near line 2220) and was corrected during the direct verification.
- Both work items still report `prompt_ready: yes`; `lrh validate` 0 errors, 0 warnings; `scripts/lint` and `scripts/format --check` pass.
- No-progress review-cap counter: this round surfaced a genuine finding, so it stays at 0.

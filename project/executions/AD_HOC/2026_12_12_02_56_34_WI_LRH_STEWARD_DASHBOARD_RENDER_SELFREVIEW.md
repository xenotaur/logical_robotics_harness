---
execution_id: 2026_12_12_02_56_34_WI_LRH_STEWARD_DASHBOARD_RENDER_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_DASHBOARD_RENDER_SELFREVIEW)[2026-12-12T02:56:33+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_01_21_38_WI_LRH_STEWARD_DASHBOARD_RENDER
pr: https://github.com/xenotaur/logical_robotics_harness/pull/902
commit: 9fc77728053ae0609cbb4702c6367155562128fd
created_at: 2026-12-12T02:56:34+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/902
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

PR-mode `/lrh-self-review` of PR #902 at head `3d8cf1ef` (after the
review-response fixes), as the substitute review signal: Copilot does not
re-review on push here.

# Result

The cold-context subagent rated the PR safe to merge, with no blocking
findings. It confirmed the three Copilot threads are fixed and that every D1
field, vocabulary, function and path the work items cite exists. The
maintainer chose to merge and fold these into the D2 and D3 plan gates.

Non-blocking (D2):

1. Needs-you grouping has no rule for a session matching several groups or
   none, so "every waiting session appears in exactly one group" is not
   guaranteed. Re-verified directly: a waiting session with `ask.kind: moot`,
   `gate: question` and `task_done: false` validates clean and fits no group.
   Fix: first match in the listed order, plus a fallback by `ask.kind`.
2. No rule for a waiting session without `verified` (optional in D1). Safe
   default: mark it "check before sending".
3. The Needs-you sub-order follows the action-batch mapping, not Decision 5's
   list (which puts moot close-outs last); acknowledge or reorder.

Nits: allow same-page `#fragment` links; use plain `html.escape` for exact
titles and questions, not pr-brief's `inline()` markup; D3 should name
`session_facts_valid.json` in its fixtures; D3 should state that rule 4
dedupes candidate roots, the case rule for work items and workstreams, the
facts finding codes, the default `--format`, and whether the report's
`threads`/`facts` keys are paths; the CLI doc headings use backticks.

# Validation

- Top finding (1) re-verified by the invoking session with
  `validate_snapshot`.
- PR CI on `3d8cf1ef`: 5/5 passed.

# Follow-up

- Fold D2 items into `/lrh-execute WI-LRH-STEWARD-DASHBOARD-RENDER`'s plan
  gate, and D3 items into `/lrh-execute WI-LRH-STEWARD-THREADS-RESOLVE`'s.

---
execution_id: 2026_12_14_18_40_34_WI_WORK_ITEM_BLOCKED_STATE_EXPRESSIVENESS
prompt_id: PROMPT(WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS:WI_WORK_ITEM_BLOCKED_STATE_EXPRESSIVENESS)[2026-12-13T19:30:23+00:00]
work_item: WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/923
commit: 554965855231e04881b8b4bf8bacb5be91484a41
created_at: 2026-12-14T18:40:34+00:00
agent: claude-code
instruction_source: project/work_items/proposed/WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS.md
session_transcript: claude-app:2e2157c5-d200-46fd-9e8c-eca6db4c25d6
---

# Summary

Implemented WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS via `/lrh-execute`
(inline `/lrh-implement`), PR #923, commit `55496585`. Option (a) from
`project/design/open_prerequisite_closing_questions.md` D1: relax the
active-only blocking rule.

# Result

- `src/lrh/control/work_item_policy.py`: `blocked: true` is valid when status
  is `proposed` or `active` (`BLOCKABLE_WORK_ITEM_STATUSES`); still an error on
  terminal or invalid statuses; reason rules unchanged.
- `src/lrh/assist/work_item_prompt_core.py`: `ParsedWorkItem.blocked_reason`;
  the readiness blocking reason is `work item is marked blocked: <reason>`
  (generic text when no reason).
- Docs: `design.md` (attribute text, invariant 3), `repository_spec.md`,
  `work-item-schema.md` (+ `.claude/`, `.agents/`, `.gemini/plugins/lrh/`,
  `plugins/lrh/` copies, regenerated), `project/work_items/README.md`,
  `README.md`; a "relaxed since" note in the design note.
- Tests: policy (proposed/active valid; resolved/abandoned invalid; missing
  and blank reason) and readiness (synthetic proposed item blocked on an open
  decision reports not ready with the reason; generic fallback; unblocked).
- `validator.py` unchanged by design (`blocked_by` stays work-item-only).
- No real work item marked blocked.

# Validation

- `scripts/test --log`: pass. `scripts/lint`: pass.
- `lrh validate`: 0 errors, 1 warning that predates this PR.
- `lrh skills check --local --target all --source current-repo`: no drift.
- Readiness regression: all 60 proposed work items keep their verdicts (two
  baseline items were resolved on main by PRs #909 and #915 meanwhile).
- Diff-mode self-review: no blocking findings; in-scope fixes applied
  (`2026_12_14_18_40_03_WI_WORK_ITEM_BLOCKED_STATE_EXPRESSIVENESS_SELFREVIEW`).

# Follow-up

- `WI-LOCAL-AGENT-002.md:178-179` prose still cites the old rule (owner's call).
- Readiness recommends `lrh request ready-work-item` for a blocked item;
  a multi-line `blocked_reason` would break the markdown list.
- Next in order: `WI-EXECUTE-BLOCKED-WI-STOP`.

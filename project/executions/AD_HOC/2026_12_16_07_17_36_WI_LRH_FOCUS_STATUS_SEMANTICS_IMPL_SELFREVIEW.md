---
execution_id: 2026_12_16_07_17_36_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_SELFREVIEW)[2026-12-16T07:17:36+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_16_07_17_54_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/947
commit: c2998286bb15b058afd8735080826a10164adcda
created_at: 2026-12-16T07:17:36+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-FOCUS-STATUS-SEMANTICS.md
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

Diff-mode /lrh-self-review of the WI-LRH-FOCUS-STATUS-SEMANTICS implementation before its first push, dispatched to a cold-context general-purpose subagent, report-only.

# Result

No P1. One P2 and several P3; the subagent judged the diff to plausibly satisfy the work item.

- P2 (reproduced, fixed): the first implementation read frontmatter with the strict parser and fell back to the summary parser, which keeps quotes, so an invalid-YAML focus with `status: "active"` read as non-active. Replaced by keeping the original parser and stripping quotes and trailing comments from the compared values; a test covers the invalid-YAML case. This also removed unrequested parsing changes (numeric ids, inline lists).
- P3 (fixed): the precedence-model doc said the dashboard shows the labelled title (no production caller) and that the resolver keeps every work item in scope (guardrails and runtime narrowing still apply); a stale line cite in the edited skill reference was dropped.
- P3 (confirmed, not changed): `project_summary_from_core_state` has no production caller, so the dashboard change required by the work item is not user-visible. `PromptRenderingInputs` still carries a paused focus; nothing reads it, and the decision record now says "every consumer that acts on it".

# Validation

- P2 reproduced before and after the fix. Full `scripts/test` after the fixes: 2994 tests, OK; `lrh validate` 0 errors.

# Follow-up

- State the dashboard labelling choice and the no-production-caller fact in the PR.

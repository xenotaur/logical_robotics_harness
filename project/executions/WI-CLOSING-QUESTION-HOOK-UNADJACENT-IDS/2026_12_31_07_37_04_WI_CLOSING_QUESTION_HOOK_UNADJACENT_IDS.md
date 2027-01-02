---
execution_id: 2026_12_31_07_37_04_WI_CLOSING_QUESTION_HOOK_UNADJACENT_IDS
prompt_id: PROMPT(WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS:WI_CLOSING_QUESTION_HOOK_UNADJACENT_IDS)[2026-12-31T07:13:51+00:00]
work_item: WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1036
commit: da08692581758a256afad616af71c33a05be9958
created_at: 2026-12-31T07:37:04+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS.md
session_transcript: claude-app:fe0ce6ad-78fb-46be-a6d1-64776d19d86a
---

# Summary

Implemented `WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS`: the closing-question
hook's fallback for a work-item ID not written directly after the command.

# Result

Changed the hook, its tests, CLI help, how-to, CLI reference, design note D5
and the backlog. Run under `/lrh-execute`; its approved run plan satisfied the
implement confirm gate with no material divergence.

# Validation

`scripts/format --check --diff` and `scripts/lint` clean; `scripts/test` 3418
tests pass; `lrh validate` 0 errors, 1 pre-existing warning. pyright is not
installed.

# Follow-up

The work item is resolved at closeout.

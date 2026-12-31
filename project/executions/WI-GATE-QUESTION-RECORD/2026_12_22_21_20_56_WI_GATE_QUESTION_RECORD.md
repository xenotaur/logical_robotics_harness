---
execution_id: 2026_12_22_21_20_56_WI_GATE_QUESTION_RECORD
prompt_id: PROMPT(WI-GATE-QUESTION-RECORD:WI_GATE_QUESTION_RECORD)[2026-12-22T20:52:25+00:00]
work_item: WI-GATE-QUESTION-RECORD
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1012
commit: d65b74ddd87c161fe1791185a9796630a5b431f6
created_at: 2026-12-22T21:20:56+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-GATE-QUESTION-RECORD.md
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
---

# Summary

Implement WI-GATE-QUESTION-RECORD via /lrh-execute: gate question record schema, canonical plan hash, `lrh approval publish` and `list`, Step 6 reply sets, and the steward snapshot `question_record` field.

# Result

Opened PR #1012 (implementation commit 0060685b). Added src/lrh/approval/question_record.py, the CLI wiring in src/lrh/cli/main.py, docs/reference/schemas/gate-question-record.md, docs/reference/cli/approval.md, the optional ask.question_record field and its check, and tests. No SKILL.md changed; no gate publishes or accepts anything yet.

Beyond the work item's text, all noted in the PR: the plan has `blocked_updates`, because /lrh-land Step 6 now previews blocked_reason edits; every structured value must appear in plan.text; hidden characters are refused; proposals need a workstream closeout; expiry is capped at 24 hours. Files outside artifacts_expected were listed in the run plan approved at the /lrh-execute gate. Prior-art check present in the work item.

# Validation

ruff 0.15.12, black 26.3.1, Python 3.11.8. Full suite 3329 tests passed, run as four parallel scripts/test parts and checked against the discovered count. `lrh validate` 0 errors, 1 pre-existing warning. `scripts/format --check --diff` and `scripts/lint` clean.

# Follow-up

WI-DEC-SIGNED-GATE-ANSWERS makes /lrh-land publish records and withdraw them (delete the file) when the plan changes.

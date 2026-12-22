---
execution_id: 2026_12_20_01_38_22_STEWARD_OPTION_C_AMENDMENTS
prompt_id: PROMPT(AD_HOC:STEWARD_OPTION_C_AMENDMENTS)[2026-12-20T01:30:59+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/982
commit: f7e2f4b9fa10852c6513227c6d9478de1b3d702a
created_at: 2026-12-20T01:38:22+00:00
agent: claude_app
instruction_source: 'ad-hoc: amend the steward proposals and workstream with the six Option C decisions adopted 2026-12-19'
session_transcript: claude-app:b2bafd39-3d16-4de4-8a3c-d47facad7c22
---

# Summary

Amend `PROP-LRH-SESSION-STEWARD`, `PROP-LRH-WORK-DASHBOARD` and
`WS-LRH-SESSION-STEWARD` with the six "Option C" decisions the maintainer
adopted on 2026-12-19. Planning documents only.

# Result

- Session steward: triage and digest are read-only and need no run; message
  rules and the typed `--ask`; bulk waking only when archiving; new Decision 11
  for `/lrh-steward-archive`.
- Work dashboard: `steward_issues`, `ask.surface`, carried judgments, the
  Markdown report with sections and scope, one order for report and page; steps
  D7 and D8.
- Workstream: steps 6, 6a, 6b and 7 rewritten, D7 and D8 added, six version-1
  skills in the exit criteria.
- The maintainer approved the plan in chat after seeing the document-by-document
  list of changes ("Open the PR").
- Prior-art check: no duplicate. `WI-LRH-STEWARD-GATE-NUDGES` overlaps on the
  message step; the amendment says it should share that step.

# Validation

- `lrh validate`: 0 errors, 1 existing warning (`WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `scripts/format --check --diff` and `scripts/lint`: pass (black 26.3.1,
  ruff 0.15.12, Python 3.11.15).
- `scripts/test`: 3,083 tests pass. The run overlapped the last wording edits to
  the three documents; `lrh validate` was rerun after them.

# Follow-up

- File work items one at a time after this lands, starting with D7.
- `lrh-signed-gate-answers/00_proposal.md:48` cites the steward proposal by line
  number, which this change shifts. It also names Decision 4, so it still reads
  correctly.
- The session-alias line for `project/sessions/index.jsonl` is left to closeout.

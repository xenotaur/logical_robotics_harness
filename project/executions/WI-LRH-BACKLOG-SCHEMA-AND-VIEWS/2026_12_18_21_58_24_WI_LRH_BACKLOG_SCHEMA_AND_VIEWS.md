---
execution_id: 2026_12_18_21_58_24_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS
prompt_id: PROMPT(WI-LRH-BACKLOG-SCHEMA-AND-VIEWS:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS)[2026-12-17T18:42:31+00:00]
work_item: WI-LRH-BACKLOG-SCHEMA-AND-VIEWS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/973
commit: f089fe2eda52d3b571781afe3f2cb26caa0b7804
created_at: 2026-12-18T21:58:24+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BACKLOG-SCHEMA-AND-VIEWS.md
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Implemented `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`, the read side of
`PROP-LRH-PER-FILE-BACKLOG` (Decisions 2-7), through `/lrh-execute` with
`/lrh-implement` inlined.

# Result

Opened PR #973:

- `src/lrh/control/backlog.py`: the rules shared by the validator and the
  commands (entry checks, `related:` bare check and classifier, bucket
  layout, legacy candidate walk, pointer-stub test and exempt marker).
- `src/lrh/control/validator.py`: runs the Decision 7 checks only when
  `project/backlog/` exists.
- `src/lrh/backlog_workflow.py` and `src/lrh/cli/main.py`: read-only
  `lrh backlog list` and `lrh backlog search`.
- `docs/reference/schemas/backlog-entry.md`,
  `docs/reference/cli/backlog.md`, their index links, and a note in
  `docs/reference/cli/validate.md`.
- Tests for the core module, the validator, the commands and the CLI wiring.

Differences from the plan approved at the chain gate:

- The branch is `xenotaur/feat/wi-lrh-backlog-schema-and-views-impl`. The
  approved name was the branch of the merged PR #908, which created this work
  item, so the work moved to a new branch from `origin/main` before the first
  push.
- `docs/reference/cli/validate.md` was also edited, to mention the new checks.

`src/lrh/control/backlog.py` and `tests/control_tests/backlog_test.py` are
not in the work item's file list; both were in the approved plan.

Prior-art check: present in the work item.

# Validation

Run on `a52ab07d`:

- `scripts/test`: 3,159 tests pass.
- `scripts/format --check --diff` and `scripts/lint`: clean (Python 3.11.8,
  ruff 0.15.12, black 26.3.1).
- `lrh validate`: 0 errors, 1 warning that predates this change
  (`OWNER_NOT_IN_CONTRIBUTORS`).
- `lrh backlog list --help` and `lrh backlog search --help`: exit 0.
- `lrh backlog search` run against this repository found matches in the
  legacy `project/design/backlog.md`.

# Follow-up

- `WS-PER-FILE-BACKLOG` items 2-5 (migration, write side, other
  repositories, legacy sweep) have no work items yet.

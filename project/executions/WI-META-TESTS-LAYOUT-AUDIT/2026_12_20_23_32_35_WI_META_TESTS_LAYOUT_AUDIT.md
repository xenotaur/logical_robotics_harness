---
execution_id: 2026_12_20_23_32_35_WI_META_TESTS_LAYOUT_AUDIT
prompt_id: PROMPT(WI-META-TESTS-LAYOUT-AUDIT:WI_META_TESTS_LAYOUT_AUDIT)[2026-12-20T23:28:23+00:00]
work_item: WI-META-TESTS-LAYOUT-AUDIT
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/986
commit: c2a2c51bb30899473bb904392cdbd4a282ef5183
created_at: 2026-12-20T23:32:35+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-META-TESTS-LAYOUT-AUDIT.md
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Audited `tests/meta_tests/` for WI-META-TESTS-LAYOUT-AUDIT and wrote the
report to `project/design/audits/meta-tests-layout-audit.md`.

# Result

- Classified all 11 test files (117 tests in 20 classes, 29 through the CLI).
- Recommended leaving the directory in place: six files hold both library and
  CLI tests, so the proposed split is not a relocation.
- Found no CLI wiring test for `lrh meta config` or `lrh meta unset`, and only
  an argument-rejection test for `lrh meta set`.
- Drafted two follow-on work items in the report; neither is written to disk.
- No files were moved and `STYLE.md` was not edited.

# Validation

- `lrh validate` - 0 errors, 1 unrelated warning
- `git diff --check origin/main...HEAD` - clean
- No tests were run; the change adds one Markdown file.
- A cold-context subagent checked the report's counts and coverage claims
  before the first push: no blocking findings, five accuracy notes, all fixed
  in commit `93833697`.

# Follow-up

- Decide whether to file the two follow-on work items drafted in the report.
- Decide whether the report should move to `project/audits/`, where the
  repository's other audits and their index live.

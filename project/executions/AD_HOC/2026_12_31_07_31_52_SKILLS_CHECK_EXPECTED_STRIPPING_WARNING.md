---
execution_id: 2026_12_31_07_31_52_SKILLS_CHECK_EXPECTED_STRIPPING_WARNING
prompt_id: PROMPT(AD_HOC:SKILLS_CHECK_EXPECTED_STRIPPING_WARNING)[2026-12-31T07:14:49+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1035
commit: 6735a9868b40ccd301dc748ca963b81572d3e842
created_at: 2026-12-31T07:31:52+00:00
agent: claude_app
instruction_source: 'Ad-hoc task: make lrh skills check treat expected argument-hint stripping as a non-failing warning'
session_transcript: claude-app:c5829ed4-58ea-4551-9f81-830f08a0c919
---

# Summary

`lrh skills check` exited 1 on up-to-date Codex copies because it reported the
renderer's intended `argument-hint` stripping as an error. It is now a printed,
non-failing warning.

# Result

- `SkillCheckIssue` has a severity, error by default. Only errors fail `check`.
- Missing or modified copies, source errors and `invalid_codex_metadata` still
  exit 1. `status` output and `install` are unchanged.
- The CLI reference and tests cover the new exit-code rule.
- **Requirement change:** this narrows `WI-SKILLS-STATUS-CHECK`, which required
  a non-zero exit on unsupported metadata. The owner approved it; the approval
  was relayed, with their words, by the session that started this task. The
  resolved work item is left as history.
- Prior-art check: no duplicate implementation, open PR or work item found.

# Validation

Run in the dedicated conda environment `LrhSkillsCheckWarning`:

- Black 26.3.1, Ruff 0.15.12, Python 3.11.18.
- `scripts/format --check --diff`, `scripts/lint`: exit 0.
- `scripts/test`: 3411 tests OK.
- `lrh validate`: exit 0, one existing unrelated warning.
- `lrh skills check --local --target all --source current-repo`: exits 0 with 35
  warnings and 109 items up to date. It exited 1 before the change.

An earlier validation run used the shared base install because environment
creation had failed on a download race. Its results were discarded.

# Follow-up

None.

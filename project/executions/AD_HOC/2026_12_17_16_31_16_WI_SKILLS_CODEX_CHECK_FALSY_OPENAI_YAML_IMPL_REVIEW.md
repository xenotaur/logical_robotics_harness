---
execution_id: 2026_12_17_16_31_16_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_REVIEW)[2026-12-17T16:30:56+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_00_53_02_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/948
commit: d801d85f9b689c1714ea990e14126ed98fcd207e
created_at: 2026-12-17T16:31:16+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/948
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---


# Summary

Second review-response round for PR #948: fix the P3 docs finding from the
PR-mode substitute review at `48f24b2f`
(`2026_12_17_01_04_28_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_CONFIRM_SELFREVIEW`).
The maintainer chose "fix the line, then ask again" at the merge gate, with
the edit verified directly (validate, tests, CI) rather than by a new review
round. Same-land-run continuation of round 1
(`2026_12_17_00_53_02_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_REVIEW`).

# Result

`docs/reference/cli/skills.md`, Codex `status`/`check` list: "Only an
empty, null (`null` or `~`), or comments-only file declares no metadata"
read as a complete list but left out whitespace-only and bare `---` files.
It now says only a file that parses as null declares no metadata, and lists
all six shapes: an empty, whitespace-only, or comments-only file, `null`,
`~`, or a bare `---`. No code or test changed.

# Validation

- `yaml.safe_load` returns `None` for all six shapes, and
  `exporter._codex_manual_only` returns not-manual-only with no errors for
  each (probe on this checkout).
- `tests.skills_installer_test.TestInspectSkills.test_inspect_accepts_no_metadata_openai_yaml`
  (the same six shapes, with and without `disable-model-invocation: true`):
  OK.
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).

# Follow-up

None.

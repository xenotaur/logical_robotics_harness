---
execution_id: 2026_12_16_07_18_39_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL
prompt_id: PROMPT(WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML:WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL)[2026-12-16T04:56:15+00:00]
work_item: WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/948
commit: d801d85f9b689c1714ea990e14126ed98fcd207e
created_at: 2026-12-16T07:18:39+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML.md
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Implemented `WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML` via `/lrh-execute`
(inlining `/lrh-implement`). `lrh skills check`/`status --target codex` now
report a falsy non-mapping `agents/openai.yaml` top level as
`invalid_codex_metadata`, matching `lrh skills export --target chatgpt`.
Only the check path changed; the shared loader and install are untouched.
The chain gate needed a live reply (the stored skip consent no longer
matched the profile after `904f10e5`); the maintainer approved the run plan
and conditions, including the `-impl` branch and slug suffix.

# Result

- `src/lrh/skills/installer.py`: `_compatibility_issues` calls a new
  `_openai_yaml_root_is_falsy_non_mapping` after the loader succeeds; a
  parse result that is neither `None` nor a mapping adds one
  `invalid_codex_metadata` issue ("Codex metadata in agents/openai.yaml must
  be a mapping") instead of the policy checks.
- `tests/skills_installer_test.py`: five new `TestInspectSkills` tests:
  falsy shapes (7 values x with/without `disable-model-invocation: true`),
  None shapes, truthy non-mapping (one `invalid_codex_metadata`, or one
  `source_error` with the flag), unreadable files (one issue), and Codex
  install output for falsy files.
- `docs/reference/cli/skills.md`: removed the PR #920 caveat; the install
  paragraph now names the falsy values and says `check` reports them.
- Prior-art check: present in the work item; re-run at the chain gate with
  no new duplicate or overlapping PR (open PR #559 touches `installer.py`
  for directory traversal only). Demand: PR #904 and #920 closeout notes.
- Diff-mode self-review:
  `2026_12_16_07_13_31_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_IMPL_SELFREVIEW`
  (no P1/P2; one P3 applied, one declined as a Non-Goal).

# Validation

- `scripts/version tools`: Python 3.11.15, ruff 0.15.12 (LRH conda env first
  on PATH).
- `scripts/format --check --diff`: exit 0. `scripts/lint`: exit 0 (after
  wrapping one 89-character line).
- `scripts/test --log`: 2991 tests, OK (final run, after the self-review fix).
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- New tests against origin/main `e4ea7d9a` `src` (via `git archive`):
  `test_inspect_reports_falsy_non_mapping_openai_yaml` fails all 14
  subtests; the other new tests pass, confirming unchanged install output.
- `lrh skills check --target codex --source current-repo --local`: output
  identical to origin/main's (both exit 1 from existing `argument-hint`
  issues; 0 `invalid_codex_metadata` lines).
- `inspect_skills` probe with `disable-model-invocation: true`: `[]` gives
  `invalid_codex_metadata`; bad UTF-8, a YAML syntax error, `policy: x`, and
  `- x` each give one `source_error`, matching the edited docs.

# Follow-up

None.

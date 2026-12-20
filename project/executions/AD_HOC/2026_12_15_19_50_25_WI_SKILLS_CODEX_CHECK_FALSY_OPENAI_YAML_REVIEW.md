---
execution_id: 2026_12_15_19_50_25_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_REVIEW)[2026-12-15T19:49:38+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_15_06_52_28_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML
pr: https://github.com/xenotaur/logical_robotics_harness/pull/934
commit: 1af66212b63d9d564deaae38acb002c7af838d48
created_at: 2026-12-15T19:50:25+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/934
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---


# Summary

Review-response round for PR #934: fix the two P3 findings from the PR-mode
substitute review at `54a831f2`
(`2026_12_15_07_03_16_WI_SKILLS_CODEX_CHECK_FALSY_OPENAI_YAML_CONFIRM_SELFREVIEW`).
The maintainer chose "fix both, then ask again" at the merge gate, with
the edit verified directly (validate, readiness, CI) rather than by a new
review round.

# Result

Edits to `project/work_items/proposed/WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML.md`:

1. **Truthy non-mapping qualifier.** Acceptance criterion 2 (frontmatter
   and body), Required Change 1, and the Required Change 2 test bullet now
   say a truthy non-mapping top level reports `invalid_codex_metadata`
   without `disable-model-invocation: true` and one `source_error` with it.
   Required Change 3 now asks the docs to state that asymmetry.
2. **Falsy list.** The Summary, Problem text, table, Required Changes 1 and
   2, and acceptance criterion 1 now include `no` and `off`, give the list
   as examples, and say the rule is "not `None` and not a mapping" rather
   than a fixed list.

No other wording or scope changed.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh work-items readiness WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML`:
  `prompt_ready: yes`, no blocking items, no warnings.
- `inspect_skills` probe on this checkout: `- x` gives
  `['invalid_codex_metadata']` without the flag and `['source_error']` with
  it; `[]` and `no` give no issue either way.
- `_codex_manual_only` probe: `no` and `off` both fail export with "cannot
  read invocation policy from agents/openai.yaml".
- Files the work item cites are unchanged between `52ef9ca9` and origin/main
  `bd478387`.

# Follow-up

None.

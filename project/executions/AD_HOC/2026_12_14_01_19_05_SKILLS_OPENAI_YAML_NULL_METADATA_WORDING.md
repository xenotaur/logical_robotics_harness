---
execution_id: 2026_12_14_01_19_05_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING
prompt_id: PROMPT(AD_HOC:SKILLS_OPENAI_YAML_NULL_METADATA_WORDING)[2026-12-14T01:18:19+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/920
commit: f79d2f1ae73a64b2604c860851c548856ee7509b
created_at: 2026-12-14T01:19:05+00:00
agent: claude_app
instruction_source: project/executions/AD_HOC/2026_12_13_17_38_42_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CLOSEOUT_NOTE.md
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Ad-hoc doc fix, requested by the maintainer after PR #904's closeout: apply
the P3 deferred from PR #904's delta review. In
`docs/reference/cli/skills.md`'s Codex `status`/`check` list, state that a
`null`, `~`, or comments-only `agents/openai.yaml` declares no metadata for
both `check` and `lrh skills export --target chatgpt`, and limit "export
rejects it" to the other falsy non-mapping top levels.

# Result

One doc hunk changed (`docs/reference/cli/skills.md`, the first
`invalid_codex_metadata` bullet). No code change. Commit `e9a6bb16`.

# Validation

- Probe of this branch's code (`inspect_skills` Codex target and
  `export_skills` ChatGPT target) on seven `openai.yaml` shapes: empty,
  `null`, `~`, comments-only -> check: no issue, export: EXPORTED; `[]`,
  `false`, `0` -> check: no issue, export: FAILED. Matches the new wording.
- `scripts/format --check --diff`: clean. `scripts/lint`: exit 0.
- Doc tests (`tests/*doc*_test.py`): OK.
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).

# Follow-up

The related `check` gap (silent on `[]`/`false`/`0` top levels, which export
rejects) is still open; fixing it changes a loader that install also uses,
so it needs its own work item.

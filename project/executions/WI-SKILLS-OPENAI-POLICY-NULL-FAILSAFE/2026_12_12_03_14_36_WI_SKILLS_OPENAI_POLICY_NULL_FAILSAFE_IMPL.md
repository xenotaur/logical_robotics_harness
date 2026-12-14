---
execution_id: 2026_12_12_03_14_36_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL
prompt_id: PROMPT(WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL)[2026-12-12T01:20:46+00:00]
work_item: WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/904
commit: 906cdcf6a5ea37e7c40cb3865e99d36d88394e9f
created_at: 2026-12-12T03:14:36+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE.md
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Implement `WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE` via `/lrh-execute`
(inlined `/lrh-implement`): make a present-but-null `policy` in
`agents/openai.yaml` fail `lrh skills export --target chatgpt` instead of
reading as "no policy", and make `lrh skills check`/`status --target codex`
report the same malformed values the exporter rejects.

# Result

- `src/lrh/skills/exporter.py` `_codex_manual_only`: any present non-mapping
  `policy` (blank included) fails with "policy in agents/openai.yaml must be
  a mapping; remove the key to declare no policy". Absent `policy` and
  `policy: {}` still mean no policy; both markers are validated before they
  are combined. `_prepare_plugin_skill` is unchanged.
- `src/lrh/skills/installer.py`: `_compatibility_issues` delegates to a new
  `_codex_policy_issues`, which reports a non-mapping (blank included)
  `policy` and a non-boolean `policy.allow_implicit_invocation` as
  `invalid_codex_metadata`. `CodexSkillRenderer` and install's write path are
  unchanged.
- Tests: 7 new tests (exporter: null forms, Claude marker does not hide a
  null policy, absent/`{}` policy, plugin target ignores a null policy;
  installer: null policy, non-boolean `allow_implicit_invocation`, valid
  metadata) plus a message assertion on the existing non-mapping test.
- `docs/reference/cli/skills.md`: ChatGPT validation list and a Codex
  `status`/`check` issue list, including the `disable-model-invocation`
  regenerate / `source error` case.
- Work item: the two wording nits deferred from PR #830's closeout.
- Prior art: present in the work item (no duplicate; demand from the PR #810
  closeout note) and re-checked against main before implementation.
- Diff-mode self-review:
  `project/executions/AD_HOC/2026_12_12_03_13_53_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_SELFREVIEW.md`
  (no P1/P2; 3 P3s fixed).

# Validation

- `scripts/version tools`: ruff 0.15.12, black 26.3.1.
- `scripts/format --check --diff`: clean. `scripts/lint`: exit 0.
- `scripts/test`: OK (2634 tests).
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh skills export --target chatgpt` / `--target claude-plugin`
  (`--source current-repo`): byte-identical to origin/main's code
  (`5ea3a22f`) on the same sources; 23 exported / 9 manual-only skipped.
- `lrh skills check --target codex --source current-repo --local`: identical
  to main; no canonical `invalid_codex_metadata` issue.
- Leak repro: `lrh-land` copy with `policy:` exports silently on main; this
  branch exits 1 with the fix hint and `check` reports it.

# Follow-up

None.

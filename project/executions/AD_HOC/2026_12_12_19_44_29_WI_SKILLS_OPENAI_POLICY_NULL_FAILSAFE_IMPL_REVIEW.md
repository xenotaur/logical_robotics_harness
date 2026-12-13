---
execution_id: 2026_12_12_19_44_29_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_REVIEW)[2026-12-12T19:44:24+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_03_14_36_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/904
commit: 906cdcf6a5ea37e7c40cb3865e99d36d88394e9f
created_at: 2026-12-12T19:44:29+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/904
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Review-response round 1 for PR #904: the single P3 fix round allowed by the
P3 policy agreed at the `/lrh-land` Step 2 chain gate, addressing the two P3
findings of the PR-mode substitute review at `d993cab2`
(`2026_12_12_19_44_29_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CONFIRM_SELFREVIEW`).
No GitHub review threads exist on the PR.

# Result

1. **Fixed** — `docs/reference/cli/skills.md`, Codex `status`/`check` list:
   - `invalid_codex_metadata` for the file now says "unreadable, or its top
     level is not a mapping", that an empty file declares no metadata, and
     that a falsy non-mapping top level (`[]`, `false`, `0`) is read as no
     metadata and is not reported although `--target chatgpt` export rejects
     it.
   - "These are the same malformed values export rejects" is narrowed to
     "The `policy` checks match the values export rejects".
   - The `disable-model-invocation` `source error` sentence now also lists a
     non-mapping top level (other than the falsy values).
   Code is unchanged: making `check` report falsy roots would change
   `CodexSkillRenderer._load_openai_yaml`, which install also uses (a
   Non-Goal of the work item).
2. **Fixed** — the `_CONFIRM` record
   (`2026_12_12_19_36_41_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CONFIRM`)
   now states its `lrh validate` result.

# Validation

- Every doc claim probed directly against this branch's code for six
  `openai.yaml` shapes (empty, `[]`, `false`, `0`, `- x`, invalid YAML), with
  and without `disable-model-invocation: true`: `check` issues and export
  status match the new wording.
- `scripts/format --check --diff`: clean. `scripts/lint`: exit 0.
  `scripts/test`: OK. `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).

# Follow-up

A cold delta review of this fix follows, per the P3 policy.

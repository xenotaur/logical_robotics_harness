---
execution_id: 2026_12_12_19_44_29_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CONFIRM_SELFREVIEW)[2026-12-12T19:44:01+00:00]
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

PR-mode `/lrh-self-review` of PR #904 at head `d993cab2` (the `_CONFIRM`
commit), dispatched by `/lrh-confirm-fixes` Step 8 as the substitute review
signal: no automatic reviewer response landed for `d993cab2` (Copilot's
review covers `27d6ea64`, Codex's covers `b9b01532`), and hosted review bots
are not retriggered.

# Result

Verdict: safe to merge as-is; no P1 or P2. The reviewer re-ran the targeted
tests (194 OK), probed 12 `openai.yaml` shapes with and without
`disable-model-invocation: true` through export and `inspect_skills`,
re-measured the canonical export (23 / 9) and `check` (0
`invalid_codex_metadata`), and confirmed a clean `git merge-tree` against
origin/main `04f15bbc`.

Findings (2, both P3):

1. `docs/reference/cli/skills.md`: the new Codex `check` list said
   `invalid_codex_metadata` covers a file that is "not a mapping" and that the
   checks are "the same malformed values" export rejects. A falsy non-mapping
   top level (`[]`, `false`, `0`) is read as `{}` by
   `CodexSkillRenderer._load_openai_yaml` (`yaml.safe_load(...) or {}`), so
   `check` reports nothing while export fails it. Behavior predates this PR
   and fails safe. **Top finding, re-verified directly**: read
   `installer.py:253` and probed `[]`, `false`, and `- x` (check `[]`, `[]`,
   `invalid_codex_metadata`; export FAILED for all three).
2. The `_CONFIRM` record's Validation line deferred the `lrh validate` result
   to "the commit that adds this record" instead of stating it.

Routing: both are P3 on a "safe to merge" pass; under the P3 policy agreed at
the `/lrh-land` Step 2 chain gate, they get one verified fix round
(`2026_12_12_19_44_29_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_REVIEW`),
then a cold delta review of that fix. No review threads exist, so nothing
routes through `/lrh-confirm-fixes` Step 3's thread taxonomy.

# Validation

- Top finding re-verified by the invoking session (above).
- CI at `d993cab2`: 5/5 green (bounded poll, SHA-locked).

# Follow-up

The loader's falsy-root gap itself (making `check` report `[]`/`false`
roots) is out of this work item's scope: changing `_load_openai_yaml` would
change Codex install behavior, a Non-Goal. Recorded for the closeout note.

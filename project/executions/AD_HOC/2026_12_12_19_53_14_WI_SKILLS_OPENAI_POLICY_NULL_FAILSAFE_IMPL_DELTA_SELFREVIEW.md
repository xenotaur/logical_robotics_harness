---
execution_id: 2026_12_12_19_53_14_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_DELTA_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_DELTA_SELFREVIEW)[2026-12-12T19:53:13+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_03_14_36_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/904
commit: 906cdcf6a5ea37e7c40cb3865e99d36d88394e9f
created_at: 2026-12-12T19:53:14+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/904
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Cold-context delta review (PR-mode `/lrh-self-review`) of PR #904's P3 fix
round, `d993cab2..ce2a0ef9` (fix commit `bc245fed` plus the round-2
`_CONFIRM` record), at head `ce2a0ef9`. This is the delta review the P3
policy agreed at the `/lrh-land` Step 2 chain gate requires after the single
fix round. The record is first committed in the closeout commit so the merge
stays SHA-locked to the reviewed head.

# Result

Verdict: safe to merge as-is; no P1 or P2. The delta touches only
`docs/reference/cli/skills.md` and execution records. The reviewer probed 18
`openai.yaml` shapes, with and without `disable-model-invocation: true`,
through `inspect_skills` (Codex) and `export_skills` (ChatGPT); every
statement in the changed doc hunk held, and every checkable fact in the
execution records held.

Finding (1, P3, deferred under the P3 policy):

- `docs/reference/cli/skills.md` (Codex `status`/`check` list): "A falsy
  non-mapping top level ... although `lrh skills export --target chatgpt`
  rejects it" is not true of every falsy value. A `null` or `~` top level, or
  a comments-only file, loads as `None`, which export treats as no policy
  (`_codex_manual_only`, the `loaded is None` branch) and accepts. The
  listed examples (`[]`, `false`, `0`) are accurate. **Re-verified
  directly**: read `exporter.py` 718-726 and probed `null`, `~`, and `# c`
  (check: no issue; export: EXPORTED for all three). Suggested fix: "An empty,
  null, or comments-only file declares no metadata."

# Validation

- Top finding re-verified by the invoking session (above).
- CI at `ce2a0ef9`: 5/5 passed (SHA-locked bounded poll: "CI green").
- PR at `ce2a0ef9`: MERGEABLE / CLEAN, 0 review threads; `git merge-tree`
  against origin/main `85bfb8b5` is clean.

# Follow-up

Deferred P3 above, recorded in the closeout note.

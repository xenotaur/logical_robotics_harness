---
execution_id: 2026_12_12_03_13_53_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_SELFREVIEW)[2026-12-12T03:13:52+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_03_14_36_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/904
commit: 906cdcf6a5ea37e7c40cb3865e99d36d88394e9f
created_at: 2026-12-12T03:13:53+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE.md
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Diff-mode `/lrh-self-review` (`/lrh-implement` Step 7.5, inlined by
`/lrh-execute`) of the uncommitted `WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE`
implementation, before the first push. One cold-context subagent reviewed
`git diff HEAD` against the work item's Required Changes and Acceptance
Criteria. Report-only mode (no `--apply`); verified fixes were applied by the
calling `/lrh-implement` workflow.

# Result

Verdict: no P1 or P2 findings; the diff plausibly satisfies every Required
Change and Acceptance Criterion. The subagent also ran the new tests against
HEAD's `src` (via `git archive`) and saw 9 subtests fail, confirming the
regression tests catch the old behavior.

Findings (3, all P3):

1. `docs/reference/cli/skills.md`: "Install still writes such a skill
   unchanged" is wrong for skills with `disable-model-invocation: true`,
   whose `agents/openai.yaml` the Codex renderer regenerates (and a
   non-mapping, non-blank `policy` there is a `source error`, not
   `invalid_codex_metadata`). **Top finding, re-verified directly**: read
   `CodexSkillRenderer.render` and probed `inspect_skills` for four
   `openai.yaml` shapes on a `disable-model-invocation: true` skill (blank
   and child-blank policy -> `invalid_codex_metadata`; `policy: 3` and a list
   root -> `source_error`). Fixed: the doc now says the checks do not change
   what install writes and describes the regenerate / `source error` case.
2. `src/lrh/skills/exporter.py` `_codex_manual_only`: a non-null, non-mapping
   `policy` kept the old hint-less "cannot read invocation policy" message,
   while Required Change 1 asks for the fix-hint message for any non-mapping
   value. Fixed: one branch now emits "must be a mapping; remove the key to
   declare no policy" for every non-mapping `policy`, and
   `test_unreadable_invocation_policy_fails_safe` asserts the message.
3. `docs/reference/cli/skills.md`: one unwrapped ~95-character line in the
   ChatGPT validation list. Fixed (rewrapped).

Applied fixes: yes (all three), by `/lrh-implement` after verification.

# Validation

After the fixes:

- `scripts/format --check --diff`: clean; `scripts/lint`: exit 0.
- `scripts/test`: OK (2634 tests before the fix round; the fix round added
  assertions, not tests).
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh skills export --target chatgpt` and `--target claude-plugin` with
  `--source current-repo`: output trees byte-identical to origin/main's code
  (`5ea3a22f`) on the same sources; 23 exported / 9 manual-only skipped.
- `lrh skills check --target codex --source current-repo --local`: no
  `invalid_codex_metadata` issue on any canonical skill.

# Follow-up

None from this pass.

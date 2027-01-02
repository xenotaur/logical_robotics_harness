---
execution_id: 2026_12_31_07_58_21_WI_CHAIN_SKIP_REQUIRES_WATCHED_INVOKER
prompt_id: PROMPT(WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER:WI_CHAIN_SKIP_REQUIRES_WATCHED_INVOKER)[2026-12-31T07:41:54+00:00]
work_item: WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1040
commit: 816a54d50b58bc4992b47afa4bbbc414eb4ed662
created_at: 2026-12-31T07:58:21+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER.md
session_transcript: claude-app:708f8a5c-20da-4910-bafb-fdecde18e51e
---

# Summary

Require that the skill installation a chain was started from is watched by the
gate-definition staleness check before `skip_if_opted_in` may skip the live
confirmation.

# Result

- `gate_staleness.check_invoker` and `lrh chain-defaults status --invoker`,
  `--invoker-scope`, `--invoker-skills-dir`, reporting `invoker_watched`
  (true, false, or null for the harness repository). Failed resolution is false.
- Requirement 6 in `_shared/chain-defaults.md` and its copy in
  `land-workflow.md`; rendered copies regenerated for every target.
- `/lrh-config-gates` Step 2 offer to watch unwatched installations.
- `DEC-GATE-POLICY-CASCADE`, the `lrh-gate-policy` proposal, and the CLI
  reference updated.

# Validation

On the branch merged with main at 99c963ef: 3424 tests ran, 0 failures, equal to
the discovered count. ruff 0.15.12 and black 26.3.1 clean. `lrh validate`: 0
errors, 1 warning (OWNER_NOT_IN_CONTRIBUTORS on an unrelated work item).
`lrh skills check --target all --local`: no modified copies.
`status --invoker claude` here reports null.

# Follow-up

- Re-confirm this repository's chain defaults after merge: watched gate text
  changed.
- Consider naming requirement 6 in the skip summaries in `lrh-land/SKILL.md` and
  `lrh-execute/SKILL.md`.

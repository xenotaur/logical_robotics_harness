---
execution_id: 2026_12_11_05_55_14_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW)[2026-12-11T05:50:33+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_05_45_08_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/830
commit: 7220118c4b3377d7f04bf85ec3b3c3c7c64d4873
created_at: 2026-12-11T05:55:14+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/830
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Review-response round 3 for PR #830: the single verified P3 fix round allowed
by the P3 policy agreed at the `/lrh-land` Step 2 chain gate. It addresses
the non-thread findings from the PR-mode substitute self-review
`2026_12_11_05_50_33_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_CONFIRM_SELFREVIEW`
(safe to merge, P3 only). The slug check matched round 2's `in_progress`
record, authored earlier in this same land run, so the same-land-run
carve-out applies; `rerun_of` links to it.

# Result

Fixed in `2b4f1080` (WI) and in the PR description:

1. PR body: the `lrh validate` line now reports the pre-existing main warning
   instead of "0 warnings"; the check/status criterion names `--target codex`.
2. WI prior-art note: `WI-EXPORT-SKILL-FAMILY-RENAME` is resolved (PR #865)
   and kept the `lrh-codex-export` stub's valid marker; the note now says the
   item guards any future stub reduced to a blank `policy:`.
3. WI Validation: the `lrh skills check --target codex` command is annotated
   as already exiting non-zero on canonical skills (existing `argument-hint`
   `unsupported_metadata` issues), so the implementer compares issue lists
   against origin/main rather than the exit code.
4. WI acceptance (frontmatter and body): `lrh skills check` and `status` now
   name `--target codex`.
5. WI Problem/Context: notes that `_render_openai_yaml` is fail-safe only for a
   null `policy`; a blank `allow_implicit_invocation:` renders as `null`
   (`setdefault` keeps the `None`). Rendering stays unchanged (forbidden by
   `change_codex_renderer_output`); Required Change 2's new `check` issue
   surfaces it.

Each finding was re-verified by the invoking session before fixing (see the
`_SELFREVIEW` record). Nothing deferred. Publication: pushed directly.

# Validation

- `scripts/format --check --diff`: clean.
- `scripts/lint`: exit 0.
- `scripts/test`: 2483 tests, OK.
- `lrh validate`: 0 errors; the 1 warning is pre-existing on main.
- `lrh work-items readiness WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE`: ready.

# Follow-up

- Confirm-fixes round 2, then a cold delta review of `2b4f1080` and the PR
  body edit (P3 policy).

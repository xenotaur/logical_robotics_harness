---
execution_id: 2026_11_28_18_40_04_PR_BRIEF_REVIEW_FOLLOWUPS_CLOSEOUT
prompt_id: PROMPT(AD_HOC:PR_BRIEF_REVIEW_FOLLOWUPS_CLOSEOUT)[2026-11-28T18:40:04+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/879
commit: 737b4be97e7dff83e77e70677ea1d16a6e1f64cc
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/879
session_transcript: claude-app:dc7ab054-6d76-4d02-a27c-408367a4cb6b
created_at: 2026-11-28T18:40:04+00:00
---

# Summary

Backfill record for PR 879, the `lrh pr-brief` follow-ups to PR 878's
substitute self-review: field errors instead of `TypeError` for wrong-typed
narrative fields, a `pr.base_sha_is_tip` flag with a footer caveat when the
base tip can't be resolved, http(s)-only PR links, no "True commit behind"
chip, and accurate `FETCH_HEAD` wording. Made without `/lrh-implement`, so
`/lrh-land` took its backfill path and this record carries the CHAIN-NOTE.

# Result

CHAIN-NOTE: cycles=1; stops=0; gates=[chain-init, merge]; friction=none; self_review_rounds=1; note="Backfill path (no primary record). Codex and Copilot reviewed only on open (dded4bfa) and both flagged that a non-list review_notes crashed validate(); fixed in ab2fadd1 by an Auto-fix pass in this session, replied to and resolved. Confirm-fixes empty-thread path (autopilot routine). Substitute self-review of 05c597b9: safe to merge, 3 non-blocking findings recorded here and in the _SELFREVIEW record. Chain-init asked live: skip consent not granted in this clone."

Merged with `lrh vcs merge --merge --match-head-commit 05c597b9…` as
`737b4be9`.

Non-blocking findings carried forward:

1. `status.conflicts.files` is not type-checked; a non-list value passes
   `--check` and crashes `render`.
2. Footer wording breaks when `pr.base` is empty and `base_sha_is_tip` is
   false.
3. `_base_tip` docstring overstates that `baseRefOid` is never substituted.

# Validation

- CI on `05c597b9`: all five checks pass.
- Local: `scripts/test` (2,483 tests), `scripts/lint`, `scripts/format
  --check`, `lrh validate` on `dded4bfa`; targeted tests on `ab2fadd1`.
- `lrh validate` after closeout edits — 0 errors.

# Follow-up

- Small PR for the three non-blocking findings above.

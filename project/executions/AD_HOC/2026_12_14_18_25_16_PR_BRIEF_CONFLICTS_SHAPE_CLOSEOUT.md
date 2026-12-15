---
execution_id: 2026_12_14_18_25_16_PR_BRIEF_CONFLICTS_SHAPE_CLOSEOUT
prompt_id: PROMPT(AD_HOC:PR_BRIEF_CONFLICTS_SHAPE_CLOSEOUT)[2026-12-14T18:25:16+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/907
commit: bf28e0cb222295fcbc6415f2de7ca7824eb18832
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/907
session_transcript: claude-app:dc7ab054-6d76-4d02-a27c-408367a4cb6b
created_at: 2026-12-14T18:25:16+00:00
---

# Summary

Backfill record for PR 907, the `lrh pr-brief` follow-ups to PR 880's
substitute self-review:

- `validate()` requires `status.conflicts.checked` and `clean` to be
  booleans or null.
- A failed trial merge with no file list reads "Merge conflict" instead of
  "Merge conflict · 0 files", and `checked: true` with `clean: null` falls
  back to `status.mergeable`.
- A null `head_sha` or `base_sha` is treated as absent instead of printing
  "None".

The PR was made without `/lrh-implement`, so `/lrh-land` took its backfill
path and this record carries the CHAIN-NOTE.

# Result

CHAIN-NOTE: cycles=1; stops=0; gates=[chain-init, merge]; friction=none; self_review_rounds=1; note="Backfill path (no primary record). Codex and Copilot reviewed only on open (5529fe1e) and found nothing; Auto-fix was on and had nothing to fix. Confirm-fixes empty-thread path (autopilot routine). Substitute self-review of 17c69c81: safe to merge, 3 non-blocking findings recorded here and in the _SELFREVIEW record. Merge reply arrived about a day after the ask; head was unchanged and the merge was SHA-locked. Chain-init asked live: skip consent not granted in this clone."

Merged with `lrh vcs merge --merge --match-head-commit 17c69c81…` as
`bf28e0cb`.

Non-blocking findings carried forward:

1. A null or empty `pr.head_sha` leaves an empty `<code></code>` in the
   footer (predates this PR; `gather` never writes it in practice).
2. The docs' error list does not say null is accepted for
   `status.conflicts.checked`/`clean`, and the CLI reference does not
   mention the `clean: null` fallback.

# Validation

- CI on `17c69c81`: all five checks pass.
- Local before the first push: `scripts/test` (2,630 tests), `scripts/lint`,
  `scripts/format --check`, `lrh validate`.
- `lrh validate` after closeout edits — 0 errors.

# Follow-up

- Optional: omit the empty head `<code>` and tighten the doc wording above.

---
execution_id: 2026_12_15_20_24_56_REVIEW_RESPONSE_TOP_LEVEL_COMMENT_POLISH
prompt_id: PROMPT(AD_HOC:REVIEW_RESPONSE_TOP_LEVEL_COMMENT_POLISH)[2026-12-15T20:24:55+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/943
commit: b8c193768a654356041ff7445464bb3476ff0d03
created_at: 2026-12-15T20:24:56+00:00
agent: claude_app
instruction_source: 'Ad-hoc session task: Finish top-level PR comment handling in review_response (follow-up to PR #553)'
session_transcript: claude-app:860a6ba4-730e-4113-80e7-290d85a766f1
---

# Summary

Follow-up to PR #553: filter more non-finding bot comments in
`lrh request review_response`, fix text that assumed review threads only, and
let `lrh-confirm-fixes` classify top-level PR comments.

# Result

Four items from the #553 review, checked against `main` first:

1. Filter extended for the Jules greeting, Codex usage and account notices,
   fixed-form `@copilot` task commands and Copilot's short merge-conflict
   replies, chosen from a sample of the repo's real comments.
2. A Codex summary reporting a failed review stays filtered; the reason is in
   the code and in `lrh-land` Step 4 (REVIEW-LANDED owns whether a reviewer ran).
3. Threads-only text fixed in `lrh-land` Step 4, the `--force` help, the README
   and the early-return message (the `Nothing to resolve:` prefix is unchanged).
4. `lrh-confirm-fixes` Step 3 now classifies top-level comments and its
   empty-thread gate no longer skips them.

A cold-context review of the uncommitted diff found one blocking issue: an
earlier draft dropped every quoted Copilot reply, which hides review verdicts
and outcome reports (confirmed on PRs #285, #444 and #442). The filter now drops
only short replies to the merge-conflict command. Its other points (gate
wording, a stale quoted message, README text, one long line) were fixed too.

# Validation

- `scripts/test` (2908 tests), `scripts/lint`, `lrh validate` (0 errors)
- Filter run over 606 real issue comments from this repo: 495 dropped, no human
  finding among them; the three comments above stay visible
- Live `lrh request review_response`: PR #903 now reports Nothing to resolve

# Follow-up

- None planned. Not merged: awaiting human review of PR #943.

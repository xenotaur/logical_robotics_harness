---
execution_id: 2026_12_22_08_12_38_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_REVIEW)[2026-12-22T08:09:03+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_19_21_48_38_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_IMPL_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/973
commit: f089fe2eda52d3b571781afe3f2cb26caa0b7804
created_at: 2026-12-22T08:12:38+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/973
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Second review-response round for PR #973, for the four non-blocking findings
of the PR-mode self-review at `a9e90f85`. The user approved it with "Fix all
four". There were no open GitHub review threads.

# Result

Fixed in `1f5b81cc`:

1. JSON output converts nested mapping keys to strings.
2. `search` prints `warning: skipped ...` on stderr for each entry or legacy
   file it cannot read as UTF-8. Exit codes are unchanged.
3. `docs/reference/cli/backlog.md` and
   `docs/reference/schemas/backlog-entry.md` state that symbolic links under
   `backlog/` are ignored.
4. Text output of `list` and `search` collapses line breaks in values.

Four tests were added: one each for 1, 2 and 4, and one for the documented
symbolic-link behavior.

`main` had moved and conflicted with the branch in
`project/sessions/index.jsonl`. It was merged in `0deda816`, keeping this
branch's row for this session and main's row for the other session; no PR or
child id was lost.

# Validation

Run on `0deda816`:

- Full Python suite: 3,260 tests pass. It ran as 22 `scripts/test` groups over
  four parallel workers; the total equals the count unittest discovery finds,
  with no load errors.
- `scripts/format --check --diff` and `scripts/lint`: clean.
- `lrh validate`: 0 errors, 1 warning that predates this change.
- The original reproductions of 1, 2 and 4 no longer fail.

# Follow-up

- None.

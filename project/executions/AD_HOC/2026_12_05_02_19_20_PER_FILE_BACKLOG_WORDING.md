---
execution_id: 2026_12_05_02_19_20_PER_FILE_BACKLOG_WORDING
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_WORDING)[2026-12-05T02:19:20+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/890
commit: 5ea3a22f9c5f41d72cc230ac85a62a03866d3178
created_at: 2026-12-05T02:19:20+00:00
agent: claude_app
instruction_source: 'PR #868 and #869 self-review findings (2026_12_05_02_10_12_LRH_PER_FILE_BACKLOG_SELFREVIEW, 2026_12_05_02_12_13_WS_PER_FILE_BACKLOG_SELFREVIEW)'
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Follow-up to PRs #868 and #869: fix the non-blocking wording findings that
their PR-mode self-reviews recorded and that were deferred at merge, in
`PROP-LRH-PER-FILE-BACKLOG` and `WS-PER-FILE-BACKLOG`. Documentation only.

# Result

Proposal (`project/design/proposals/proposed/lrh-per-file-backlog/00_proposal.md`):

- Stale prosoc facts: `WI-CARD-AUDIT-BACKLOG-SYNC` is now described as
  merged (prosoc PR #148, 2026-11-13); backlog length 262 lines; Tooling
  note `:185-199`. The Background now says what that helper shows (appends
  work inside a table-shaped backlog) and what it leaves open
  (project-local, format-specific, one shared file). Demand-search
  recommendation now says to retarget the helper.
- LCATS count: about 30 entries (27 `### ` plus 3 standalone `## ` at
  `:354`, `:845`, `:881`), in Background and Implementation Plan item 4.
- Decision 9: heading-text citations now list lines that actually quote
  entry headings (`chain-defaults.md:7`, `lrh-work-item/SKILL.md:202`,
  `lrh-review-response/SKILL.md:193`,
  `execution-session-reference.md:300`); whole-file references and the
  prior-art backlog step are listed separately.
- Decision 7: `(kind, subject)` uniqueness applies "when both are set",
  matching Decision 5.
- Decision 4: "intersection" corrected to "union"; added a rule for telling
  `related:` values apart by shape (path, planning ID, backlog entry ID).
- LRH figures refreshed (2,503 lines, 85 commits; first-entry citation
  `backlog.md:10-47` instead of the intro paragraph), marked as of
  2026-12-04. `updated_on` bumped.

Workstream (`project/workstreams/proposed/WS-PER-FILE-BACKLOG.md`):

- Item 2 citations corrected as in Decision 9, and other whole-file pointers
  (`src/lrh/prompt_workflow_slug.py:551`, `land-workflow.md:256`) are now
  named so the migration repoints them.
- Prior Art Check and Demand search: prosoc helper described as merged.
- Item 4: LCATS about 30 entries.

All figures re-checked against `origin/main` of LRH, prosoc and LCATS on
2026-12-04 (`git grep -n 'design/backlog.md' -- src` for the citations).

# Validation

- `scripts/format --check --diff`: 311 files unchanged.
- `scripts/lint`: 311 files unchanged; test-framework guardrails OK.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.

# Follow-up

- None beyond the workstream's planned items.

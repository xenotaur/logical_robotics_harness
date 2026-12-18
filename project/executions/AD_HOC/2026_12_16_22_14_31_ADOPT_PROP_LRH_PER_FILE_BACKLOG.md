---
execution_id: 2026_12_16_22_14_31_ADOPT_PROP_LRH_PER_FILE_BACKLOG
prompt_id: PROMPT(AD_HOC:ADOPT_PROP_LRH_PER_FILE_BACKLOG)[2026-12-16T22:14:30+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/952
commit: 2bb1c77d2162d41216de2db739db60ceebcf7343
created_at: 2026-12-16T22:14:31+00:00
agent: claude_app
instruction_source: project/executions/AD_HOC/2026_12_16_07_01_30_PER_FILE_BACKLOG_RELATED_RULE_CLOSEOUT_NOTE.md
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Adopt `PROP-LRH-PER-FILE-BACKLOG` after PR #929 resolved its Open
Questions, folding in the 10 non-blocking findings from PR #929's round 3
substitute self-review (recorded in
`2026_12_16_07_01_30_PER_FILE_BACKLOG_RELATED_RULE_CLOSEOUT_NOTE`). The user
approved adoption with the findings folded in ("Yes, adopt it").
Documentation only.

# Result

- Moved `project/design/proposals/proposed/lrh-per-file-backlog/` to
  `adopted/`, set `status: adopted` and `updated_on: 2026-12-16`;
  `implementation_status` stays `not_started` and `implemented_by` stays
  empty, following the pre-implementation adoption precedent of
  `PROP-LRH-MEMORY-COMMAND` and PR #936.
- Moved the proposal's index entry in `project/design/proposals/README.md`
  from Proposed to Adopted and repointed the four path references in
  `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` and `WS-PER-FILE-BACKLOG`.
- Findings folded in:
  1. Optional fields set to `null`, `""`, or `[]` count as absent
     (Decisions 4 and 7).
  2. A file in another repository is written as a URL; migration rewrites
     such paths (Decisions 4 and 9).
  3. `./` may prefix any repository path (Decision 4, shape 4).
  4. Entry IDs contain a letter; an all-hex 7-40 character ID warns
     (Decisions 3 and 7).
  5. Decision 7 now lists its error checks and warning checks separately.
  6. `priority` outside `P0`-`P3` warns.
  7. The stub test matches list items and table rows after leading
     whitespace and counts `+ ` items.
  8. The work item states the expected result of every `related:` edge
     test, and adds severity and null-field tests.
  9. Not changed: the primary PR #929 record is landed and its body is
     immutable; the supersession is recorded in that PR's `_SELFREVIEW`
     record and closeout note.
  10. Workstream item 1 now lists `--all` and the misplaced-file check.
- Workstream exit criterion 1 ("PROP-LRH-PER-FILE-BACKLOG adopted, with
  its Open Questions resolved") is met once this lands; the workstream
  stays open for its five items.

# Validation

- `lrh prompt check-execution --slug adopt-prop-lrh-per-file-backlog
  --work-item AD_HOC`: no prior record.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.
- `scripts/format --check --diff`: 344 files unchanged.
- `scripts/lint`: test-framework guardrails OK.
- `git grep proposed/lrh-per-file-backlog` outside execution records and
  sessions: no matches.

# Follow-up

- With adoption landed, `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` (workstream item
  1) is unblocked.

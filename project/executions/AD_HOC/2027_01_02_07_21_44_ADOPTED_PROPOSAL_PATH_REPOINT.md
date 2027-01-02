---
execution_id: 2027_01_02_07_21_44_ADOPTED_PROPOSAL_PATH_REPOINT
prompt_id: PROMPT(AD_HOC:ADOPTED_PROPOSAL_PATH_REPOINT)[2027-01-02T07:20:40+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1046
commit: 88b1387f048a8c7007db463ff3694b854592a7f5
created_at: 2027-01-02T07:21:44+00:00
agent: claude_app
instruction_source: 'Ad-hoc task from another Claude session: follow-up to PR #1041'
session_transcript: claude-app:49d4b1fb-1ea7-4920-b00d-13e1d0e047b0
---

# Summary

Follow-up to PR #1041: repoint references to the other design proposals that
moved from `proposals/proposed/` to `proposals/adopted/`.

# Result

- Recounted on `origin/main` at `640d0282`: 95 full-path references to 12
  proposals outside `project/executions/`, plus shorthand forms.
- Repointed 86 of them, in 50 files. All targets exist under `adopted/`.
- Left as written: execution records; the 2026-09-22 audit finding; the defect
  description and "expect no output" commands in
  `WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS`; the account of the move in
  `WI-SKILLS-DOC-RELATED-DESIGN-REPOINT`; the "while creating" note in
  `project/design/backlog.md`; and the `lrh-proposal` skill's example of where
  a new proposal is created.
- Repointed pointers in resolved work items too, including `resolution` and
  `artifacts_expected`, because they locate files that exist today.

# Validation

`lrh validate`: 0 errors, 1 warning also present before the change.
`git diff --check` clean. No tests run locally; only Markdown under `project/`
changed.

# Follow-up

Set this record to `landed` once PR #1046 merges. Paths to work items and
workstreams that moved out of `proposed/` are also stale and are outside this
change.

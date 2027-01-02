---
execution_id: 2027_01_02_08_10_01_MOVED_WORK_ITEM_PATH_REPOINT
prompt_id: PROMPT(AD_HOC:MOVED_WORK_ITEM_PATH_REPOINT)[2027-01-02T08:06:40+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1050
commit:
created_at: 2027-01-02T08:10:01+00:00
agent: claude_app
instruction_source: 'Ad-hoc task from another Claude session: follow-up to PRs #1041 and #1046'
session_transcript: claude-app:6cb52003-b779-4cac-8d6f-80608453c38b
---

# Summary

Follow-up to PRs #1041 and #1046: repoint references to work items and
workstreams that moved out of `proposed/`.

# Result

- Recounted on `origin/main` at `27632bc8`, outside `project/executions/` and
  `tests/`: 91 references with a `proposed/<ID>.md` path to 32 moved items (87
  full project paths to 31 items, plus four relative links), and one
  same-folder relative link whose target had moved.
- Repointed 75 references in 60 files. All targets exist under `resolved/`.
- Skill files: repointed the cross-reference examples in the `lrh-proposal` and
  `lrh-work-item` body guides, in `src/lrh/skills/` and the four generated
  copies.
- Left as written (17 of the 91): three dated audit statements; the backlog
  passage that records `WI-SKILLS-ANTIGRAVITY-TARGET` as `status: proposed`;
  the dated grep result in `WI-SESSION-ID-CODEX-SKILL-RENAME`; the demand-search
  finding in the `lrh-open-work` proposal; and eleven format examples showing a
  new item's path.
- Repointed pointers in resolved work items too, including `artifacts_expected`
  as PR #1046 did, and one `acceptance` entry in
  `WI-VERSION-INTEGRATION-TEST-FLAKE`, whose absence criterion still holds at
  the new path.

# Validation

`lrh validate`: 0 errors, 1 warning also present before the change.
`git diff --check` clean. The two skill sync tests pass.

# Follow-up

Set this record to `landed` once PR #1050 merges. Not covered: references that
use `active/` for items now under `resolved/` (10, to
`WS-SESSION-ARCHIVE-SYNC`, `WS-LRH-CHAIN-DEFAULTS` and
`WI-ASSIST-TEMPLATES-PACKAGING`).

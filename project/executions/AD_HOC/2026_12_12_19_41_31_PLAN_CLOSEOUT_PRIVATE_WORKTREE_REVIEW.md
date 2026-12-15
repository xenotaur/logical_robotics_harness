---
execution_id: 2026_12_12_19_41_31_PLAN_CLOSEOUT_PRIVATE_WORKTREE_REVIEW
prompt_id: PROMPT(AD_HOC:PLAN_CLOSEOUT_PRIVATE_WORKTREE_REVIEW)[2026-12-12T03:01:02+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/898
commit: 7fd2d5be5cf3b08d0d55715f12cc6a363ac3fe67
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/898
session_transcript: claude-app:ea575c0f-4b51-4e2b-9216-499cfdb514bf
created_at: 2026-12-12T19:41:31+00:00
---

# Summary

Address the three Copilot review threads on PR #898 (planning-only work-item
changes).

# Result

All three fixed in 50591c28.

- Unreadable base rules: `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` now stops and
  reports, offering the PR route, instead of trying the direct push.
- `## Acceptance Criteria` bullets overrode the frontmatter list in
  `parse_work_item_markdown()`: replaced with prose. The same defect was in
  `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE` and was fixed there too, one file
  beyond what the confirm gate named. The parser now returns 15 and 6 criteria.
- `related_design` now holds the proposal's file path.

# Validation

- `scripts/format --check --diff`: clean.
- `scripts/lint`: exit 0.
- `scripts/test`: 2532 tests, OK.
- `lrh validate --project-dir project` (this checkout's source): 0 errors,
  1 pre-existing warning on an unrelated resolved work item.

# Follow-up

None.

---
execution_id: 2026_12_12_20_03_07_WI_SKILLS_PLANNING_ID_PROPOSAL_IMPL
prompt_id: PROMPT(WI-SKILLS-PLANNING-ID-PROPOSAL:WI_SKILLS_PLANNING_ID_PROPOSAL_IMPL)[2026-12-12T19:40:35+00:00]
work_item: WI-SKILLS-PLANNING-ID-PROPOSAL
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/911
commit: 307588a3c826373da20e6616ea8e556369b73e7e
created_at: 2026-12-12T20:03:07+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-PLANNING-ID-PROPOSAL.md
session_transcript: claude-app:61a2a7f9-ccdb-45b9-b6de-d9930280fb0c
---

# Summary

Implemented `WI-SKILLS-PLANNING-ID-PROPOSAL` through `/lrh-execute`: the three
planning skills now treat the ID or slug as optional, and check a supplied or
proposed value with a new `check-id` command.

# Result

- New `src/lrh/planning_id_check.py` and `lrh work-items|workstreams|proposals
  check-id`, searching the local checkout, `origin`'s default branch and every
  open PR.
- Updated the three skills and their generated copies, and added the CLI
  reference.
- One addition beyond the approved plan's wording: the default branch of
  `origin` is searched too, after the pre-push review found that a stale
  checkout could report a taken identifier as free.
- Format, lint, the full test suite (2650 tests) and `lrh validate` passed
  before the first push.

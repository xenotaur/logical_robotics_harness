---
execution_id: 2026_12_22_22_20_28_SKILLS_TUTORIAL_CATALOG_LINK
prompt_id: PROMPT(AD_HOC:SKILLS_TUTORIAL_CATALOG_LINK)[2026-12-22T22:20:10+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1015
commit: 7edd86f761e9d4c96aee14c47453fcd7d44c2eed
created_at: 2026-12-22T22:20:28+00:00
agent: claude-code
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/1015
session_transcript: claude-app:2e2d17d8-1e0b-4166-bd0a-3df08ec48bdc
---

# Summary

Added a link to the skills catalog (`docs/reference/skills.md`) under "Where to
go next" in the "Using LRH skills in Claude Code" tutorial.

# Result

One line added. `WI-SKILLS-TUTORIAL` asked for this link once a catalog existed;
PR #961 added the catalog.

# Validation

- `scripts/format`, `scripts/lint`: pass.
- `lrh validate`: 0 errors, 1 unrelated `OWNER_NOT_IN_CONTRIBUTORS` warning.
- `scripts/test`: not run; docs-only change.

# Follow-up

- None.

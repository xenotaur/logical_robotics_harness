---
resolution: 'Implemented and merged in PR #957: /lrh-closeout Step 8 recommends /lrh-work-remains before the transcript archival offer, without invoking it.'
blocked_reason: null
blocked: false
id: WI-CLOSEOUT-EXPORT-WORK-REMAINS-CHAIN
title: Recommend /lrh-work-remains before the /lrh-closeout export offer
type: operation
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on:
  - WI-SKILLS-LRH-WORK-REMAINS
  - WI-CLOSEOUT-EXPORT-SCOPE
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
acceptance:
  - "/lrh-closeout Step 8 recommends /lrh-work-remains before the transcript archival/export offer, and keeps the Pending offers wording from WI-CLOSEOUT-EXPORT-SCOPE"
  - "The recommendation is an offer only; closeout never invokes /lrh-work-remains itself"
  - "All committed skill copies are regenerated from src, lrh validate reports 0 errors, and scripts/test passes"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/skills/lrh-closeout/SKILL.md
  - .claude/skills/lrh-closeout/
  - .agents/skills/lrh-closeout/
  - .gemini/plugins/lrh/skills/lrh-closeout/
  - plugins/lrh/skills/lrh-closeout/
---

## Summary

Have `/lrh-closeout` Step 8 recommend `/lrh-work-remains` before its
transcript export offer, because work-remains checks the whole session and
closeout checks only its target's artifact chain.

## Problem / Context

`WI-CLOSEOUT-EXPORT-SCOPE` ties the export offer to closeout's own "Pending
offers" list. It cannot surface other open PRs, uncommitted files, stray
branches, unsaved memories or unrelated work items from the session.
`/lrh-work-remains` reports those from tracked repo state.

**Re-scoped 2026-12-13 against current `main`:** `/lrh-work-remains` now
exists (`WI-SKILLS-LRH-WORK-REMAINS` is resolved), and Step 8 no longer names
`/export`. The only remaining prerequisite is `WI-CLOSEOUT-EXPORT-SCOPE`,
which edits the same lines.

`/lrh-work-remains` is report-only, and its `when_to_use` says to wait for
the user to ask, so closeout recommends it and does not run it.

## Scope

- One recommendation in `/lrh-closeout` Step 8.

## Required Changes

1. In `src/lrh/skills/lrh-closeout/SKILL.md` Step 8, recommend running
   `/lrh-work-remains` before the export offer.
2. Regenerate every committed skill copy from `src/` as `CONTRIBUTING.md`
   ("Claude Code skills") describes; do not hand-copy.

## Non-Goals

- Does not change `/lrh-work-remains`.
- Does not invoke `/lrh-work-remains` automatically.
- Does not replace the Pending offers wording.

## Acceptance Criteria

- /lrh-closeout Step 8 recommends /lrh-work-remains before the transcript archival/export offer, and keeps the Pending offers wording from WI-CLOSEOUT-EXPORT-SCOPE
- The recommendation is an offer only; closeout never invokes /lrh-work-remains itself
- All committed skill copies are regenerated from src, lrh validate reports 0 errors, and scripts/test passes

## Validation

- `lrh validate`
- `scripts/test` (includes the skill mirror and plugin sync tests)

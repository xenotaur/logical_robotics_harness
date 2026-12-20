---
resolution: 'Implemented and merged in PR #940: the /lrh-closeout Step 8 transcript archival offer follows Pending offers and says it does not resolve them.'
blocked_reason: null
blocked: false
id: WI-CLOSEOUT-EXPORT-SCOPE
title: Tie the /lrh-closeout Step 8 export offer to its Pending offers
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
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
acceptance:
  - "/lrh-closeout Step 8 places its transcript archival/export offer after the Pending offers section and keeps offering it whenever a workflow is available, whether or not offers are pending"
  - "When Pending offers is non-empty, the offer says that archiving preserves the transcript as it stands and does not resolve the listed offers"
  - "/lrh-closeout states that it sees only the artifact chain of the target it was given, not the whole session, and names /lrh-work-remains as the session-wide check"
  - "lrh-work-remains grounding-sources.md no longer says closeout Step 8 requires offering /export, and describes the offer as Step 8 words it"
  - "All committed skill copies are regenerated from src, lrh validate reports 0 errors, and scripts/test passes"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/lrh-work-remains/references/grounding-sources.md
  - .claude/skills/lrh-closeout/
  - .agents/skills/lrh-closeout/
  - .gemini/plugins/lrh/skills/lrh-closeout/
  - plugins/lrh/skills/lrh-closeout/
  - .claude/skills/lrh-work-remains/
  - .agents/skills/lrh-work-remains/
  - .gemini/plugins/lrh/skills/lrh-work-remains/
  - plugins/lrh/skills/lrh-work-remains/
---

## Summary

Tie `/lrh-closeout` Step 8's transcript export offer to the "Pending offers"
section the same report produces, and say plainly that closeout cannot see
the whole session.

## Problem / Context

Closing out PR #516, Step 8 offered `/export` in the same report that listed
two open "Pending offers", which read as if the session were finished. This
item was filed in PR #519.

**Re-scoped 2026-12-13 against current `main`:**

- Step 8 no longer names `/export`. Its last report bullet reads "Offer the
  backend-appropriate local transcript archival/export workflow when one is
  available." That wording claims no completion by itself.
- What remains: the bullet still comes *before* "Pending offers" and ignores
  it, and nothing states that closeout sees only its target's artifact chain.
- `/lrh-work-remains` now exists (`WI-SKILLS-LRH-WORK-REMAINS` is resolved),
  so the scoping note can name the skill instead of a planned work item.
- `lrh-work-remains/references/grounding-sources.md` (item 11) still says
  Step 8 requires offering `/export`.
- Closeout now also runs `lrh sessions closeout-sync`, which refreshes the
  private archive. The export offer is separate and stays.

The offer is never suppressed. An earlier draft did that, and review on PR
#519 pointed out that a skipped capture of a volatile local transcript can
be permanent loss.

## Scope

- `/lrh-closeout` Step 8 ordering and wording, and its scoping note.
- The stale `/export` reference in `/lrh-work-remains` grounding sources.

## Required Changes

1. In `src/lrh/skills/lrh-closeout/SKILL.md` Step 8, move the export offer
   below the "Pending offers" section. When that section is non-empty, say
   that archiving does not resolve the listed offers; otherwise keep today's
   wording.
2. In the same file's "What This Skill Does Not Do", add that closeout sees
   only the artifact chain of the target it was given (a PR, work item or
   workstream), not the whole session, and that
   `/lrh-work-remains` is the session-wide check.
3. In `lrh-work-remains/references/grounding-sources.md` item 11, replace the
   `/export` example with the current Step 8 offer.
4. Regenerate every committed skill copy from `src/` as `CONTRIBUTING.md`
   ("Claude Code skills") describes; do not hand-copy.

## Coordination

`WI-EXPORT-REFRESH-AND-STALENESS` (proposed) also edits this Step 8 offer and
work-remains item 11, adding cloud-session staleness. Whichever lands second
must keep the other's wording. `WI-CLOSEOUT-EXPORT-WORK-REMAINS-CHAIN`
depends on this item.

## Non-Goals

- Does not add the `/lrh-work-remains` recommendation to Step 8; that is
  `WI-CLOSEOUT-EXPORT-WORK-REMAINS-CHAIN`.
- Does not suppress or withhold the export offer.
- Does not change `closeout-sync` or the Step 2/Step 4 plan logic.

## Acceptance Criteria

- /lrh-closeout Step 8 places its transcript archival/export offer after the Pending offers section and keeps offering it whenever a workflow is available, whether or not offers are pending
- When Pending offers is non-empty, the offer says that archiving preserves the transcript as it stands and does not resolve the listed offers
- /lrh-closeout states that it sees only the artifact chain of the target it was given, not the whole session, and names /lrh-work-remains as the session-wide check
- lrh-work-remains grounding-sources.md no longer says closeout Step 8 requires offering /export, and describes the offer as Step 8 words it
- All committed skill copies are regenerated from src, lrh validate reports 0 errors, and scripts/test passes

## Validation

- `lrh validate`
- `scripts/test` (includes the skill mirror and plugin sync tests)

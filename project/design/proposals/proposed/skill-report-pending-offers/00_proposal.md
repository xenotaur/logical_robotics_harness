---
id: PROP-SKILL-REPORT-PENDING-OFFERS
type: design_proposal
title: "Skill report steps must re-state deferred offers (Pending offers)"
status: proposed
created_on: 2026-12-22
updated_on: 2026-12-22
implementation_status: not_started
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - project/work_items/resolved/WI-SKILLS-CLOSEOUT-UX-FIX.md
  - project/workstreams/resolved/WS-SKILLS-CLOSEOUT.md
  - src/lrh/skills/_shared/prior-art-check.md
  - src/lrh/skills/lrh-closeout/SKILL.md
---

## Summary

Any LRH skill that makes an optional offer before its final report step must
re-state, in that report, each offer the user did not take, with a one-line
reason. Offers made inside the report step itself are out of scope.

## Background / Motivation

Offers made mid-run scroll out of view as later steps execute, so the user must
recall them. This violates Nielsen's heuristic #6, recognition over recall.

`/lrh-closeout` Step 8 fixed this in PR #344
(`WI-SKILLS-CLOSEOUT-UX-FIX`), but nothing records it as a rule, so other
skills drift. `_shared/prior-art-check.md` already requires re-stating a
demand-match offer in the final report, but not every consuming skill does.

The skill corpus has 34 skills, each in five mirrors (`src/lrh/skills`,
`.claude/skills`, `.agents/skills`, `.gemini/plugins/lrh/skills`,
`plugins/lrh/skills`). `_shared/` is excluded from install, so any wording
must be copied inline into each skill.

## Prior Art Check

### Duplication search
- In-repo: Related: `src/lrh/skills/lrh-closeout/SKILL.md` Step 8 (reference
  implementation); `src/lrh/skills/_shared/prior-art-check.md` (re-state rule
  for demand matches)
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed — extend the closeout pattern; do not rebuild it

### Demand search
- Work items: Found: WI-CLOSEOUT-EXPORT-SCOPE (resolved, PR #940) — "Tie the
  /lrh-closeout Step 8 export offer to its Pending offers" (adjacent; already
  landed, so it does not need sequencing, and it does not satisfy this
  proposal)
- Proposals: None found
- Backlog: No matching entries
- Recommendation: No action

## Design Decisions

### Decision 1: Scope boundary

Options considered: every offer, or only offers made before the report step.

**Chosen: only offers made before the report step.** An offer made in the
report itself is already in the final message.

### Decision 2: Canonical wording

Chosen: a "Pending offers" paragraph adapted from `/lrh-closeout` Step 8. The
heading, the one-line-reason requirement and the omit-when-empty line are kept.
The selection rule is rewritten to match Decision 1, because closeout's
"offered during the skill run" and "confirmed plan" do not fit skills that have
several confirm gates or no plan:

```
**Pending offers:** re-state any offer this skill made before this report step
that the user did not take. For each one, give a one-line reason:
- "<offer>: skipped — <reason>"
- "<offer>: deferred by the user at <step>"

If there are none, omit this section.
```

The section is omitted when empty. Each skill copies the paragraph verbatim;
only the example bullets are skill-specific. Outcome statements (for example
which memory was written) stay skill-specific.

### Decision 3: Where the rule lives

Options considered: `CLAUDE.md`, a skill-local reference, or a
`_shared/` master plus a `/lrh-create-skill` checklist item.

**Chosen: `_shared/report-pending-offers.md` as the master, plus a
`/lrh-create-skill` checklist item** so new skills inherit it. Because
`_shared/` is not installed, each affected skill carries the paragraph inline.

### Decision 4: Survey of affected skills

Surveyed against the canonical `src/lrh/skills/` corpus by keyword search and
targeted reads, not a full read of every skill; each WI must re-verify its
skill before editing. All 34 skills are listed once.

- Compliant (1): `/lrh-closeout`.
- Needs the section (4): `/lrh-confirm-fixes` (`--subagent` and
  `/lrh-review-response` offers), `/lrh-config-gates` (Step 3, 3b and 4
  offers), `/lrh-execute` (profile-update offer), `/lrh-land` (profile-update
  offer; skipped closeout actions are already reported as unconfirmed offers).
- Prior-art demand-match skills, to verify (4): `/lrh-work-item`,
  `/lrh-proposal`, `/lrh-workstream`, `/lrh-implement`.
- Out of scope, offers are made in the final step (5): `/lrh-doc-audit`,
  `/lrh-work-audit`, `/lrh-design` (its demand-match offer is made at Step 4,
  its final step), `/lrh-create-skill`, `/lrh-pr-explain`. The Step 11
  follow-on offers in `/lrh-work-item`, `/lrh-proposal` and `/lrh-workstream`
  are also out of scope.
- Not affected, no declinable offer found before a report step (20):
  `/lrh-antigravity-export`, `/lrh-codex-export`, `/lrh-codex-session`,
  `/lrh-config-skills` (declining its field-change question ends the run),
  `/lrh-doc-organize`, `/lrh-doc-work`, `/lrh-export`,
  `/lrh-export-antigravity`, `/lrh-export-claude`, `/lrh-export-codex`,
  `/lrh-pr-triage`, `/lrh-readiness`, `/lrh-review-response`,
  `/lrh-self-review`, `/lrh-session-id`, `/lrh-session-id-antigravity`,
  `/lrh-session-id-claude`, `/lrh-session-id-codex`, `/lrh-session-triage`,
  `/lrh-work-remains`.

## Non-Goals

- Does not change which offers a skill makes.
- Does not touch offers made inside the report step.
- Does not add validator enforcement (possible follow-up).
- Does not rewrite `/lrh-closeout`.

## Implementation Plan

Large scope: governing workstream `WS-SKILLS-PENDING-OFFERS`.

1. WI: `_shared/report-pending-offers.md` plus the `/lrh-create-skill`
   checklist item.
2. Per-skill WIs, each covering all five mirrors: `/lrh-confirm-fixes`;
   `/lrh-config-gates`; `/lrh-execute` and `/lrh-land`; the prior-art
   demand-match skills.
3. Each WI runs the skill-mirror drift check.

## Open Questions

- Should `/lrh-land` and `/lrh-execute` share one work item?
- Should a validator check enforce the paragraph?

## Cross-References

- Reference implementation: `src/lrh/skills/lrh-closeout/SKILL.md` Step 8
- Prior fix: `project/work_items/resolved/WI-SKILLS-CLOSEOUT-UX-FIX.md`

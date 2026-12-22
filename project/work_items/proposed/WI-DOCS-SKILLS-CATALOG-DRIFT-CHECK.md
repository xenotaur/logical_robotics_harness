---
resolution: null
blocked_reason: null
blocked: false
id: WI-DOCS-SKILLS-CATALOG-DRIFT-CHECK
title: Add drift checks for the skills reference catalog
type: deliverable
status: proposed
priority: medium
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams: []
related_design: []
depends_on: []
blocked_by: []
expected_actions:
  - add_tests
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
acceptance:
  - a test asserts the catalog's skill-name set equals the directories under src/lrh/skills/ minus underscore-prefixed ones
  - the name-set check encodes the deprecated-stub policy and does not flag CLAUDE.md's deliberately narrower index
  - a qualifier-preservation check flags a catalog row whose condensation drops a scope-limiting qualifier its SKILL.md frontmatter carries
  - the qualifier check runs in both directions, flagging an added normative modal as well as a dropped qualifier
  - both checks fail on a seeded drift fixture and pass on the catalog as landed
required_evidence:
  - code_diff
  - ci_run_log
artifacts_expected:
  - code
  - docs
---

## Problem

`docs/reference/skills.md`, landed in PR #961, hand-maintains one row per LRH
skill against `src/lrh/skills/*/SKILL.md` frontmatter. The corpus changes
often and the page has no forcing function.

`project/audits/docs/docs-audit-2026-12-13.md` anticipated this in two risks,
and PR #961 proved both right. R1 predicted the drift and recommended a CI
check before considering a generator. R2 predicted the specific failure mode:
"Condensing `description:` risks dropping normative content ... where a
description carries a safety property, keep the property and cut the narrative
instead."

Three cold-context review rounds on PR #961 each found a *new* class of
condensation defect rather than residue of the previous one:

- a permission-absent condition restated as a prohibition
  (`/lrh-session-id-codex`, then the same transformation again on
  `/lrh-session-id` after the first was called a one-off);
- a user-intent trigger rendered as a normative situation, with the guard
  clause's operative half dropped (`/lrh-review-response`);
- `human-initiated` absent from the entire page while four skills' frontmatter
  requires it;
- a default stated as an absolute (`/lrh-export`), and a row contradicting its
  own Argument cell (`/lrh-closeout`).

## Scope

Two mechanical checks over the catalog, run in CI.

**The non-obvious requirement.** R1's proposed check tests the *skill-name
set*. That set was never wrong in PR #961 — the roster verified in exact
bijection with the skill directories in all three review rounds. Every real
defect was in the prose. A name-set check alone would have caught **none** of
them. The name-set check is still worth having, because it catches the cheap
case a human will otherwise miss, but it is not the check this work item
exists for.

A one-directional check is also insufficient, and this is not hypothetical: a
sweep during PR #961 searched only for normative language the page *added*,
returned clean, and was reported as evidence the column was sound. The class
found in the next round was a *dropped* qualifier, which that sweep was
structurally incapable of detecting.

## Out of Scope

- A generator that renders the page from frontmatter. R1 is explicit that the
  generator question must not block the cheaper check; revisit only after this
  check has run for a while.
- Any change to `CLAUDE.md`. Its index is deliberately narrower and is not
  drifting, per audit note N2.
- Later docs-audit phases (navigation index repairs onward).
- Condensation *quality* judgments beyond qualifier preservation. The check
  should catch dropped constraints, not referee prose style.

## Required Changes

1. A roster test asserting the catalog's skill-name set equals the directory
   set under `src/lrh/skills/`, excluding underscore-prefixed directories
   (`installer.py`'s own exclusion rule is the reference), and tolerating the
   three deprecated stubs exactly as the page documents them.
2. A qualifier-preservation check: for each row, parse the matching
   `SKILL.md`'s frontmatter and assert that scope-limiting qualifiers drawn
   from a curated vocabulary survive into that row's Purpose or When-to-use
   cell. Seed the vocabulary from the terms that actually failed:
   `human-initiated`, `by default`, `only`, `proactively`, `report-only`,
   `read-only`, plus the normative modal set (`should`, `must`, `never`,
   `cannot`).
3. Run the qualifier check in both directions — a modal present in the cell but
   absent from frontmatter, and a qualifier present in frontmatter but absent
   from the cell.
4. Allow a reviewed exception list, since some flags are legitimate paraphrase
   (`Do not invoke proactively` rendered as `Never proactively`;
   `report-only` rendered as `Read-only.`). The exception list must be small,
   explicit, and justified per entry, or it becomes a place to hide drift.
5. Wire both into the existing test suite so `scripts/test` covers them.

## Likely Files

- `tests/` — new test module for both checks.
- `docs/reference/skills.md` — the subject; may need an exception annotation.
- `src/lrh/skills/installer.py` — reference for the underscore-prefix rule;
  read, not changed.
- `project/audits/docs/docs-audit-2026-12-13.md` — R1 and R2, the source.

## Validation

- `scripts/test` passes with both checks active against the catalog as landed.
- Each check demonstrably fails on a seeded fixture: a removed row, an added
  row, a dropped `human-initiated`, and an invented `should not`.
- `lrh validate` reports 0 errors.
- The exception list is enumerated in the PR body with a reason per entry.

## Acceptance Criteria

- The catalog's skill-name set is asserted equal to the real directory set,
  with the deprecated-stub policy encoded so the N2 false positive is not
  reproduced.
- A dropped scope-limiting qualifier fails the build.
- An added normative modal with no frontmatter counterpart fails the build.
- Both checks are covered by `scripts/test` and pass on the landed catalog.
- Every suppression is explicit and individually justified.

## Open Questions

- How wide should the curated qualifier vocabulary be before false positives
  outweigh the catch rate? PR #961's bidirectional sweep flagged 15 cells of
  which 0 were defects, so the vocabulary needs tightening or the exception
  mechanism needs to be ergonomic.
- Should the check cover `docs/reference/export-and-session-id-skills.md`,
  which condenses the same frontmatter for 11 of the same skills and has the
  same drift exposure?
- Is a frontmatter-to-prose check better expressed as a test, or as an
  `lrh validate` rule alongside the other control-plane checks?

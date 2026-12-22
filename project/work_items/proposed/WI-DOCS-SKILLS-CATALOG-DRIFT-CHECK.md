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
  - a test asserts the catalog's skill-name set equals the directory set under src/lrh/skills/, using the exclusion rule SkillSource.skill_names() already applies rather than restating it
  - the name-set check asserts the three deprecated stubs are present as rows rather than tolerating their absence
  - a qualifier-preservation check flags a catalog row whose condensation drops a scope-limiting qualifier its SKILL.md frontmatter carries
  - the qualifier check runs in both directions, flagging an added normative modal as well as a dropped qualifier
  - qualifier matching is token-based, so a seeded term is never matched inside a longer term
  - both checks fail on a seeded drift fixture and pass on the catalog as landed
  - both checks run under scripts/test, and every exception-list entry carries its own inline justification
required_evidence:
  - code_diff
  - ci_run_log
artifacts_expected:
  - code
---

## Problem

`docs/reference/skills.md`, landed in PR #961, hand-maintains one row per LRH
skill, condensing each skill's `description:` and `when_to_use:` frontmatter
from `src/lrh/skills/*/SKILL.md`. That page's own "Source of truth" section
records that nothing generates or drift-checks it. The corpus changes often, so
there is no forcing function.

`project/audits/docs/docs-audit-2026-12-13.md` anticipated this in two risks.
R1 predicted the catalog would drift and recommended a CI check before
considering a generator. R2 predicted the specific failure mode:

> Condensing `description:` risks dropping normative content ... where a
> description carries a safety property, keep the property and cut the
> narrative instead.

PR #961 bore R2 out. Its three cold-context review rounds are recorded in
`project/executions/AD_HOC/` as
`2026_12_22_05_43_38_..._ROUND1_SELFREVIEW.md`, `..._05_43_38_..._ROUND2_...`
and `..._05_43_39_..._ROUND3_...` — note that the ROUND3 stem differs in its
seconds field, so the first two names do not generalize to the third. **Those
records, not this work item, are the authoritative account of what each round
found.**

This work item deliberately does not restate them. A hand-written summary of
those records would be one more condensation of a source, free to drift from it
exactly as the catalog page drifted from the skill frontmatter — and two cold
review rounds on an earlier draft of this work item found precisely that, in
its round counts, its class taxonomy, and its description of which sweep
produced which figure. The shape of the evidence is what matters here. Of the
nine findings those rounds enumerated (round 2 recorded three further nits in
prose, one of them a Purpose-cell fix), none was in the skill-name set, and the
ones these checks can see were in prose condensed from frontmatter into a table
cell. Three were outside that surface altogether — two in the page's own
narrative sections and one in the PR body, affecting no repository file — so
`Out of Scope` names those surfaces explicitly rather than leaving an
implementer to infer that the checks cover everything #961 found.

## Scope

Two mechanical checks over the catalog, run in CI.

**The non-obvious requirement.** R1's proposed check tests the *skill-name
set*. That set was never wrong: rounds 1 and 3 each record verifying it in
exact bijection with the skill directories, and no round recorded a name-set
defect. Every real defect was in the prose. A name-set check alone would have
caught **none** of them. It is still worth having, because it catches a cheap
case a human will otherwise miss, but it is not the check this work item exists
for.

A one-directional check is also insufficient, and this is not hypothetical. A
round-2 sweep during PR #961 searched only for normative language the page
*added*, returned clean, and was reported as evidence the column was sound. The
class found in the next round was a *dropped* qualifier, which that sweep was
structurally incapable of detecting.

## Out of Scope

- A generator that renders the page from frontmatter. R1 is explicit that the
  generator question must not block *the catalog*; the cheaper check is its
  recommended first step. Revisit only after that check has run for a while.
- Any change to `CLAUDE.md`. Its index is deliberately narrower and is not
  drifting, per audit note N2.
- The page's narrative sections, as distinct from its table rows. Two of PR
  #961's defects were there (the sibling-page description and the `CLAUDE.md`
  comparison, both outside the table); these checks read cells against
  frontmatter and cannot see them.
- Intra-row consistency — a row whose When-to-use contradicts its own Argument
  cell, which PR #961's round 3 found on `/lrh-closeout`. A frontmatter-to-cell
  check cannot detect a cell-to-cell contradiction. Worth its own check if the
  class recurs.
- Later docs-audit phases (navigation index repairs onward).
- Condensation *quality* judgments beyond qualifier preservation. The check
  should catch dropped constraints, not referee prose style.

## Required Changes

1. A roster test asserting the catalog's skill-name set equals the directory
   set under `src/lrh/skills/`. The exclusion rule already exists in
   `SkillSource.skill_names()` (`src/lrh/skills/installer.py`); call that
   method rather than restating its behaviour here, so the two cannot diverge.
   It raises on a symlinked entry, which the test must handle.
2. The same test asserts the three deprecated stubs —
   `/lrh-antigravity-export`, `/lrh-codex-export`, `/lrh-codex-session` — are
   present as ordinary rows. They are real directories and real rows, so they
   need no special case; the check must not be written to tolerate their
   absence, which would blind it to a genuine row removal. Audit note N2's
   false positive concerns `CLAUDE.md`'s narrower index, not this page.
3. A qualifier-preservation check: for each row, parse the matching `SKILL.md`
   frontmatter and assert that scope-limiting qualifiers from a curated
   vocabulary survive into that row's Purpose or When-to-use cell. Seed it with
   the terms that failed on #961 (`human-initiated`, `by default`), the scope
   words (`only`, `proactively`, `report-only`, `read-only`), and the normative
   modals (`should`, `must`, `never`, `cannot`).
4. Run the check in both directions — a modal present in the cell but absent
   from frontmatter, and a qualifier present in frontmatter but absent from the
   cell.
5. Match whole tokens, under three rules the worked examples below each depend
   on. A hyphenated compound is one token, so `only` must not match inside
   `report-only` or `read-only` — a plain word-boundary regex does **not**
   deliver this, since `\bonly\b` matches both (`-` is a non-word character).
   Case is folded and trailing punctuation stripped before comparing, so a
   cell's "Read-only." matches frontmatter's "read-only". A seeded term
   containing a space (`by default`, and `should not` in the fixtures) is
   matched as a phrase rather than a token. Two implementations differing on
   any of these produce different exception lists, so all three are
   requirements rather than details left to the implementer.
6. Carry a reviewed exception list for rows where a flag is legitimate
   paraphrase. These flags are the expected *consequence* of items 3 and 4, not
   evidence against them. Two real examples, verified against the landed page:
   the `/lrh-export` family's frontmatter carries `proactively` but no `never`,
   while every one of their four catalog cells adds a `never` — three render
   "Never proactively" and `/lrh-export-codex` renders "Never inferred from a
   passing mention of Codex." — so the added-modal direction flags `never` on
   all four. Those four skills' frontmatter does carry `should`, which no
   catalog cell of theirs repeats, so the dropped-qualifier direction flags
   that as well — a second entry on the same rows. And `/lrh-work-remains`'s
   frontmatter carries `Report-only` and `never`, while its Purpose cell reads
   "Read-only.", so the dropped-qualifier direction flags both of those. Keep
   the list as a module-level constant in the test file, one entry per row with
   its justification inline as a comment — not in the PR body and not as an
   annotation on the page, neither of which survives as a reviewable artifact.
   The list must stay small, or it becomes a place to hide drift.
7. Wire both checks into `scripts/test`.

## Likely Files

- `tests/` — new test module for both checks, including the exception list.
- `src/lrh/skills/installer.py` — `SkillSource.skill_names()`, called by the
  roster test; read, not changed.
- `docs/reference/skills.md` — the subject; not expected to change.
- `project/audits/docs/docs-audit-2026-12-13.md` — R1 and R2, the source.

## Validation

- `scripts/test` passes with both checks active against the catalog as landed.
- Each check demonstrably fails on a seeded fixture: a removed row, an added
  row, a dropped `human-initiated`, and an invented `should not`.
- A token-boundary case is covered: a row whose frontmatter carries
  `report-only` does not satisfy the check merely because some cell contains
  `only`.
- `lrh validate` reports 0 errors.

## Acceptance Criteria

- The catalog's skill-name set is asserted equal to the real directory set,
  with the exclusion rule taken from `SkillSource.skill_names()` rather than
  restated.
- The three deprecated stubs are asserted present rather than tolerated as
  absent.
- A dropped scope-limiting qualifier fails the build.
- An added normative modal with no frontmatter counterpart fails the build.
- Matching is token-based, so a seeded term never matches inside a longer term.
- Both checks fail on a seeded drift fixture and pass on the landed catalog.
- Both checks run under `scripts/test`, and every exception-list entry carries
  its own inline justification.

## Open Questions

- How wide should the curated vocabulary be before false positives outweigh the
  catch rate? Round 3 of PR #961 re-swept all 34 rows in both directions after
  its fixes and recorded 15 cells flagged in the dropped-qualifier direction,
  none of which was a defect. Its record does not state a figure for the
  added-modal direction of that same re-sweep. So the vocabulary may need
  tightening, or the exception mechanism needs to be ergonomic enough that a
  15-entry list is not a burden.
- Should the check cover `docs/reference/export-and-session-id-skills.md`,
  which condenses the same frontmatter for 11 of the same skills and carries
  the same drift exposure?
- Is a frontmatter-to-prose check better expressed as a test, or as an `lrh
  validate` rule alongside the other control-plane checks?
  `project/work_items/resolved/WI-PROPOSALS-README-INDEX-SYNC.md` is prior art
  for the same shape of problem — a hand-maintained index against a real
  directory set — and solved it with a one-off script rather than a durable
  check, which is the trade-off this question has to settle.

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
  - 'a qualifier-preservation check flags a catalog row whose condensation drops a scope-limiting qualifier its SKILL.md description: or when_to_use: carries'
  - the qualifier check runs in both directions, flagging an added normative modal as well as a dropped qualifier
  - qualifier matching is token-based, so a seeded term is never matched inside a longer term
  - qualifier matching folds case and strips punctuation from both ends of a token, so frontmatter's (read-only, and a cell's Read-only. compare equal
  - a multi-word seeded term matches only as a consecutive run of whole tokens, so by default does not match by defaults
  - both checks fail on a seeded drift fixture and pass on the catalog as landed
  - both checks run under scripts/test, and every exception-list entry carries its own inline justification
required_evidence:
  - code_diff
  - ci_run_log
artifacts_expected:
  - code
  - docs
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

> Condensing `description:` risks dropping normative content ... [w]here a
> description carries a safety property, keep the property and cut the
> narrative instead.

PR #961 bore R2 out. Its three cold-context review rounds are recorded in
`project/executions/AD_HOC/` as `2026_12_22_05_43_38_..._ROUND1_SELFREVIEW.md`,
`..._05_43_38_..._ROUND2_...` and `..._05_43_39_..._ROUND3_...` — note that the
ROUND3 stem differs in its seconds field, so the first two names do not
generalize to the third. **Those records, not this work item, are the
authoritative account of what each round found.**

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
  frontmatter and cannot see them. This exclusion has a cost worth stating
  rather than leaving implicit: those sections hand-maintain the same lists the
  table does — the three deprecated stubs, the two skills that set
  `disable-model-invocation: false` explicitly, and the four session-ID skills
  — so item 2's stub-row assertion is protected while the identical list a few
  sections above it stays unchecked.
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
   Resolve the instance as
   `resolve_skill_source(SkillSourceKind.CURRENT_REPO.value,
   project_root=...)`. That function's default is `PACKAGE`, which reads
   `importlib.resources.files` and under a non-editable install resolves to
   `site-packages` rather than this tree — so the default would compare the
   page against an installed copy and pass while the repo drifted.
   `skill_names()` raises `SkillSourceError` on a symlinked entry; let it
   propagate, surfacing as a `unittest` error rather than being caught or
   skipped, so a symlinked skill directory surfaces instead of silently
   dropping a row. Map a row to a directory from the first column of the
   catalog table: unwrap a Markdown link if present (some rows are plain ``
   `/name` ``, others link to the sibling page), strip the backticks and the
   leading `/`, which yields the bare directory name `skill_names()` returns.
2. The same test asserts the three deprecated stubs —
   `/lrh-antigravity-export`, `/lrh-codex-export`, `/lrh-codex-session` — are
   present as ordinary rows. They are real directories and real rows, so they
   need no special case; the check must not be written to tolerate their
   absence, which would blind it to a genuine row removal. Audit note N2's
   false positive concerns `CLAUDE.md`'s narrower index, not this page.
3. A qualifier-preservation check: for each row, parse the matching `SKILL.md`
   frontmatter's `description:` and `when_to_use:` — the two fields the page's
   own catalog section names as what those cells condense, not the whole
   frontmatter — and read them with `_parse_skill_frontmatter()`
   (`src/lrh/skills/installer.py:574`), the reader item 1's module already
   provides, for the same reason item 1 gives: it folds a `>` block scalar, and
   the measured figures depend on that. `/lrh-export-codex` carries `by
   default` across a line break inside such a scalar, so a per-line regex over
   raw frontmatter finds 27 flags instead of 28 and silently drops the very row
   item 6 names. Assert that scope-limiting qualifiers from a curated
   vocabulary survive into that row's Purpose or When-to-use cell. Treat an
   absent field as an empty source string, not an error: seven of the 34 skills
   carry no `when_to_use:` at all — the three deprecated stubs and the four
   session-ID skills — so their cells are sourced from `description:` alone.
   Leave those rows in both directions rather than excluding them. A normative
   modal in a cell whose frontmatter has no `when_to_use:` to source it from is
   precisely what this check should surface: the page would be asserting a
   constraint the frontmatter does not state. None of the seven carries an
   added modal today, so that direction costs nothing now and holds the line
   later. The dropped direction is not free: each of the three stubs says it is
   kept "only so the old name still resolves", and no cell of theirs carries
   `only` as a token, so they draw three of the 28 flags between them. Seed it
   with the terms that failed on #961 (`human-initiated`, `by default`), the
   scope words (`only`, `proactively`, `report-only`, `read-only`), and the
   normative modals (`should`, `must`, `never`, `cannot`).
4. Run the check in both directions — a modal present in the cell but absent
   from frontmatter, and a qualifier present in frontmatter but absent from the
   cell.
5. Match whole tokens, under three rules the worked examples below each depend
   on. A hyphenated compound is one token, so `only` must not match inside
   `report-only` or `read-only` — a plain word-boundary regex does **not**
   deliver this, since `\bonly\b` matches both (`-` is a non-word character).
   Case is folded and punctuation stripped from **both** ends of a token before
   comparing, so a cell's "Read-only." and frontmatter's "(read-only," both
   normalize to `read-only`. Stripping the trailing end alone is not enough,
   and the gap is not hypothetical: `/lrh-config-skills` carries exactly one
   frontmatter occurrence of that term, written `(read-only,`, so a
   trailing-only rule yields `(read-only`, matches nothing, and never flags the
   row. Its cell reads "display-only", which is `when_to_use:`'s own wording
   carried over while `description:`'s `read-only` was dropped — the force may
   well survive, but a check that cannot surface the row never lets a reviewer
   decide. Leading backticks and parentheses occur throughout both the cells
   and the frontmatter, so this is the common case, not an edge. A seeded term
   containing a space — `by default` is the only one in the vocabulary — is
   matched as a consecutive run of whole tokens, never as a substring, so it
   does not match `by defaults` or `by defaulting`. Two implementations
   differing on any of these produce different exception lists, so all three
   are requirements rather than details left to the implementer.
6. Carry a reviewed exception list for rows where a flag is legitimate
   paraphrase. These flags are the expected *consequence* of items 3 and 4, not
   evidence against them. Two real examples, verified against the landed page:
   the `/lrh-export` family's frontmatter carries `proactively` but no `never`,
   while every one of their four catalog cells adds a `never` — three render
   "Never proactively" and `/lrh-export-codex` renders "Never inferred from a
   passing mention of Codex." — so the added-modal direction flags `never` on
   all four. Those four skills' frontmatter does carry `should`, which no
   catalog cell of theirs repeats, so the dropped-qualifier direction flags
   that as well — a second flag on each of those four rows, and not the last:
   three of them also drop `by default` and `/lrh-export-codex` also drops
   `proactively`, so the family draws 12 flags in all, from two to four a row.
   And `/lrh-work-remains`'s frontmatter carries `Report-only` and `never`
   against a Purpose cell reading "Read-only.", drawing three flags of its own
   (`report-only`, `never`, and the bare `only` the cell does not carry as a
   token). Keep the list as a module-level constant in the test file, keyed one
   entry per (row, direction, term) flag rather than per row — both examples
   above draw more than one flag on a single row — each carrying its
   justification inline as a comment, not in the PR body and not as an
   annotation on the page, neither of which survives as a reviewable artifact.
   Implementing items 3-5 as specified and running them over the catalog as
   landed yields **28 flags across 17 of the 34 rows**, 24 dropped-qualifier
   and 4 added-modal. That is the list's starting size, not a defect to
   engineer away — but a list that long is itself somewhere drift can hide, so
   each entry must name the term and say why the cell preserves its force. An
   entry justified only as "paraphrase" has not been reviewed; prune the
   vocabulary instead.
7. Add the module as `tests/<name>_test.py`. `scripts/test` already runs
   `unittest discover -s tests -p "*_test.py"`, so a module under `tests/`
   whose filename ends `_test.py` runs with no change to that script — while a
   module named `test_<name>.py`, the commoner convention elsewhere, is
   silently never discovered, which is exactly the failure class this work item
   exists to prevent.
8. Build the seeded drift fixture both checks are tested against: a removed
   row, an added row, a dropped `human-initiated`, and an invented `should`.
   Acceptance and Validation both require it, and items 1-7 would otherwise
   leave an implementer working the list as a checklist with no fixture and a
   failing acceptance criterion.

## Likely Files

- `tests/` — new test module for both checks, including the exception list.
  `scripts/test` needs no edit; its existing discovery pattern picks the module
  up.
- `src/lrh/skills/installer.py` — `SkillSource.skill_names()`, called by the
  roster test; read, not changed.
- `docs/reference/skills.md` — the subject. Expected to change only if the
  implementer resolves the `/lrh-config-skills` flag by fixing the cell rather
  than excepting it.
- `project/audits/docs/docs-audit-2026-12-13.md` — R1 and R2, the source.

## Validation

- `scripts/test` passes with both checks active against the catalog as landed.
- Each check demonstrably fails on a seeded fixture: a removed row, an added
  row, a dropped `human-initiated`, and an invented `should`.
- A token-boundary case is covered: a row whose frontmatter carries
  `report-only` does not satisfy the check merely because some cell contains
  `only`.
- A normalization case is covered: frontmatter's `(read-only,` and a cell's
  "Read-only." compare equal, and `/lrh-config-skills` is flagged rather than
  passing silently.
- A phrase case is covered: the seeded `by default` does not match a cell
  containing `by defaults`.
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
- Matching folds case and strips punctuation from both ends of a token, so
  frontmatter's `(read-only,` and a cell's "Read-only." compare equal.
- A multi-word seeded term matches only as a consecutive run of whole tokens,
  so `by default` does not match `by defaults`.
- Both checks fail on a seeded drift fixture and pass on the landed catalog.
- Both checks run under `scripts/test`, and every exception-list entry carries
  its own inline justification.

## Open Questions

- How wide should the curated vocabulary be before false positives outweigh the
  catch rate? Round 3 of PR #961 re-swept all 34 rows in both directions after
  its fixes and recorded 15 cells flagged in the dropped-qualifier direction,
  none of which was a defect; its record states no figure for the added-modal
  direction of that same re-sweep, and does not record the vocabulary it swept.
  Item 6 gives the measured figure for the vocabulary as seeded here, so the
  question is not whether the list will be long but which of the ten terms earn
  their place. All ten, by measured yield: `only` 6, `never` 6, `should` 4, `by
  default` 4, `read-only` 3, `must` 2, `report-only` 2, `proactively` 1,
  `cannot` 0, `human-initiated` 0 — 28 in all. Prune against that rather than
  intuition. `human-initiated` scores zero because #961's fix landed, not
  because the term is inert.
- Should the check cover `docs/reference/export-and-session-id-skills.md`,
  which covers 11 of the same skills and carries the same drift exposure? Not a
  drop-in. That page has no Purpose or When-to-use column, and it is three
  tables, not one: a session-ID table (Skill, Kind, Wraps, Invocation rule,
  Writes, Pointer format), an export table (Skill, Kind, Wraps, Invocation
  rule, Archive default, Confirm gate, Session pointer) and a deprecated-stubs
  table (Skill, Replacement, Notes). Two of those columns condense frontmatter,
  not one: Invocation rule, and the stubs table's Notes — whose cells read
  "Stub only; hands off with the same arguments." against a `description:`
  saying the stub is kept "only so the old name still resolves, and it hands
  off to" its replacement. The remaining columns would need their own
  frontmatter sources identified first.
- Is a frontmatter-to-prose check better expressed as a test, or as an `lrh
  validate` rule alongside the other control-plane checks?
  `project/work_items/resolved/WI-PROPOSALS-README-INDEX-SYNC.md` is prior art
  for the same shape of problem — a hand-maintained index against a real
  directory set — and solved it with a one-off script rather than a durable
  check, which is the trade-off this question has to settle.

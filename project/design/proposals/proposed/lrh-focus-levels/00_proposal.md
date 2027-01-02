---
id: PROP-LRH-FOCUS-LEVELS
type: design_proposal
title: "Focus Levels: Open, Guided and Strict, with Several Ranked Foci"
status: proposed
created_on: 2027-01-02
updated_on: 2027-01-02
implementation_status: not_started
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - "project/design/proposals/adopted/lrh-multi-focus-support/00_proposal.md"
  - "project/workstreams/proposed/WS-LRH-FOCUS-MODEL.md"
  - "project/memory/decisions/precedence_semantics.md"
  - "project/design/design.md"
  - "project/context/humans.md"
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
  - "project/design/proposals/adopted/lrh-land-execute/00_proposal.md"
---

# Focus Levels

## Summary

A focus should guide what agents choose to work on, not block work a person
asks for. This proposal defines three levels (open, guided and strict), makes
guided the default, and lets a project have several active foci in a ranked
order. Work items inherit focus from the workstream that contains them.

## Background / Motivation

`PROP-LRH-MULTI-FOCUS-SUPPORT` fixed the single-focus baseline (PRs #910 and
#947) and deferred three decisions to a design session with the owner. That
session was held from 2026-12-31 to 2027-01-02. This proposal records its
design; `WS-LRH-FOCUS-MODEL` records the three decisions.

**One focus wasn't enough.** LCATS had two large goals at once: finishing
WorldCon work and preparing a 1.0 release. Its focus covers only the first. Its
`WS-SIDECAR-SAFE-PROMOTION` workstream leaves `related_focus` empty "until a 1.0
focus exists", and its creation record gives LRH's single focus as the reason.
The owner still finds the concept valuable: it tells an agent looking for work
what matters now, and what belongs in the backlog instead.

**What a focus permits was never defined.** `project/context/humans.md:435-437`
calls focus a "filter" that "constrains what agents should work on". In
Replication Vector, `AGENTS.md` tells agents to raise a question instead of
proceeding when "the focus and work items do not authorize a change", so focus
became permission there. Most of that project's execution records come from Codex
(33 of the 35 that name an agent), and the owner recalls agents there being more
restrictive than Claude. LRH is used from Claude, Codex and Antigravity, so the
meaning has to be explicit enough for each to act on it the same way.

### Terms

- **Thread:** an ongoing line of work someone is following. It can span
  workstreams, bug reports and repositories. It describes what is happening.
  The session steward already models threads in a private `threads.yaml`
  (`PROP-LRH-WORK-DASHBOARD`, Decision 1).
- **Focus:** a chosen priority with an end point. It says what a project should
  work on next.

A thread need not be a focus. "Agentic Triage" in LRH is a thread spanning
several designs, workstreams and bug reports, and was never a focus.

## Prior Art Check

### Duplication search
- In-repo: Related: `project/design/proposals/adopted/lrh-multi-focus-support/00_proposal.md`
  (source of the deferred decisions; defines no levels) and
  `project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md` (threads,
  not foci).
- Sibling repos: None identified. Replication Vector and LCATS use foci but do
  not define levels.
- External libraries: None identified; this is LRH's own control-plane model.
- Recommendation: Proceed

### Demand search
- Work items: Related: `WI-LRH-PROJECT-UPDATE-SKILL` names the focus design
  session as a related dependency (not satisfied by this proposal).
- Proposals: Found: `PROP-LRH-MULTI-FOCUS-SUPPORT`, Decisions 5, 7 and 8
  (addressed here).
- Backlog: No matching entries.
- Recommendation: Link; close nothing.

## Design Decisions

### Decision 1: Three levels, with guided as the default

Options: focus as guidance only; focus as permission only; defined levels.

**Chosen: defined levels.** Guidance alone can't express a release sprint, and
permission alone is what made Replication Vector too restrictive.

| | **Open** | **Guided** (default) | **Strict** |
|---|---|---|---|
| When | No active focus | One or more ranked foci | A sprint or release |
| Agent looks for work | Uses goal and roadmap | Takes foci in order, then other ready work | Takes focus work only, then stops |
| A person asks for something outside the focus | Does it | Does it | Points out the mismatch, and does it if the person confirms |
| Agent finds unrelated work | Files it normally | Backlog by default | Backlog only |

Rules that hold at every level:

- Strict means "ask", never "refuse". A person can always override it,
  including for an urgent fix.
- A person who asks for a work item to be filed gets one. The last row covers
  work an agent finds by itself.
- Levels never loosen guardrails, a work item's `forbidden_actions`, or any
  confirmation gate.

### Decision 2: Strict names the foci it covers; open is never set

Options for where the level lives: on each focus; one project-wide switch; a
project setting that names the foci strict covers.

**Chosen: a project setting, `project/config/focus.yaml`, that names them.**

```yaml
mode: strict            # guided (default) or strict
strict_for:
  - FOCUS-RELEASE-1-0
```

- No file means `guided`. Open has no value: it is what having no active focus
  means.
- A level on each focus could contradict itself, with one strict focus beside a
  guided one.
- A bare project-wide switch would outlive its sprint: the next focus would
  silently start out strict. With `strict_for`, strict applies only while at
  least one named focus is active, then lapses by itself. The project is then
  guided if other foci are active, and open if none are.
- While strict applies, only the named active foci count as focus work.
- `lrh validate` reports an error for an unknown mode, for `strict` with an
  empty `strict_for`, and for an unknown focus id. Tools then act as `guided`,
  because a typo should not stop work. It warns when a strict setting has lapsed.

### Decision 3: Several active foci, in ranked order

Options: keep one; several with equal standing; several in ranked order.

**Chosen: several, ranked.** Ranking gives an agent one answer to "what next?",
and supplies the tie-break the adopted proposal required.

- `project/focus/current_focus.md` stays required and, while active, ranks
  first. Existing projects need no change.
- Further active foci live in `project/focus/active/*.md`, ordered by an
  integer `rank` (lowest first), then by id. Foci without a rank come last.
- The active foci are the files in those two places with `status: active`.
  Archived files never count, whatever their status: LRH's own archived
  `FOCUS-BOOTSTRAP` still says `active`.
- A work item is focus work if it is linked to any active focus, directly or by
  inheritance (Decision 8). Its place in line comes from the highest-ranked one.
- Keep the list short: two or three. This is advice, not a validation rule.

### Decision 4: Drafts are loaded; archive browsing is not built

The adopted proposal chose a registry of current, proposed and archived foci
(its Decision 5).

**Chosen: a smaller version.** Load drafts from `project/focus/proposed/*.md`
and show active foci and drafts in `lrh serve`. Drafts never affect what agents
choose. Archive views are dropped: this repo has archived three foci, and nobody
has asked to browse them.

### Decision 5: Keep the resolver and update it with the rules

Options: wire it in now; remove it; keep it unchanged; keep and update it.

**Chosen: keep and update.** It is the tested form of the precedence rules, and
`precedence_semantics.md` requires the record, code and tests to change
together. It still has no production caller. A future work-selection command,
such as the planned `/lrh-next`, is the likely first one.

This amends the adopted proposal's Decision 8, which said not to extend the
resolver for several foci until a consumer exists.

### Decision 6: Strict foci need an end and a review date

A forgotten strict focus does more harm than a forgotten guided one.

**Chosen:** a focus named in `strict_for` must have non-empty
`success_criteria` and a `review_date`, both already recommended fields in
`design.md` §15.1. `lrh serve` shows the level and flags a passed review date
for any active focus. `lrh validate` does not check whether the date has passed,
because its result should not change from one day to the next.

### Decision 7: One set of words for every agent

**Chosen:** the Decision 1 table becomes the canonical text in `design.md`.
`humans.md`, LRH's skills and the starter files for new projects use the same
definitions. Snapshots state the level in effect, so an agent that reads only a
snapshot still sees it.

### Decision 8: Work items inherit focus, and a focus can exclude parts

If a workstream is in focus, the work it contains should be too, without each
item saying so. The risk is that one broad workstream pulls in unfocused work.

Options:

- **A. Direct links only** (today). Exact, but every item needs relinking when
  the focus changes.
- **B. Copy the workstream's focus onto each new item.** Visible in each file,
  but copies go stale.
- **C. Inherit, in addition to direct links.** Transitive, with no limit on a
  broad workstream.
- **D. Inherit, but an item's own link replaces what it would inherit.**
- **E. The focus lists its workstreams.** Duplicates the links workstreams
  already hold in `related_focus`.
- **F. Option C plus exclusions on the focus.**

Measured on 2027-01-02 against LRH and LCATS `main`:

| | LRH | LCATS |
|---|---|---|
| Open items listed by an in-focus workstream | 22 | 16 |
| Of those, items that also name the focus directly | 22 | 16 |
| Still in focus if the focus changes and only workstreams are relinked, under C or F | 22 | 16 |
| The same, under D | 0 | 0 |

People already make focus transitive by copying the link by hand, and copies go
stale: two open LRH items link only to archived foci. Option D fails on existing
data, because each item's old copied link would override its workstream.

**Chosen: F.**

- **Only containment passes focus down:** a workstream's `work_items` and
  `children`, and `parent_id`. These are the links the planning tree already
  builds (`src/lrh/control/planning_tree.py:296-343`). A `related_workstreams`
  mention does not. `lrh validate` warns when an open item mentions a workstream
  but no workstream lists it; five open LRH items are in that state.
- **The whole chain counts,** so a sub-workstream's items inherit too.
- **A focus can exclude** workstreams or work items, with an `excludes` list in
  its frontmatter. Excluding a workstream stops focus passing through it. An
  exclusion applies only to that focus.
- **An item's own direct link still counts,** even if it or its workstream is
  excluded. `lrh validate` warns when an excluded item has one, since a link
  copied by hand would otherwise defeat the exclusion unnoticed.
- **Within one focus, directly linked items come before inherited ones,** so a
  broad workstream can't bury them.
- **Views say why** an item is in focus, for example "through `WS-RELEASE`".
- **New items are not given a copied link.** Skills add a direct link only when
  the item itself is a priority, or has no workstream in focus. Otherwise every
  item would count as direct, and neither ranking nor exclusions would work.
  Existing copied links stay valid.

Under guided, inheritance only affects order. Under strict, it widens what
agents may pick up, which is where exclusions matter most.

The cost is that the focus check lives in three places: core state
(`src/lrh/core_state.py:650`), the resolver
(`src/lrh/control_plane/precedence.py:121-126`) and the focus-scoped snapshot
(`src/lrh/assist/snapshot_cli.py:658`). The last two do not see workstreams
today. All three must use one shared function, or they will disagree.

## Precedence-Semantics Check

Checked against `project/memory/decisions/precedence_semantics.md`. This is a
real change to that record, not a clarification:

- **Focus stops filtering by default.** Today the resolver drops work items not
  linked to the active focus (`src/lrh/control_plane/precedence.py:121-126`),
  which is strict behavior. Under guided, all work items stay in scope and focus
  orders them. Under strict, it filters to the named foci.
- **"Focus narrows roadmap intent"** becomes: focus orders work under guided,
  and narrows it under strict.
- **Invariants 1 to 3 and 5 hold.** Runtime input still only narrows. A person's
  confirmation under strict is a decision made with the agent, not a runtime
  input to the resolver, so the resolver never widens scope.
- **Focus reaches work items through workstreams** (Decision 8). The record says
  nothing about inheritance today, so it must state the rule, and the resolver's
  input must carry containment links.
- **Invariant 4** changes to cover several foci: a runtime `focus_id` matches
  if it names any active focus, and narrows to it. One that matches none is
  still reported as a consistency issue.

The singular-focus statements to amend are `humans.md:431`, `:896`, `:1189`,
`:1733` and `:2058`, `design.md` §15.1 (`:438`), and
`docs/explanations/control-plane-model.md:45`.

## Non-Goals

- Does not add threads to a project's files. The steward's private thread map
  remains their home.
- Does not build `/lrh-next` or any other automatic work selection.
- Does not make `current_focus.md` optional.
- Does not hide active work from any view; that was fixed in PR #910.
- Does not change other repositories. Replication Vector's `AGENTS.md` would
  need its own edit to stop treating focus as permission, and LCATS would need
  its own new foci.
- Does not make strict a security control. It relies on agents following it.

## Implementation Plan

Several PRs, so a workstream (suggested: `WS-LRH-FOCUS-LEVELS`) with five work
items, filed after this proposal is adopted:

1. **Levels for a single focus:** `focus.yaml`, its validation, the strict
   requirements (Decision 6), and the guided and strict rules in the resolver,
   with `precedence_semantics.md` and its tests in the same change. Adds the
   canonical table to `design.md` and the definitions to `humans.md`.
2. **Inheritance and exclusions:** one shared function for whether, and why, an
   item is in focus; used by core state, the resolver and snapshots, with the
   precedence record updated in the same change. Adds `excludes` and the two
   validation warnings. Depends on 1.
3. **Several foci and drafts:** load `focus/active/` and `focus/proposed/`; add
   ranking to core state, snapshots and the resolver; update the precedence
   record again and amend the singular-focus statements. Depends on 2.
4. **Views:** active foci in order, drafts, the level in effect, review dates,
   and why each item is in focus, in `lrh serve`. Existing payload fields keep
   their names; `is_current_focus_related` starts to include inherited items
   with work item 2. Depends on 3.
5. **Skills and starter text:** use the shared definitions in the skills that
   choose, start or file work, stop copying focus links onto new items, and
   update the project bootstrap templates and this repo's `AGENTS.md`. Depends
   on 3.

Filing these schedules the chosen deferred items, which meets the last exit
criterion of `WS-LRH-FOCUS-MODEL`.

## Open Questions

- Making a different focus first means replacing `current_focus.md`. If that
  proves awkward, `rank` could apply to it too.

## Cross-References

- Source proposal: `project/design/proposals/adopted/lrh-multi-focus-support/00_proposal.md`
  (this amends its Decisions 5, 7 and 8; the rest stands)
- Decisions recorded in: `project/workstreams/proposed/WS-LRH-FOCUS-MODEL.md`
- Precedence record: `project/memory/decisions/precedence_semantics.md`
- Focus schema: `project/design/design.md` §15.1

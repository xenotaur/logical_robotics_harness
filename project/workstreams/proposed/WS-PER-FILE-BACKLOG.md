---
id: WS-PER-FILE-BACKLOG
kind: planning_node
title: "Per-File Backlog Entries Implementation"
status: proposed
stage: assessed
origin: design_review
summary: >
  Carry PROP-LRH-PER-FILE-BACKLOG from proposal to a delivered per-file
  backlog format: frontmatter schema and validation, read-only lrh backlog
  views, migration of LRH's own backlogs, a gated write side, and per-repo
  migration work items for Taurworks, LCATS, prosoc, Taurcode, and
  ReplicationVector.
related_focus: []
related_roadmap: []
related_design:
  - project/design/proposals/adopted/lrh-per-file-backlog/00_proposal.md
  - project/design/backlog.md
  - project/design/proposals/adopted/lrh-skills-target-aware-install/backlog.md
  - project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md
  - src/lrh/skills/_shared/prior-art-check.md
work_items:
  - WI-LRH-BACKLOG-SCHEMA-AND-VIEWS
exit_criteria:
  - "PROP-LRH-PER-FILE-BACKLOG adopted, with its Open Questions resolved or explicitly carried forward"
  - "lrh validate checks backlog entry frontmatter under project/backlog/ and lrh backlog list|search are implemented with tests"
  - "LRH's project/design/backlog.md and both proposal-local backlogs are migrated to project/backlog/, each legacy file replaced by a pointer stub, with lrh validate at 0 errors"
  - "No LRH skill or shared reference cites a project/design/backlog.md section by heading text, and the prior-art check's backlog step searches project/backlog/"
  - "The write side (lrh backlog add|close|organize with dedupe) is either implemented or recorded as deferred with its trigger condition"
  - "The /lrh-backlog-sweep legacy cleanup skill is either implemented or recorded as deferred with its trigger condition"
  - "A migration work item is filed in each of Taurworks, LCATS, prosoc, Taurcode, and ReplicationVector"
---

# Per-File Backlog Entries Implementation

## Purpose

This workstream carries `PROP-LRH-PER-FILE-BACKLOG` (proposed in
[PR #868](https://github.com/xenotaur/logical_robotics_harness/pull/868))
from design into a delivered backlog format: one Markdown file per backlog
entry under `project/backlog/{open,closed}/`, with minimal frontmatter that
LRH validates and on-demand `lrh backlog` views. It groups the proposal's
five implementation stages so that their ordering — read side before
migration, migration before write side — and their cross-repository reach
are tracked as one coordinated effort rather than as unrelated work items.

## Scope

- Define the backlog entry frontmatter schema and add frontmatter-only
  checks to `lrh validate`.
- Implement read-only `lrh backlog list|search`.
- Migrate LRH's own backlogs and repoint the skill references that cite them.
- Implement the write side (`add`, `close`, `organize`) once an automated
  writer needs it.
- Implement the `/lrh-backlog-sweep` legacy cleanup skill.
- File (not execute) migration work items in Taurworks, LCATS, prosoc,
  Taurcode, and ReplicationVector.

## Prior Art Check

### Duplication search
- In-repo: No existing backlog workstream or work item found. Tracked-file
  survey, excluding this workstream's own file:
  `git grep -i -l -E 'per-file backlog|PER-FILE-BACKLOG|lrh backlog' -- project/workstreams project/work_items src ':!project/workstreams/proposed/WS-PER-FILE-BACKLOG.md'`
  returned no matches (exit 1) at this branch's head `621de02a`; without the
  exclusion, the only match is this file. Governing design:
  `PROP-LRH-PER-FILE-BACKLOG`. Closest structural precedent:
  `WS-LRH-MEMORY-COMMAND` (resolved), which staged `PROP-LRH-MEMORY-COMMAND`
  into write, archive, read, and portability work items.
- Sibling repos: prosoc `WI-CARD-AUDIT-BACKLOG-SYNC` (project-local
  table-append helper with row dedupe, merged in prosoc PR #148 on
  2026-11-13).
- External libraries: Backlog.md (`MrLesk/Backlog.md`) — assessed in the
  proposal; its file layout is borrowed, the tool is not adopted.
- Recommendation: Proceed.

### Demand search
- Work items: None found.
- Proposals: `PROP-LRH-PER-FILE-BACKLOG` — the governing proposal, not a
  competing one.
- Backlog: No matching LRH entry; prosoc `backlog.md` § "Tooling" records
  automated appends as implemented by `WI-CARD-AUDIT-BACKLOG-SYNC`.
- Recommendation: Link prosoc `WI-CARD-AUDIT-BACKLOG-SYNC` from prosoc's
  migration work item, so that work item retargets the helper.

## Work Items

Item 1 is filed as `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`; `work_items:` is
populated as each later item is filed. The planned items, in delivery order,
are:

1. **Schema, validation, and read-only views** — frontmatter schema; `lrh
   validate` checks (lowercase-kebab ID equal to the filename stem and unique
   across `open/` and `closed/`, `title` present, status vocabulary,
   status/bucket agreement, `noted` date, `promoted_to` when promoted, `(kind,
   subject)` uniqueness among open and deferred entries, `revisit_when` for
   `deferred`, the `closed` date, `related:` shapes, misplaced files under
   `project/backlog/`, stray legacy files); `lrh backlog list` (filters
   `--status`, `--kind`, `--priority`, `--all`; open entries by default; text,
   table, and JSON output) and `lrh backlog search` (including legacy
   content). Filed as `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`.
2. **Migrate LRH** — convert the entries in `project/design/backlog.md` (50
   as of 2026-12-15) and the two proposal-local backlogs, resolved and
   obsolete ones into `closed/` with a `closed` date; replace each legacy
   file with a pointer stub that passes the proposal's Decision 7 stub test;
   repoint references that cite an entry by heading text (for example, as of
   2026-12-15, `src/lrh/skills/_shared/chain-defaults.md:7`,
   `src/lrh/skills/lrh-work-item/SKILL.md:249`,
   `src/lrh/skills/lrh-review-response/SKILL.md:198`, and
   `src/lrh/skills/lrh-implement/references/execution-session-reference.md:310`)
   and their installed skill copies; update the prior-art check's backlog
   step (`src/lrh/skills/_shared/prior-art-check.md:99`). Other pointers to
   the backlog file as a whole (for example
   `src/lrh/prompt_workflow_slug.py:551` and
   `src/lrh/skills/lrh-land/references/land-workflow.md:256`) keep resolving
   through the stub; repoint them in the same pass. Depends on item 1.
3. **Write side** — `lrh backlog add` (ID and `(kind, subject)` dedupe),
   `close`, and `organize`. Gated: started only when a skill needs to write
   entries automatically (for example, audit-finding collation). Depends on
   items 1 and 2, preserving the read-side, then migration, then write-side
   order stated in Purpose.
4. **Downstream migration work items** — one filed in each of Taurworks
   (2 entries), LCATS (about 30 entries plus a pointer entry for the
   Gettenberg register), prosoc (about 43 table rows plus prose sections),
   Taurcode (1 entry), and ReplicationVector (1 entry). Executed in those
   repositories, on their own schedules. Depends on item 2, so each
   repository migrates against a proven LRH migration.
5. **Legacy sweep** — the `/lrh-backlog-sweep` skill: propose-then-confirm
   conversion of stray legacy backlog content into entry files, restoring the
   stub. Depends on item 1; does not wait for the write side, because agents
   create entry files directly until then.

## Exit Criteria

- `PROP-LRH-PER-FILE-BACKLOG` is adopted, with its Open Questions resolved or
  explicitly carried forward.
- `lrh validate` checks backlog entry frontmatter under `project/backlog/`,
  and `lrh backlog list|search` are implemented with tests.
- LRH's `project/design/backlog.md` and both proposal-local backlogs are
  migrated to `project/backlog/`, each legacy file is replaced by a pointer
  stub, and `lrh validate` reports 0 errors.
- No LRH skill or shared reference cites a `project/design/backlog.md`
  section by heading text, and the prior-art check's backlog step searches
  `project/backlog/`.
- The write side is either implemented or recorded as deferred with its
  trigger condition.
- The `/lrh-backlog-sweep` legacy cleanup skill is either implemented or
  recorded as deferred with its trigger condition.
- A migration work item is filed in each of Taurworks, LCATS, prosoc,
  Taurcode, and ReplicationVector.

## Non-Goals

- Does not complete the Taurworks, LCATS, prosoc, Taurcode, or
  ReplicationVector migrations — this
  workstream closes once their work items are filed; each repository owns
  its own execution.
- Does not change work items, workstreams, or proposals, or how backlog
  entries are promoted to them.
- Does not build the write side speculatively — item 3 waits for an
  automated writer.
- Does not decide the proposal's Open Questions; those are settled at
  proposal review or adoption.

## Open Questions

- ~~Should item 1 wait for the proposal's adoption, or can it start once the
  `project/backlog/` location question is settled in review?~~ Answered: it
  waits for adoption (`WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` Non-Goals), following
  the `WS-LRH-MEMORY-COMMAND` precedent.
- ~~During migration, should the prior-art check search both the legacy file
  and `project/backlog/` until all four repositories have migrated?~~
  Answered: yes; `lrh backlog search` and the prior-art check read non-stub
  legacy content labelled `legacy` (proposal Decision 6).
- If no automated writer appears, is recording the write side as deferred
  enough to close this workstream (as the exit criteria currently allow)?

## Relationship to Design

- Design proposal: `project/design/proposals/adopted/lrh-per-file-backlog/00_proposal.md`
- Structural precedent: `project/workstreams/resolved/WS-LRH-MEMORY-COMMAND.md`
- Current backlog: `project/design/backlog.md`

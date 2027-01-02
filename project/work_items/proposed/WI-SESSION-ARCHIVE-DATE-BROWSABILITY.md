---
resolution: null
blocked_reason: null
blocked: false
id: WI-SESSION-ARCHIVE-DATE-BROWSABILITY
title: Investigate and resolve Claude raw-archive date-browsability vs. Codex's date-partitioned layout
type: investigation
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-SESSION-ARCHIVE-SYNC
related_design:
  - project/design/proposals/adopted/lrh-session-archive-sync/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - create_report
forbidden_actions:
  - force_push
  - delete_branch
  - migrate_existing_raw_archive_without_confirmation
acceptance:
  - The layout asymmetry (Codex exports/<YYYY>/<MM>/... vs. Claude raw/<slug>/<session-id>.jsonl) and its load-bearing consumers are documented with evidence
  - At least the four candidate approaches the user named, plus a non-physical view/index approach, are presented to the user with pros/cons before any implementation begins
  - The user has explicitly chosen a direction before any code change or migration is made
  - The chosen direction is implemented (or, if the decision is to wait/defer, that decision and its trigger condition are recorded instead)
  - If any existing archived file is moved or restructured, bucketlib.archived_copy()'s independent path re-derivation and prompt_workflow_memory.py's memory-sync path convention are confirmed still correct, not just the primary sync path
  - Until a confirmed migration writes its marker, sync keeps writing raw/<project-slug>/ and moves nothing; readers check both layouts
  - After the marker, new and re-synced Claude transcripts and sidecars are written under claude/sessions/<YYYY>/<MM>/<project-slug>/, and each full sync moves what it finds in raw/<project-slug>/ other than memory/, without losing any copy that differs
  - The migration has a dry run, requires the user's confirmation and a prior clone of raw/, and verifies file counts and checksums
  - lrh validate reports 0 errors
required_evidence:
  - manual_review
  - lrh_validate
  - investigation_notes
artifacts_expected:
  - investigation_notes
  - src/lrh/prompt_workflow_sessions.py
  - src/lrh/sessions_workflow.py
  - experimental/rescue_claude_sessions/bucketlib.py
---

# Investigate and resolve Claude raw-archive date-browsability vs. Codex's date-partitioned layout

## Summary

Codex exports are organized for human browsing by date
(`~/.local/share/lrh/session-archive/codex/exports/<YYYY>/<MM>/<export-id>/`);
Claude's mirrored session archive is not
(`~/.local/share/lrh/session-archive/raw/<project-slug>/<session-id>.jsonl`).
At hundreds of sessions, the flat slug-keyed layout is harder to browse than
the date-partitioned one. Investigate the real options for resolving this
asymmetry and land on a decision with the user before implementing anything.

## Problem / Context

`mirror_transcript()` (`src/lrh/prompt_workflow_sessions.py:879`)
computes the Claude archive destination purely from project-slug and
session-id (`prompt_workflow_sessions.py:912`) — no timestamp of any kind is
used. This mirrors Claude Code's own on-disk `~/.claude/projects/<slug>/`
naming convention, per `project_slug_for_path()`'s own docstring
(`prompt_workflow_sessions.py:1265`), which appears to be the only reason
for the current shape — no design rationale for "why not date" was found in
`PROP-LRH-SESSION-ARCHIVE-SYNC` or `project/memory/decision_log.md`.

This shape is not purely cosmetic, though — two other places independently
depend on it:

- `experimental/rescue_claude_sessions/bucketlib.py:48-50`'s `archived_copy()`
  **independently re-derives** the same `raw/<slug>/<session-id>.jsonl`
  path to check whether a live transcript has already been archived;
  `archive_split_transcripts.py:145` gates a destructive operation
  (moving stale duplicates aside) on that check.
- `src/lrh/prompt_workflow_memory.py:1336` writes memory sync to
  `raw/<slug>/memory/**`, explicitly documented as matching `sessions
  sync`'s own `raw/<slug>/` layout (lines 1297-1298).

When this item was filed (later checked; see Decision), there seemed to be no cheap, reliable date signal available today: a Claude
session JSONL's `timestamp` field is not on line 1 (first appears around
line 4 in a sampled live transcript), and file mtime — the only other
candidate — reflects when a file was last touched or copied, not
necessarily when the session happened, so naively bucketing by mtime risks
misdating sessions moved or resynced later.

A prior design pass in this session recommended, as a starting point, *not*
physically migrating `raw/` at all: instead building a date-organized view
(index or symlink tree) alongside the existing slug-keyed layout, since
`lrh sessions report` (then planned, since implemented at
`src/lrh/sessions_workflow.py:580`) would be a natural base for such a view. That recommendation is the **starting point for this
investigation, not its predetermined conclusion** — the user has asked that
this item genuinely re-open the option set at implementation time.

### Duplication search
- In-repo: No existing date-organized view or migration tooling found for
  the `raw/` archive.
- Sibling repos: None identified.
- External libraries: None identified — this is LRH-specific archive
  layout policy.
- Recommendation: Proceed.

### Demand search
- Work items: None found requesting this directly; this item originates
  from a same-session observation, not a pre-existing request.
- Proposals: `PROP-LRH-SESSION-ARCHIVE-SYNC` documents the current `raw/`
  layout as a given (`00_proposal.md:210`) but does not discuss
  date-browsability.
- Backlog: No matching entries found.
- Recommendation: No action beyond this item.

## Decision

**Chosen by the user on 2026-12-31:** migrate once to a date-based layout, now,
with a sweep that keeps moving anything written to the old location. This is a
variant of option 5 below: it does not wait for sessions to close, and memory
mirrors stay where they are.

**Facts observed that day** (one machine's archive):

- `raw/` held 165 project folders (133 from worktrees), median 3 entries,
  maximum 33. Growth is in the number of folders.
- 413 transcripts, of which 94 no longer existed under `~/.claude/projects`, so
  the archive cannot be rebuilt by syncing again.
- 51 session IDs appeared under more than one project folder, so the project
  folder has to stay in the new path.
- Every transcript sampled for a start time had one (411 of 411, 405 within the
  first 10 lines). File modification month differed from it for 326.

**Why this option.** A view alone (option 1) helps browsing but leaves `raw/`
growing indefinitely. Better timestamping (option 2) is not a separate step,
because every sampled transcript already had a start time. Waiting (option 4)
only adds files to move. A new-sessions-only change (option 3) keeps two layouts for
good. Supporting both layouts while waiting to migrate (a variant of 3 and 5)
adds temporary code, and a resumable session is never surely finished. The
remaining hazard of a plain one-time move is an older `lrh` recreating
`raw/<project-slug>/`, which the sweep repairs.

## Scope

In scope: the Claude transcript mirror layout, its readers, an explicit
migration command and the sweep. Out of scope: memory mirrors
(`raw/<project-slug>/memory/`), `history/`, and the Codex, Antigravity and
export layouts.

## Required Changes

1. Add a migration command under `lrh sessions` that is a dry run by default,
   listing every old and new path. Applying it requires the user's confirmation
   and a prior clone of `raw/` (`cp -c -R`). It verifies file counts and
   checksums and only then writes a marker in the archive root. No other command
   writes that marker.
2. Without the marker, sync writes `raw/<project-slug>/` as today and moves
   nothing.
3. With the marker, write transcripts to
   `claude/sessions/<YYYY>/<MM>/<project-slug>/<session-id>.jsonl`, with the
   sidecar directory beside it. Affects `mirror_transcript()` and the dry-run
   message in `sessions_workflow.py`.
   - The month is the UTC month of the session's first timestamp. Use
     `claude/sessions/undated/<project-slug>/` when none can be read.
   - Before computing a date, reuse the folder where that project and session
     already are, so a session never has copies in two months. Only `undated/`
     entries move, once a start time can be read.
   - Sidecars go with their transcript. Sync processes sidecar files before the
     transcript, so take the folder and month from the owning transcript, not
     from the order of processing. Those with no transcript anywhere go to
     `undated/`.
4. With or without the marker, readers check both layouts:
   `_archived_claude_child_ids()` and the rescue script's
   `bucketlib.archived_copy()`. They include `undated/` and skip
   `conflicts/`, as does the lookup for a session's existing folder.
5. With the marker, each full sync sweeps `raw/<project-slug>/`, except
   `memory/`. The migration uses the same rules:
   - When one copy is a byte prefix of the other, keep the longer one at the
     destination and drop the shorter.
   - Otherwise keep both: put the old copy under
     `claude/sessions/conflicts/<project-slug>/`, keeping its relative path
     (including the session subfolders) with a content hash added to the file
     name, and report it. Never delete a copy that differs other than as a
     prefix.
   - Hold an exclusive lock while moving. An older `lrh` takes no lock and can
     replace a file in `raw/` at any moment, so first rename the source
     atomically into a private staging folder in the archive root. Copy from
     there, verify, and delete only the staged file. A file written to the old
     path afterwards waits for the next sweep.
   - Each sweep and migration first finishes whatever an interrupted run left
     in staging. Readers also treat a staged file as archived.
6. Update tests, `docs/reference/cli/sessions.md`,
   `PROP-LRH-SESSION-ARCHIVE-SYNC`, and
   `lrh-implement/references/execution-session-reference.md` with its installed
   copies.

Related work changes the same sync code: `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY`
(filed) and `WI-SESSION-ARCHIVE-SYNC-CLOSEOUT-SCOPE` (proposed in PR #1006).
Whichever lands later adapts to the earlier. A closeout-scoped sync follows the
same marker rule for the sessions it mirrors and does not sweep.

## Implementation notes

From the last two cold reviews of PR #1042. They refine Required Changes and have
not been through their own PR review.

- Staging paths: keep each file's path relative to `raw/` inside staging, and
  never rename over a staged file. Same-named files from different projects
  could otherwise overwrite each other and lose data.
- Locking: every write to the new layout, and the lookup for a session's
  existing folder, takes the lock, including `mirror_transcript()`.
- Temp files: the sweep skips an older sync's `.*.tmp` files and does not remove
  directories such a sync may be about to use.
- Dry runs: neither a migration nor a sync dry run moves anything, including
  staged leftovers.
- Readers: check `raw/`, then staging, then the new layout.
- A rerun of an interrupted migration resolves files already moved through the
  prefix and conflict rules.
- Verification counts account for dropped prefix copies and conflict copies.
- `cp -c -R` is the macOS clone form; say how the command confirms a clone.
- The frontmatter's `expected_actions` and `artifacts_expected` do not yet list
  the new command, docs and tests.

## Investigation Goals

Present the user with, at minimum, these candidate directions before any
implementation, and let them choose (or propose a variant/combination):

1. **A non-physical date-organized view** (index or symlink tree) over the
   existing slug-keyed `raw/` archive, generated at sync time from the
   timestamp `lrh sessions sync` already observes when it mirrors a file —
   no migration, no change to either load-bearing consumer above. (Prior
   recommendation; not predetermined.)
2. **Better timestamping** — establish a reliable, cheap date signal (e.g.
   read past the JSONL header lines once and cache the result, or define
   and document a trustworthy mtime-preservation contract through the
   mirror path) as a prerequisite for any date-based feature, view or
   otherwise.
3. **Fix save-and-search going forward, with backward compatibility to the
   old view** — change `mirror_transcript()`'s destination for newly
   synced sessions only, leaving already-archived sessions in place under
   the old shape, with both shapes supported by any tooling that reads the
   archive.
4. **Wait as sessions accumulate** — defer any change until the volume or
   pain justifies the migration cost; record the trigger condition (e.g. a
   session count threshold) that should prompt revisiting this item.
5. **Migrate after all existing sessions are closed** — a one-time physical
   migration of the full `raw/` tree to a date-based layout, performed only
   once no session is actively writing to it, updating both dependent
   consumers (`bucketlib.archived_copy()`, `prompt_workflow_memory.py`'s
   memory-sync path) in lockstep.

For each, evaluate against: risk to the two documented load-bearing
consumers, migration cost for already-archived sessions, and whether it
actually solves the stated browsing problem at hundreds-of-sessions scale.

## Suggested Diagnostics

- Confirm current archive size (`find <archive-root>/raw -name '*.jsonl' |
  wc -l`) to ground "hundreds of sessions" against the actual count.
- Confirm whether `lrh sessions sync` has access to a trustworthy
  per-session timestamp at mirror time (it observes the live source file
  directly, before any copy-related mtime changes could occur) as the basis
  for option 1's index, if chosen.
- Re-verify `bucketlib.archived_copy()` and the `prompt_workflow_memory.py`
  memory-sync path against current code before finalizing any option that
  touches the physical layout, since prior findings could drift.

## Non-Goals

- Do not implement any specific option until the user has chosen one.
- Do not touch Codex's `exports/<YYYY>/<MM>/` layout — it is not part of
  the asymmetry being resolved and is not itself load-bearing elsewhere.
- Do not silently migrate or restructure existing archived files as a side
  effect of investigation.

## Acceptance Criteria

- Options are presented and a direction is explicitly chosen by the user.
- The chosen direction is implemented, or a defer decision with a trigger
  condition is recorded.
- Without the marker, sync writes the old layout and moves nothing; readers
  check both.
- With the marker, new and re-synced transcripts and sidecars land in the
  date-based layout, and each full sync moves what it finds in the old location
  without losing any copy that differs.
- The migration has a dry run, requires confirmation and a clone of `raw/`, and
  verifies counts and checksums.
- Both documented load-bearing consumers are confirmed correct if the
  physical layout changes.
- `lrh validate` reports 0 errors.

## Validation

- `lrh validate`
- `scripts/test` (if any code changes are made)

## Risk Notes

- The two independent path-construction sites
  (`mirror_transcript`/`bucketlib.archived_copy()`) are the main regression
  risk for any option that touches the physical layout — changing one
  without the other breaks `archive_split_transcripts.py`'s dedup-gate
  check silently, which given its own stated safety posture ("Archive
  stale transcripts; never delete... Only archive a copy proven to be a
  byte-exact prefix") is a real, not hypothetical, risk.

---
id: WI-LRH-STEWARD-SNAPSHOT-REPORT
title: "Steward snapshot report: shared view code, a Markdown report with sections and scope, and one Needs you order"
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SESSION-STEWARD
related_design:
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
depends_on:
  - WI-LRH-STEWARD-DASHBOARD-POLISH
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - add_cli_command
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "read or write the live claude/triage store in tests (synthetic fixtures and temporary paths only)"
  - "commit session titles, questions or any other content from a real snapshot"
  - "compute a group, count, staleness mark or order separately in one renderer (both use the shared view code)"
  - "read missing or incomplete scan data as no hard stops"
  - "implement snapshot build --carry-from (D8) or any /lrh-steward-* skill"
  - "raise schema_version"
  - "add a runtime dependency"
acceptance:
  - "One module computes the groups, counts, staleness and order for both renderers; a test renders the same snapshot as the page and as Markdown and finds the same sessions, in the same order, in each Needs you group"
  - "lrh steward snapshot render --format markdown writes to stdout, or to --out when given; --sections takes any of table, stand and archive (default all three); --scope takes machine (default), session:<id>, repository:<owner/repo> or thread:<id> with its descendants; a malformed value, a session or thread id that is not in the snapshot, or either option with an HTML format exits 2"
  - "Needs you on the page and in the report follows the Decision 5 order (read first, one click, more involved, then untriaged signals); a real decision is never listed as one click, an ask with no surface counts as typed, and a session named by a steward-raised issue appears once, under that issue, with no invitation to click, and still counts as waiting on the maintainer"
  - "The snapshot accepts an optional top-level steward_issues list and an optional ask.surface (card or text); the validator checks both, the build reads steward_issues from the judgments file, and the build sets ask.surface from certain scan findings only, ignoring any value in the judgment"
  - "A session's hard_stops hold the scan's stops and the judgment's own, without duplicates, including when the scan has no usable result"
  - "The build stores optional folder_status and scan_status on each session, and the archive section uses them: a done session with a missing folder or transcript and no hard stop is listed as a candidate that can't be woken, and one whose hard stops are unknown is never listed as a candidate"
  - "No snapshot value can add a heading, link, table cell, code fence or HTML to the report; tests cover each"
  - "docs/reference/cli/steward.md and docs/reference/schemas/steward-snapshot.md describe all of this; scripts/test passes; lrh validate reports 0 errors"
---

## Summary

Give the steward snapshot a Markdown report for chat beside the dashboard page.
Both are drawn from one set of view code, in one order, so they cannot disagree.

## Problem / Context

This is step D7 of the dashboard track in `WS-LRH-SESSION-STEWARD`, designed in
`PROP-LRH-WORK-DASHBOARD` Decisions 4 and 5 (amended 2026-12-19). The digest
and archive skills (workstream steps 6 and 7) wait for it and for D8.

What stands in the way today:

- **No chat view.** `lrh steward snapshot render` writes only the HTML page, so
  a steward writes its chat tables by hand.
- **View logic lives inside the HTML renderer.** `needs_group`, `staleness`,
  `subtree_counts` and the rest are in `src/lrh/steward_dashboard/render.py`,
  mixed with markup. A second renderer would copy them.
- **The order hides what is quick.** Needs you is grouped by kind of ask and
  does not say which questions are already shown as a box to click.
- **Steward-raised issues have no place** in the snapshot.
- **A hard stop is lost.** `src/lrh/steward_build.py` takes `hard_stops` from
  the scan alone, so `transcript_unidentified`, which only
  `/lrh-session-triage` can find, never reaches the snapshot.
- **A missing folder or transcript is not recorded.** The report must list such
  a session as a candidate that can't be woken, but the build only prints
  `evidence_status` and `scan_status` warnings and stores neither. A session
  with no usable scan also has no `hard_stops` field, which must not be read as
  "no hard stops". This gap was found while filing this work item; Decision 4 is
  amended in the same PR to add the two fields.

### Duplication search
- In-repo: Related: `src/lrh/steward_dashboard/render.py`, the page this extends.
  No Markdown report of a snapshot exists.
- Sibling repos: None identified
- External libraries: None needed; the report is plain text
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: `PROP-LRH-WORK-DASHBOARD` implementation step 8 (D7), which this
  work item fulfils
- Backlog: No matching entries
- Recommendation: No action

## Scope

- Shared view code, used by the page and the report
- The Markdown report, with `--sections` and `--scope`
- The new Needs you order on both
- The snapshot fields these need, in the build, validator and docs

## Required Changes

1. **Shared view code.** Move the derived facts out of
   `src/lrh/steward_dashboard/render.py` into a new module beside it: groups,
   counts, thread tree, staleness, untriaged signals and order. It returns data,
   with no HTML or Markdown. The page then renders from it.
2. **Order** (Decision 5), replacing `NEEDS_GROUPS`:
   1. *Read first:* steward-raised issues, then outside steps (`user_actions`
      and `outside_step` asks, even when shown as a box).
   2. *One click:* asks with `surface: card`, as merges, close-outs (moot
      questions included), then other replies.
   3. *More involved:* typed asks in the same three categories, then real
      decisions.
   4. Untriaged signals, still unverified and not counted.

   A session named by an issue is listed under the first issue that names it,
   with its question but no ready reply or Copy button. An issue that names a
   session not waiting on the maintainer shows only its title and ID.
3. **Snapshot fields**, all optional, with no `schema_version` change:
   - `steward_issues[]`: `{id, sessions, step, facts, evidence, raised_at,
     message_sent_at}`. `id`, `sessions`, `facts` and `raised_at` are required;
     ids are unique; `facts` is at most 300 characters.
   - `ask.surface`: `card` or `text`.
   - `sessions[].folder_status` and `sessions[].scan_status`: the `folder_status`
     from evidence and the `status` from the scan, copied as reported.
4. **Build** (`src/lrh/steward_build.py`):
   - Copy `steward_issues` from the judgments file, as for `user_actions`.
   - Set `ask.surface`: a certain `open_question` gives `card`; otherwise a certain
     `open_offer` with no `open_question` gives `text`; otherwise leave it out. A
     finding is uncertain when its detail starts with `uncertain:`.
   - Add the judgment's `hard_stops` (a list of strings, checked) to the scan's.
   - Store the two status fields.
5. **Report** (a new Markdown renderer and `src/lrh/cli/main.py`):
   - `table`: threads × lifecycle counts, nested as in the thread tree, plus
     Unsorted.
   - `stand`: Needs you in the order above, then Parked and Ready to start.
     Ready replies are in code blocks, with the page's staleness reasons and
     pinned heads.
   - `archive`: ready to archive; candidates not yet woken (`done`, no hard
     stop), with those that can't be woken marked; `done` or
     `ready_to_archive` but blocked, with each hard stop, or "hard stops
     unknown" when there is no usable scan; clean up first (`cleanup`), with the
     next step.
   - Every session is shown as its plain title and session ID.
   - A narrower `--scope` keeps issues and outside steps that name an in-scope
     session. Ready to start entries and unplaced inbox rows name no session, so
     they appear only for `machine`. For `repository`, the report says how many
     sessions have no recorded repository. The report always names its scope and
     the snapshot time.
   - Warnings go to stderr, so stdout holds only the report.
6. **Tests** for each change, with synthetic fixtures, including the old
   snapshot fixtures, which must still validate and render.
7. **Docs:** `docs/reference/cli/steward.md` and
   `docs/reference/schemas/steward-snapshot.md`. In
   `src/lrh/skills/lrh-session-triage/references/report-format.md`, replace the
   note that the judgments format "is not defined yet", and update its installed
   copies the usual way.

## Non-Goals

- `snapshot build --carry-from` and a merge key for `ready_to_start` (D8).
- The `/lrh-steward-*` skills, archive plans, and any change to triage's
  verdicts. Until the archive step changes triage, a session with a missing
  folder is usually judged `cleanup` and is listed there.
- A `folder` scope, links to sessions in the report, or publishing the page.
- Any other change to the page's layout.

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test --log
- lrh validate
- lrh steward snapshot validate tests/fixtures/steward/snapshot_valid.json
- lrh steward snapshot render tests/fixtures/steward/snapshot_valid.json --format markdown

## Risk Notes

- **Moving code can change the page.** Move the view code first, with the page's
  tests unchanged, and change the order in a separate commit.
- **Titles and questions are untrusted text.** The report is read in chat, where
  Markdown is live, so escaping needs its own tests: pipes, newlines, backticks,
  brackets, HTML and bare URLs.
- **An older `lrh` drops the new fields silently.** The design accepts this for a
  private file that is rebuilt often.

---
id: WI-LRH-STEWARD-DASHBOARD-RENDER
title: "lrh steward snapshot render: the work dashboard page from a steward snapshot"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented in PR #905: `lrh steward snapshot render` turns a valid steward snapshot into the self-contained work dashboard page (PROP-LRH-WORK-DASHBOARD Decisions 5-6), with tests and docs.'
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
depends_on:
  - WI-LRH-STEWARD-SNAPSHOT-SCHEMA
blocked_by: []
expected_actions:
  - add_cli_command
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "read or write the live claude/triage store (tests use synthetic fixtures and temporary paths only)"
  - "create or publish an artifact (render writes a local file; publishing is /lrh-steward-digest's job)"
  - "call the network or Claude desktop app session tools from render, or have the page load any external resource (scripts, fonts, styles, images)"
  - "link to anything but https:// URLs found in or derived from snapshot data; never emit claude:// or other session links"
  - "implement lrh steward snapshot build or threads resolve (dashboard track D3-D4)"
  - "add a runtime dependency or a front-end framework"
acceptance:
  - "lrh steward snapshot render PATH [--out PATH] [--format artifact|standalone] [--check] validates the snapshot with the D1 validator, refuses to render on any error (exit 1, nothing written), prints warnings to stderr, and exits 2 for a usage error or an unreadable or unparsable file"
  - "The page follows PROP-LRH-WORK-DASHBOARD Decision 5's order: a count header with the snapshot time; Needs you; a Threads tree with status counts at every node that drills into a session table; Parked; Ready to close; Unsorted; then Ready to start"
  - "Needs-you cards follow Decision 6: exact sidebar title and group, the quoted question, evidence and its age, and, when ready_reply is present, the reply with a Copy button and every head SHA it locks; a card is marked 'check before sending' when it has no verified evidence, when its evidence or any locked PR's check is more than 24 hours older than generated_at, or when any locked SHA differs from that PR's recorded head"
  - "Every text value is HTML-escaped; the embedded snapshot JSON cannot close its script element; status is shown as text plus a shape, never colour alone; snapshot text is shown exactly as written, with no markup applied; the page makes no external requests and links only https:// URLs and same-page #anchors"
  - "The template ships in the wheel; unit and CLI tests cover every section, escaping, stale marking and link rules on synthetic fixtures; scripts/test passes; lrh validate reports 0 errors; docs/reference/cli/steward.md documents the subcommand"
---

# WI-LRH-STEWARD-DASHBOARD-RENDER

## Summary

Add `lrh steward snapshot render`: it turns a steward snapshot (schema v1,
`WI-LRH-STEWARD-SNAPSHOT-SCHEMA`) into the work dashboard page that
`PROP-LRH-WORK-DASHBOARD` Decisions 5-6 describe, as one self-contained HTML
file ready to publish as a private claude.ai artifact. This is D2 of the
dashboard track in `WS-LRH-SESSION-STEWARD`.

## Problem / Context

The proposal chose a plain private artifact rendered from the snapshot, with
the snapshot embedded as JSON and republished at the same URL on each
refresh: the `lrh pr-brief` pattern (Decision 5). D1 (PR #900) defined and
validates the snapshot; nothing yet turns one into a page.

The proposal expected Phase 1 (a hand-run steward publishing a prototype
page) to run before D2, with D2 turning the prototype into the template.
Phase 1 has not run: no artifact has been created in this track. This item
therefore authors the template directly from Decisions 5-6 and the schema
doc, and Phase 1 can use D2's output instead of a hand-made prototype.

### Prior art check

- **Duplication search:** `src/lrh/pr_brief/render.py` and
  `templates/briefing.html` (`lrh pr-brief render`) are the pattern to follow:
  a packaged HTML template, plain-Python validation, `inline()` escaping, an
  `artifact|standalone` format and `--check`. `src/lrh/serve_triage.py` holds
  view models for `lrh serve` swimlanes, not a page from a snapshot;
  `src/lrh/dependency_maps/render.py` renders dependency maps. Verdict:
  proceed as a new module that follows pr-brief's template, format and CLI
  shape. It uses plain `html.escape` rather than pr-brief's `inline()`,
  which applies backtick and bold markup and would alter exact titles.
- **Demand search:** `PROP-LRH-WORK-DASHBOARD` Implementation Plan item 2 and
  `WS-LRH-SESSION-STEWARD`'s dashboard track (D2) name this item; no backlog
  entry. Verdict: link to both; close nothing.

## Scope

- A new package `src/lrh/steward_dashboard/` (`render.py`,
  `templates/dashboard.html`) and its `package-data` entry.
- A `render` subcommand under `lrh steward snapshot`.
- Reference docs for the subcommand.

## Required Changes

1. **Render module.** `render(snapshot, *, output_format)` returns the page.
   It runs `steward_snapshot.validate_snapshot` first and refuses on any
   error. All derived figures (counts per status and per thread node, ages,
   staleness) are computed from `sessions`, `prs` and `generated_at`, never
   stored (schema doc, Content limits).
2. **Page sections, in order** (Decision 5):
   - **Header:** counts (sessions, waiting on you, working, parked, ready to
     close, Unsorted) and `generated_at` with the generator. A small inline
     script may show the age relative to now; the static timestamp is the
     fallback.
   - **Needs you:** `user_actions` first, then `waiting_on_user` sessions
     in groups shown in Decision 5's order: outside steps (including
     `ask.kind: outside_step` asks with no `user_actions` entry), merges,
     one reply to resume, real decisions, then close-outs (moot, and
     closeouts to redo) last. Every waiting session appears in exactly one
     group: the first that matches, in this order: `outside_step`; `moot`
     (whatever `task_done` says); `real_decision`; a `closeout` gate with
     `task_done`; a `merge` gate; anything else (`simple_yes` or `choose`).
     Every ask kind is covered, so no session is left out.
   - **Threads:** the declared tree, with lifecycle counts at every node
     (a node counts its descendants), each node opening a table of its
     sessions (title, group, lifecycle, next step or question, PRs, last
     verified).
   - **Parked** (`waits_on`, `trigger`, `since`, `fired`), **Ready to close**
     (`ready_to_archive` with the `work_remains` verdict), **Unsorted** (with
     `candidates`) and **Ready to start**.
3. **Cards** (Decision 6): exact sidebar title and group, `ask.question`,
   and evidence (`verified.method` and its age). `ask.ready_reply` is
   optional for `outside_step`, `real_decision` and `moot`: show the reply
   and its Copy button only when it is present. `ask.locks` is an optional
   list of `{pr, head_sha}` pairs: list every lock (none when absent or
   empty). Mark "check before sending" when the session has no `verified`
   evidence, when `verified.at` or any locked PR's `checked_at` is more
   than 24 hours older than `generated_at`, or when any lock's `head_sha`
   names a different commit from `prs[lock.pr].head_sha` (a short SHA that
   prefixes the other is the same commit).
4. **Safety.** HTML-escape every text value with plain `html.escape`, and
   show titles, questions and replies exactly as written (no markup). Embed the snapshot in
   `<script type="application/json">`, escaping `<`, `>`, `&` and U+2028/9 so
   no value can close the element. Show status as a text label plus a shape,
   never colour alone; support light and dark. Load nothing external. Link a
   PR key to `https://github.com/<owner>/<repo>/pull/<n>`, and link only
   `https://` URLs found in text and same-page `#fragment` anchors (for the
   section bar); render anything else as text. Use system fonts only.
5. **CLI.** `lrh steward snapshot render PATH [--out PATH]
   [--format artifact|standalone] [--check]`. Default output:
   `dashboard.html` next to the snapshot. `artifact` (default) writes the
   page body for a claude.ai artifact publish; `standalone` wraps a full
   document. `--check` validates only. Exit 0 rendered (or valid with
   `--check`), 1 invalid, 2 usage, unreadable or unparsable.
6. **Packaging.** Add `"lrh.steward_dashboard" = ["templates/*.html"]` to
   `pyproject.toml`'s `package-data`, and load the template with
   `importlib.resources`.
7. **Tests and fixtures.** Render D1's `tests/fixtures/steward/snapshot_valid.json`
   and add synthetic fixtures as needed: section order, counts at every
   thread node, each Needs-you group (including an `outside_step` ask with
   no `user_actions` entry), the Copy text equals `ready_reply`, no Copy
   button without a reply, cards with no locks and with several locks, both
   staleness triggers on any one of several locks, escaping (a `</script>`
   and `<img onerror>` in a title and question), no external resource loads
   (no `src` attribute and no stylesheet `<link>` pointing anywhere), every
   navigation `href` is `https://` or a same-page `#` anchor, no
   `claude://`, a `moot` ask without `task_done` and every ask kind and gate
   land in exactly one group, a session without `verified` is marked,
   titles with backticks or `**` are shown exactly, `--check` writes
   nothing, invalid input exits 1.
8. **Docs.** `docs/reference/cli/steward.md`: a ``## `snapshot render` ``
   section.
   `docs/reference/schemas/steward-snapshot.md` Files: note the rendered page.

## Non-Goals

- Publishing the page, or any artifact (workstream step 7,
  `/lrh-steward-digest`).
- Live GitHub checks from the page, or Phase 3 refresh (Decision 8 spike).
- The optional "I sent it" tick: it needs a data path back to the steward.
- Building snapshots (D4) or resolving threads (D3).

## Acceptance Criteria

- The CLI validates first, refuses invalid snapshots and uses the D1 exit
  codes.
- The page has Decision 5's sections in order, with derived counts.
- Cards follow Decision 6, including both "check before sending" triggers.
- Escaping, the embedded JSON, shapes-not-colour, no external requests and
  https-only links hold, and are tested.
- The template ships in the wheel; tests, `lrh validate` and the CLI docs
  are complete.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward snapshot render tests/fixtures/steward/snapshot_valid.json --out /tmp/lrh-dashboard-check.html --format standalone

## Risk Notes

- The page is the first thing the maintainer reads each morning; a wrong
  "check before sending" omission could prompt a stale reply. Both staleness
  triggers are tested.
- Quoted questions sit in a private artifact (proposal open question 1,
  default yes); render adds no transcript text beyond the snapshot.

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
  - "read missing or incomplete scan data as no hard stops (a done session with scan_status transcript_missing may still be listed as a candidate that can't be woken, and says no transcript was found)"
  - "implement snapshot build --carry-from (D8) or any /lrh-steward-* skill"
  - "raise schema_version"
  - "add a runtime dependency"
acceptance:
  - "One module computes the groups, counts, staleness, archive state and order for both renderers; a test renders the same snapshot as the page and as Markdown and finds the same sessions, in the same order, in each Needs you group, and the same ready to archive sessions with the same warnings"
  - "lrh steward snapshot render --format markdown writes to stdout, or to --out when given; --sections takes any of table, stand and archive (default all three); --scope takes machine (default), session:<id>, repository:<owner/repo> or thread:<id> with its descendants; a malformed value, a session or thread id that is not in the snapshot, or either option with an HTML format exits 2 (with --check, whether a session or thread id is in the snapshot is not checked), while a repository that matches no session gives an empty report and exits 0"
  - "Needs you on the page and in the report follows the Decision 5 order (read first, one click, more involved, then untriaged signals); a real decision is never listed as one click, an ask with no surface counts as typed, and a waiting session named by a steward-raised issue has its question listed once, under the first issue that names it, with no invitation to click, and still counts once as waiting on the maintainer (later issues show only its title and ID)"
  - "The snapshot accepts an optional top-level steward_issues list and an optional ask.surface (card or text); the validator checks both, the build reads steward_issues from the judgments file, and the build sets ask.surface from certain scan findings only, ignoring any value in the judgment and leaving it out when the scan also reports user_interrupted"
  - "A session's hard_stops hold the scan's stops and the judgment's own, without exact duplicates, including when the scan has no usable result"
  - "The build stores optional folder_status and scan_status on each session, the validator checks them, and the archive section follows the table in Required Changes 5 and the rules under it; tests cover every row, and a session with both its folder and its transcript missing, which shows both reasons; the page's Ready to close shows the same warnings for ready_to_archive sessions, including hard stops unknown"
  - "lrh steward scan reports transcript_ambiguous, not transcript_missing, when a transcript id matches several files, and error when the app data folder can't be resolved or has no projects folder; its text output says hard stops are unknown whenever the status is not ok; a done session with either status is listed as blocked; tests cover the scan and the report"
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
  "no hard stops"; the page does read it that way today, and shows such a session
  as ready to close with no warning. This gap was found while filing this work
  item; Decisions 4 and 5 are amended in the same PR to close it.
- **"Transcript missing" can mean "several transcripts".** `lrh steward scan`
  gives `transcript_missing` for every failure to resolve a transcript id,
  including an id that matches several files. That can happen when a
  session's folder was reached by two paths. The report would then call a session's
  transcript gone when it has several, which `PROP-LRH-SESSION-STEWARD`
  Decision 11 rules out. A review of the planning PR (#999) found this.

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
- One archive state on both, including "hard stops unknown"
- The snapshot fields these need, in the build, validator and docs
- A separate scan status for a transcript id that matches several files

## Required Changes

1. **Shared view code.** Move the derived facts out of
   `src/lrh/steward_dashboard/render.py` into a new module beside it: groups,
   counts, thread tree, staleness, untriaged signals, archive state and order. It
   returns data, with no HTML or Markdown. The page then renders from it.
   `render.py` keeps exporting the names its tests use (`needs_group`,
   `staleness`, `head_moved`, `session_signals`).
2. **Order** (Decision 5), replacing `NEEDS_GROUPS`:
   1. *Read first:* steward-raised issues, then outside steps (`user_actions`
      and `outside_step` asks, even when shown as a box).
   2. *One click:* asks with `surface: card`, as merges, close-outs (moot
      questions included), then other replies.
   3. *More involved:* typed asks in the same three categories, then real
      decisions.
   4. Untriaged signals, still unverified and not counted.

   A session waiting on the maintainer and named by an issue is listed under the
   first issue that names it, with its question but no ready reply or Copy
   button. Later issues naming it, and any issue naming a session that isn't
   waiting, show only its title and ID, or only the ID when the session is not in
   the snapshot. Issues are not themselves added to the Needs you count; the
   waiting sessions under them are.
3. **Snapshot fields**, all optional, with no `schema_version` change:
   - `steward_issues[]`: `{id, sessions, step, facts, evidence, raised_at,
     message_sent_at}`. Required: `id` (string, unique), `sessions` (non-empty
     list of session ids, which may name a session not in the snapshot, as
     `user_actions[].unblocks` may), `facts` (string, at most 300 characters) and
     `raised_at` (timestamp). Optional: `step` (string: the step the session is
     about to take), `evidence` (list of strings naming PRs, sessions or commits)
     and `message_sent_at` (timestamp).
   - `ask.surface`: `card` or `text`.
   - `sessions[].folder_status` and `sessions[].scan_status`: the `folder_status`
     from evidence and the `status` from the scan, copied as reported and absent
     when there is no entry. The validator checks that they are strings, not their
     values, so a new status needs no schema change. They are `ok`,
     `folder_missing`, `not_a_git_repo` or `error`, and `ok`,
     `transcript_missing`, `transcript_ambiguous` (new, below), `unreadable` or
     `error`.
4. **Scan and build:**
   - In `src/lrh/steward_scan.py`, report an id that matches several files as
     `transcript_ambiguous`, and an app data folder that can't be resolved, or
     that has no `projects/` folder, as `error`. `transcript_missing` then means
     that no file was found. The resolver in
     `src/lrh/conversations/claude_session.py` raises one error for all of these,
     and doesn't check for `projects/`; add that check, and give the cases their
     own subclasses of `ClaudeSessionIdentityError`, so the scan doesn't parse
     messages and `claude_export.py` still catches them. An explicit
     `--transcript` path with no file stays `transcript_missing`: the scan can't
     tell a deleted file from a wrong path.
   - The scan's text output prints `hard stops: none` even when nothing was
     scanned. Print `hard stops: unknown` when the status isn't `ok`.

   The rest is in `src/lrh/steward_build.py`:
   - Copy `steward_issues` from the judgments file, as for `user_actions`.
   - Set `ask.surface`: a certain `open_question` gives `card`; otherwise a certain
     `open_offer` with no `open_question` gives `text`; otherwise leave it out. A
     finding is uncertain when its detail starts with `uncertain:`. Leave it out
     too when the scan reports `user_interrupted`: the scan keeps a question card
     the user dismissed as a certain `open_question`.
   - Add the judgment's `hard_stops` (a list of strings, checked) to the scan's,
     dropping exact duplicates.
   - Store the two status fields.
5. **Report** (a new Markdown renderer and `src/lrh/cli/main.py`):
   - `table`: threads × lifecycle counts, nested as in the thread tree, plus
     Unsorted.
   - `stand`: Needs you in the order above, then Parked and Ready to start.
     Ready replies are in code blocks, with the page's staleness reasons and
     pinned heads.
   - `archive`: ready to archive; candidates not yet woken; `done` but blocked;
     clean up first (`cleanup`), with the next step. Hard stops are **known** only
     when `scan_status` is `ok`, so a snapshot without the field reads as unknown
     until it is rebuilt. The first matching row decides:

     | Session | Listed as |
     |---|---|
     | `ready_to_archive` | Ready to archive. With any hard stop, or hard stops unknown, it says "Do not archive yet" and why. |
     | `done`, any hard stop | Blocked, with each stop, and "hard stops unknown" too when they are. |
     | `done`, `scan_status: transcript_missing` | Candidate that can't be woken: no transcript found. |
     | `done`, hard stops unknown | Blocked: hard stops unknown. |
     | `done`, `folder_status: folder_missing` | Candidate that can't be woken: folder gone. |
     | `done`, anything else | Candidate not yet woken. |

     Any `done` row whose `folder_status` is `folder_missing` also says "folder
     gone", so a session that lost both its folder and its transcript shows both
     reasons, and so does a blocked one. `transcript_ambiguous` needs no row of
     its own: hard stops are unknown, and the reason given, wherever that is
     shown, is "several transcripts match".
     Only `folder_missing` means the folder is gone: `not_a_git_repo` is also an
     existing folder without Git, and `error` is a failed check. A session woken
     in the last two days normally still has a `recent_activity` stop, so the
     warning on a freshly verified session is expected; the archive plan
     (`PROP-LRH-SESSION-STEWARD` Decision 11) sorts out stops the wake caused.
   - The page's Ready to close shows the same warnings, from the same code.
   - Every session is shown as its plain title and session ID.
   - A narrower `--scope` keeps issues and outside steps that name an in-scope
     session; the out-of-scope sessions they name show only a title and ID. Ready
     to start entries and unplaced inbox rows name no session, so they appear only
     for `machine`. `repository` ignores case, as thread matching does, and the
     report says how many sessions have no recorded repository. The report always
     names its scope and the snapshot time.
   - `--check` still validates only and prints the verdict, whatever the format.
     A malformed `--scope` or `--sections`, or either with an HTML format, is
     still a usage error (exit 2), but whether a scope's session or thread is in
     the snapshot is not checked: `--check` judges the snapshot, not the report.
   - Warnings go to stderr, so stdout holds only the report.
6. **Tests** for each change, with synthetic fixtures, including the old
   snapshot fixtures, which must still validate and render.
7. **Docs:** `docs/reference/cli/steward.md` (with the new scan status, in its
   status list and under `--transcript-id`) and
   `docs/reference/schemas/steward-snapshot.md`. In
   `src/lrh/skills/lrh-session-triage/`, replace the two notes that the judgments
   format is not defined yet (`SKILL.md` and `references/report-format.md`), and
   update the installed copies the usual way.

## Non-Goals

- `snapshot build --carry-from` and a merge key for `ready_to_start` (D8).
- The `/lrh-steward-*` skills, archive plans, and any change to triage's
  verdicts. Until the archive step changes triage, a session with a missing
  folder is usually judged `cleanup` and is listed there, and one with a missing
  transcript usually carries triage's `transcript_unidentified` stop and is listed
  as blocked. So the "can't be woken" rows will be rare at first; that is not a
  bug.
- A `folder` scope, links to sessions in the report, or publishing the page.
- Any change to the page's layout beyond the Needs you order and the Ready to
  close warnings.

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
  tests unchanged, and change the order in a separate commit. The tests that
  read `render.NEEDS_GROUPS` change with the order, in that second commit.
- **Titles and questions are untrusted text.** The report is read in chat, where
  Markdown is live, so escaping needs its own tests: pipes, newlines, backticks,
  brackets, HTML and bare URLs.
- **An older `lrh` drops the new fields silently.** The design accepts this for a
  private file that is rebuilt often.

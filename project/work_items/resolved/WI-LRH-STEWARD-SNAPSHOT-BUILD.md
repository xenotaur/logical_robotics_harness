---
id: WI-LRH-STEWARD-SNAPSHOT-BUILD
title: "lrh steward snapshot build: assemble a steward snapshot from session list, evidence, scan, inbox, judgments and threads"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #942: lrh steward snapshot build'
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
  - WI-LRH-STEWARD-DASHBOARD-RENDER
  - WI-LRH-STEWARD-THREADS-RESOLVE
  - WI-LRH-STEWARD-EVIDENCE
  - WI-LRH-STEWARD-SCAN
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
  - "make the build command call the network, git, gh or Claude desktop app session tools (build reads only the files it is given)"
  - "infer a lifecycle, ask, parked or done judgment from evidence or scan (judgments come only from the judgments file)"
  - "modify any input file or threads.yaml, or, in a store, replace any snapshot other than snapshots/latest.json (a timestamped snapshot is published without replacing and is never overwritten)"
  - "implement /lrh-steward-digest, or render or publish the dashboard"
  - "add a runtime dependency"
acceptance:
  - "lrh steward snapshot build --sessions FILE --threads FILE [--evidence FILE] [--scan FILE] [--inbox FILE] [--judgments FILE] [--now TIME] [--run ID] [--steward-session ID] [--out FILE | --archive-root PATH] assembles a schema v1 snapshot, validates it with the D1 validator before writing anything, and exits 0 when it wrote a valid snapshot, 1 when an input or the assembled snapshot is invalid (nothing written), and 2 for a usage error, an unreadable or unparsable file, --out naming an input, a store that is missing or has no snapshots/ directory, an existing timestamped snapshot, or a write failure (on a handled failure no new snapshot file is left behind and latest.json is unchanged)"
  - "Thread assignment calls the D3 resolver on session facts derived from the session list and evidence; facts come only from the inputs, and lifecycle, triage, ask, parked, done, close_log_row, next_step, task_done, work_remains, verified, user_actions and ready_to_start come only from the judgments file; a judgment for a session not in the session list is an input error (exit 1); a session with no judgment is written as lifecycle working with triage untriaged, and a judgment that omits triage gets triage untriaged"
  - "--archive-root PATH writes <archive-root>/claude/triage/snapshots/<YYYYMMDDTHHMMSSZ>.json, named from generated_at and published without replacing an existing file, holding the store lock through both steps, then replaces snapshots/latest.json atomically from its own temporary file unless the existing latest.json has a later generated_at, compared as parsed datetimes (newer wins: the timestamped file is kept and a latest_newer warning is printed; an unreadable latest.json is replaced with a latest_unreadable warning), and refuses a store without a snapshots/ directory; --out writes one file atomically and replaces its target if it exists; with neither, the snapshot goes to stdout; output never contains NaN or Infinity"
  - "The session-list and judgments input formats, the field-by-field mapping from each input into the snapshot, and the subcommand are documented in docs/reference/schemas/steward-snapshot.md and docs/reference/cli/steward.md"
  - "Unit and CLI tests on synthetic fixtures cover every input's mapping, an unjudged session, a judgment for an unknown session (its own fixture file), a judgment without triage, merged work_items with AD_HOC records ignored, inbox IDs, every exit code, the --archive-root and --out writes, newer-wins on latest.json (including mixed offsets and fractional seconds) with separate files, and a build whose output lrh steward snapshot render writes to a temporary page (not --check, which stops after validation); scripts/test passes; lrh validate reports 0 errors"
---

## Summary

Add `lrh steward snapshot build`, D4 of the `WS-LRH-SESSION-STEWARD` dashboard
track (`PROP-LRH-WORK-DASHBOARD` Decision 7, phase 2). It assembles one steward
snapshot (schema v1) from files the steward skill already has. These are:

- the session list the skill dumps from the desktop app;
- `lrh steward evidence` and `lrh steward scan` batch output;
- the steward inbox;
- a judgments file the steward writes;
- `threads.yaml`.

It assigns threads with the D3 resolver and validates the result with the D1
validator before writing it. Its output is what `lrh steward snapshot render`
(D2) turns into the dashboard. With D4 in place, `/lrh-steward-digest`
(workstream step 7) can run build, validate, render and publish in one skill
run.

## Problem / Context

D1 defined the snapshot, D2 renders it, and D3 assigns threads. Evidence (step
2) and scan (step 3) gather per-session facts. Today a snapshot can still only
be written by hand. Phase 2 of Decision 7 needs a command that joins these
pieces, so the steward judges sessions instead of retyping facts.

The split between facts and judgments is the main design point. The schema
requires a `lifecycle` for every session and an `ask` for each waiting
session. Those are the steward's judgments (Decision 3, and "the skills
decide" in the scan reference). Evidence and scan only report facts. So build
copies facts mechanically and takes every judgment from an explicit judgments
file. It never turns a hard stop or a merged PR into a lifecycle. A session
the steward hasn't judged yet is written as `working` with
`triage: untriaged`, which the dashboard already shows as untriaged.

Build reads files and makes no network, git or gh calls. Evidence and scan
already do the network work in their batch modes, and the skill runs them
first. Keeping build a pure function of its inputs makes it deterministic
(with `--now`), testable on fixtures, and safe to rerun. This matches D3.

Prior art check:

- **Duplication search (verdict: no duplicate).** No command writes a
  steward snapshot. The hand-run steward writes snapshots by hand.
  `steward_snapshot` (D1) only validates, `steward_dashboard` (D2) only
  renders, and `steward_threads` (D3) only resolves. `steward_evidence` and
  `steward_scan` produce per-session facts but no snapshot. Build reuses all
  five as libraries and reimplements none of them. The store helpers in
  `steward_workflow` already define `snapshots/` and atomic writes.
- **Demand search (verdict: requested, no conflict).** The request comes
  from:
  - `PROP-LRH-WORK-DASHBOARD` Implementation Plan item 4 and Decision 7
    phase 2;
  - `WS-LRH-SESSION-STEWARD`'s D4 bullet ("from a session-list dump plus
    evidence, scan, inbox, the Parked list and threads");
  - D3's context, which names D4 as its caller;
  - D2's deferred nit: non-finite numbers would embed as `Infinity`, so
    build must never emit them.

  No other work item, proposal or backlog entry covers it. "The Parked list"
  has no file format in the store, so parked sessions come in through the
  judgments file (`lifecycle: parked` with its `parked` object), not a
  separate parser.

## Scope

In scope:

- The `lrh steward snapshot build` subcommand.
- The session-list and judgments input formats.
- The mapping from each input into the snapshot.
- Writing to stdout, to `--out`, or into a store's `snapshots/`.
- Tests and reference documentation.

Out of scope: running evidence or scan, reading the desktop app, judging
sessions, rendering, publishing, and the digest skill.

## Required Changes

1. **Inputs.** Every input is a file path. Build loads JSON with the D1
   loader (which rejects NaN and Infinity) and YAML with `yaml.safe_load`.
   - `--sessions FILE` (required) is the session-list dump:
     `{fetched_at, sessions: [{session_id, title, folder?, branch?, repo?,
     app_state?, sidebar_group?, last_activity_at?, work_items?, workstreams?,
     pr_authors?}]}`. It is a superset of D3's session facts, and unknown
     fields are ignored.
   - `--threads FILE` (required) is `threads.yaml`.
   - `--evidence FILE` and `--scan FILE` are the JSON lists that `evidence
     --input FILE --format json` and `scan --input FILE --format json`
     print. Both commands print text by default, so the digest skill must
     pass `--format json`; a text file fails to parse and exits 2. A file
     that parses but is not a list (for example the single object these
     commands print without `--input`) is an input error and exits 1.
     Entries are matched to sessions by `session_id`.
   - `--inbox FILE` is the steward `inbox.md`. Build reads the first table
     whose first column is `ID`, matching columns by case-insensitive
     header prefix as `inbox add` does (`steward_workflow._column`, so
     "Item and evidence" matches `item`). An open row is one whose
     `Status` is `open`, ignoring case and surrounding spaces; rows with
     any other status are skipped.
   - `--judgments FILE` is the steward-written judgments:
     - `{sessions: {<session_id>: {lifecycle, triage?, ask?, parked?, done?,
       close_log_row?, next_step?, task_done?, work_remains?, verified?}},
       user_actions?, ready_to_start?}`;
     - every judged session must appear in the session list. A judgment for
       any other session id is an input error (exit 1, nothing written).
2. **Validation.** Build validates `threads.yaml` with the D1 validator, the
   session list with D3's facts validator, and the judgments for type and
   vocabulary. Any input error exits 1, with D1's `format_text` report
   printed once per file (a `path: invalid (...)` verdict line, then one
   `severity [code] location: message` line per finding), and nothing is
   written.
   Then it validates the assembled snapshot with `validate_snapshot`. An
   error there also exits 1 and writes nothing.
3. **Mapping.** Each source fills its own fields:
   - **Session list:** `session_id`, `title`, `app_state`, `sidebar_group`,
     `last_activity_at`, `branch`, `repo`, `work_items`.
   - **Evidence:**
     - `repo`, when the list has none (`repository.name`);
     - `prs` entries, only for an evidence entry whose `pr.status` is
       `matched` (`no_pr`, `ambiguous_pr`, `refused`, `not_checked` and
       `error` add none). The key is `owner/repo#n`, built from the PR's
       `url`. The entry holds `state`, `head_sha` from `head_oid`, and
       `checked_at` = the build time, since evidence output carries no
       timestamp of its own (see Risk Notes). The key is also added to that
       session's `prs` list;
     - more `work_items`, derived from matched execution-record paths
       (`project/executions/<segment>/...`). Only a segment that is a work
       item id (`WI-` followed by upper-case letters, digits and hyphens) is
       used, so `AD_HOC` and any other bucket are ignored. They are
       appended to the session list's own `work_items`, keeping that
       list's order first and dropping duplicates, so a session the D3
       `work_item` rule assigned always keeps the IDs that assigned it.
   - **Scan:** `hard_stops` and `review_flags` as `"<code>: <detail>"`
     strings, and `last_activity_at` when the list has none.
   - **Inbox:** for each open row whose `Source` or `Where` names a session
     id, the row's `ID` (such as `INBOX-036`) is appended to that session's
     `inbox`. Only the ID is stored, never the row text, as the schema's
     `sessions[].inbox` defines.
   - **Judgments:**
     - everything in the judgments list of item 1;
     - `user_actions` and `ready_to_start`, copied through; when
       `--judgments` is absent or omits either, it is written as `[]`;
     - an unjudged session gets `lifecycle: working` and
       `triage: untriaged`;
     - a judged session whose judgment omits `triage` gets
       `triage: untriaged`, since schema v1 requires `triage` on every
       session and an omitted value claims nothing.
   - **Threads:** `threads[]` is copied from `threads.yaml` (`id`, `title`,
     `parent`). Each session's `thread` comes from
     `steward_threads.resolve` on facts built from the list and evidence.
   - **Envelope:**
     - `schema`, `schema_version: 1`;
     - `generated_at` = `--now` or the current UTC time;
     - `generator: {kind: lrh-steward, tool_version, run_id: --run or null,
       steward_session: --steward-session or null}`;
     - `sources[]`, one per input read, named `app.list_sessions`,
       `lrh.steward.evidence`, `lrh.steward.scan`, `triage/inbox.md`,
       `judgments` and `threads.yaml`. `app.list_sessions` uses the
       session list's own `fetched_at`; the others use the build time,
       because their files carry no timestamp. The doc says which is
       which.
4. **Output.**
   - With neither `--out` nor `--archive-root`, the JSON goes to stdout.
   - When `--evidence` is absent, or no session has a matched PR, `prs` is
     written as `{}`; the schema requires it to be present.
   - `--out FILE` writes atomically: a unique temporary file in the target
     folder, mode from the umask, then replace. It replaces the target if
     it already exists: `--out` is the caller's chosen path, not a store
     write, so writing into a store's `snapshots/` should use
     `--archive-root`. It refuses a path that is
     an input file, including on a case-insensitive filesystem (the D2
     `samefile` rule) with exit 2.
   - `--archive-root PATH` resolves the store as the other steward commands
     do (`<archive-root>/claude/triage/`, via `steward_workflow`), but has
     no default: build writes to a store only when one is named. It
     requires the store and its `snapshots/` to exist (it does not run
     `init`); a missing store or `snapshots/` exits 2. It holds the store
     lock (`steward_workflow._store_lock`) through both steps below, so one
     build's steps don't interleave with another store writer. Where the
     platform has no advisory lock, build runs unlocked, like the other
     store commands. The lock alone does not order builds: each fixes
     `generated_at` before it locks, so the newer-wins check in step 2 is
     what keeps `latest.json` on the newest snapshot.
     1. It writes the snapshot to a unique temporary file in `snapshots/`
        and publishes it as `snapshots/<YYYYMMDDTHHMMSSZ>.json` (named from
        `generated_at`, in the same format as run ids) with a no-replace
        step such as `os.link`. If that name already exists (a rerun with
        the same `--now`, or two builds in one second), build exits 2.
     2. **Newer wins.** It reads the existing `snapshots/latest.json`'s
        `generated_at`. Both that value and this build's `generated_at` are
        parsed with `steward_snapshot.parse_timestamp` and compared as
        timezone-aware datetimes, never as strings, because the schema
        allows fractional seconds and `+HH:MM` offsets. Equal instants
        count as not later:
        - If that is later than this build's `generated_at`, it leaves
          `latest.json` alone, keeps the timestamped file from step 1, and
          prints a `latest_newer` warning. It still exits 0.
        - Otherwise, including when `latest.json` is missing, it writes the
          same content to a separate unique temporary file and atomically
          replaces `latest.json` with it. It never reuses the file linked in
          step 1, so the two names never share one file, and a later edit
          to `latest.json` can't change a timestamped snapshot.
        - If `latest.json` is unreadable, is not valid JSON, or its
          `generated_at` is missing or `parse_timestamp` returns `None` for
          it, it is treated as older and replaced, with a
          `latest_unreadable` warning.
   - A write failure at any step (an unwritable folder, a full disk) exits
     2. On such a handled failure, the temporary files are removed, a
     timestamped file published in step 1 is removed if step 2 fails, and
     `latest.json` is left as it was, so no new snapshot file is left
     behind. This is best effort: a crash between the steps can leave the
     timestamped file, and the lock itself may create `.steward.lock` in a
     store that lacks one.
   - JSON is written with `allow_nan=False`, sorted keys off, and a
     trailing newline.
   - The text report on stderr names what was written, the session count,
     the unjudged count and the input warnings.
   - `--out` and `--archive-root` are mutually exclusive.
5. **Warnings (exit 0).** These are reported but don't stop the build:
   - an evidence or scan entry for a session not in the list;
   - a session whose evidence or scan entry is missing or has
     `status`/`folder_status` other than `ok`;
   - an inbox row naming no listed session;
   - the D3 resolver's warnings (`stale_pin`, input warnings);
   - `latest_newer` and `latest_unreadable` from an `--archive-root` write
     (item 4).
6. **Fixtures.** Add a synthetic set under
   `tests/fixtures/steward/build/`: a session list, evidence, scan, an
   inbox, judgments and `threads.yaml`. Together they cover each lifecycle
   value, an unjudged session, a judgment that omits `triage`, a session
   whose list `work_items` overlap its execution records, an Unsorted tie, a
   merged and an open PR, an AD_HOC execution record, and open and
   non-open inbox rows. Keep the invalid inputs in their own files, outside
   the main set: an invalid judgments file, and a judgments file with a
   judgment for a session not in the list. The main set must build with
   exit 0, as the Validation command expects.
7. **Tests.**
   - Unit tests for each mapping rule and each warning.
   - CLI tests for exit codes 0, 1 and 2, including invalid inputs and an
     invalid assembled snapshot.
   - The stdout, `--out` and `--archive-root` writes, with `latest.json`
     replaced and the timestamped file kept, and a second build with the
     same `--now` refused with exit 2 and nothing changed.
   - Newer wins: a build whose `--now` is earlier than the existing
     `latest.json`'s `generated_at` keeps its timestamped file, leaves
     `latest.json` unchanged and warns `latest_newer`. One case compares
     values that sort the other way as strings: different offsets
     (`+05:00` against `Z`) and fractional seconds. An unreadable
     `latest.json` is replaced with a `latest_unreadable` warning. After a
     replace, `latest.json` and the timestamped file are separate files
     (different inodes).
   - Refusing an input path as `--out`.
   - Byte-for-byte identical output across two runs with the same `--now`.
   - A render test: build the fixture snapshot, then run
     `lrh steward snapshot render` with `--out` to a temporary file (not
     `--check`, which stops after validation). It must exit 0, and the page
     must exist and embed the built snapshot.
8. **Docs.**
   - In `docs/reference/schemas/steward-snapshot.md`, a "Snapshot build"
     section: the two new input formats and the mapping table.
   - In `docs/reference/cli/steward.md`, a `snapshot build` section
     covering options, exit codes, writes and warnings.
   - The `docs/reference/schemas/README.md` index entry.

## Non-Goals

- Running `lrh steward evidence` or `scan`, or any network, git or gh call.
- Reading the desktop app's session list or private session files.
- Judging lifecycle, asks, parked triggers or done reasons; carrying
  judgments forward from an earlier snapshot.
- `/lrh-steward-digest`, rendering, publishing the artifact, or a scheduled
  refresh.
- A Parked-list file format or parser (parked sessions come via judgments).
- PR CI, review-thread or mergeability facts that evidence does not report
  (they stay absent; the schema marks them optional).

## Acceptance Criteria

- `lrh steward snapshot build` takes `--sessions FILE --threads FILE` plus
  the optional inputs and output options. It assembles a schema v1
  snapshot and validates it with the D1 validator before writing anything.
  Exit codes:
  - 0: a valid snapshot was written;
  - 1: an input or the assembled snapshot is invalid, and nothing is
    written;
  - 2: a usage error, an unreadable or unparsable file, `--out` naming an
    input, a missing store or `snapshots/`, an existing timestamped
    snapshot, or a write failure. On a handled failure no new snapshot
    file is left behind, and `latest.json` is unchanged.
- Thread assignment calls the D3 resolver on facts derived from the session
  list and evidence. Facts come only from the inputs. Judgments come only
  from the judgments file, and a judgment for a session not in the list is
  an input error. An unjudged session is written as `working`, `untriaged`,
  and a judgment without `triage` gets `untriaged`.
- `--archive-root` publishes the timestamped file (named from
  `generated_at`) without replacing an existing one, holding the store
  lock through both steps. Then it replaces `latest.json` from its own
  temporary file unless the existing `latest.json` is newer, comparing
  parsed datetimes (newer wins, with a `latest_newer` warning). An
  unreadable `latest.json` is replaced with a `latest_unreadable` warning.
  It refuses a store without `snapshots/`. A handled write failure leaves
  no new snapshot file behind. `--out` writes one file atomically and
  replaces its target, and stdout is the default. The output never
  contains NaN or Infinity.
- The input formats, the mapping and the subcommand are documented in the
  schema and CLI references.
- Tests on synthetic fixtures cover every mapping, an unjudged session, a
  judgment for an unknown session, a judgment without `triage`, merged
  `work_items` with AD_HOC records ignored, inbox IDs, every exit code,
  both write modes, newer-wins on `latest.json` (including mixed offsets
  and fractional seconds), and a real render to a temporary file.
  `scripts/test` passes, and `lrh validate` reports 0 errors.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward snapshot build --sessions tests/fixtures/steward/build/sessions.json --threads tests/fixtures/steward/build/threads.yaml --evidence tests/fixtures/steward/build/evidence.json --scan tests/fixtures/steward/build/scan.json --inbox tests/fixtures/steward/build/inbox.md --judgments tests/fixtures/steward/build/judgments.json --now 2026-12-13T00:00:00Z

## Risk Notes

- **A wrong default reads as a judgment.** `working` for an unjudged session
  could be read as "active". The `triage: untriaged` marker is what the
  dashboard keys on. The docs and the stderr report state the unjudged
  count.
- **Facts go stale between gathering and building.** Evidence and scan
  outputs carry no timestamps of their own. `sources[].fetched_at` falls
  back to the build time, which overstates freshness. The doc says so, and
  the digest skill should run evidence, scan and build together.
- **Inbox parsing depends on the pilot's table layout.** Reuse the
  `inbox add` column-matching rules so both commands agree, and warn on
  rows they can't place, never guess.

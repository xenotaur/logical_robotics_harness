---
id: WI-LRH-STEWARD-STORE-AND-RUNS
title: "lrh steward store and run commands (init, start, status, handover, inbox add, log append)"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #892 (merge 1a005280): lrh steward init/start/status/renew/handover/inbox add/log append with leases, specificity ownership, and run-tagged inbox/close-log appends; docs in docs/reference/cli/steward.md.'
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
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
depends_on: []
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
  - "overwrite or rewrite existing files in the live claude/triage store (tests use temporary stores only)"
  - "implement lrh steward evidence or scan (WS-LRH-SESSION-STEWARD steps 2-3)"
  - "implement any /lrh-steward-* or /lrh-session-triage skill (steps 4-7)"
  - "call Claude desktop app session tools from the CLI"
acceptance:
  - "lrh steward init creates the store layout under <archive-root>/claude/triage/ when absent and, run against an existing store, adds only missing pieces and never overwrites or reformats an existing file (tested against a fixture copy of the pilot layout: inbox.md with next_id, session-close-log.md, rescued/, controller.md)"
  - "lrh steward start writes runs/<run-id>.md with CLI-owned frontmatter (run_id, steward_session, scope, status, started_at, heartbeat_at, handover links) and refuses an equal-specificity overlap with an active run unless explicitly overridden"
  - "lrh steward status reports active, stale (heartbeat older than about 24 hours) and closed runs and, given a session's folder/repository, which run owns it under the specificity rule session > folder > repository > machine, flagging equal-specificity conflicts; all subcommands support --format json"
  - "lrh steward handover closes a run with a handoff section and links the successor; inbox add allocates the next INBOX-NNN from next_id and appends a run-tagged row; log append appends a run-tagged row to the append-only close log; both writes are atomic"
  - "Unit tests cover the above, scripts/test passes, lrh validate reports 0 errors, and docs/reference/cli/steward.md documents every subcommand"
required_evidence:
  - test_output
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/steward_workflow.py (store, runs, leases, scope resolution, inbox and log helpers)"
  - "src/lrh/cli/main.py (lrh steward subparser wiring)"
  - "tests/steward_workflow_test.py and tests/cli_tests/steward_test.py"
  - "docs/reference/cli/steward.md"
---

# WI-LRH-STEWARD-STORE-AND-RUNS

## Summary

Build the deterministic base of the session steward: an `lrh steward` command
group that owns the steward store and its run records. `init` creates or adopts
the store; `start`, `status` and `handover` manage runs with renewable leases
and resolve which run owns a session when runs overlap; `inbox add` and
`log append` write run-tagged rows to the shared inbox and the append-only
close log. Every later steward step (evidence, scan, skills) builds on this.

## Problem / Context

`PROP-LRH-SESSION-STEWARD` (Decision 1) splits the steward into skills for
judgment and session access, and a thin CLI for everything deterministic. The
hand-run pilot (2026-12-03/04) kept its state in hand-edited Markdown under
`<archive-root>/claude/triage/`: `controller.md`, `inbox.md` (with a `next_id`
counter, currently past INBOX-045) and `session-close-log.md`. Mechanical
steps done by hand were where the pilot erred.

- Decision 5: runs may overlap. Specificity order is single session >
  subproject/folder > repository > machine; the most specific active run owns
  a session; equal specificity is flagged and neither acts. Ownership is
  resolved in the CLI with a renewable lease (`heartbeat_at`, stale after
  about 24 hours).
- Decision 6: keep the store at `claude/triage/`, resolved through
  `resolve_archive_root` (`src/lrh/prompt_workflow_sessions.py:666`). Layout:
  `runs/<run-id>.md` (YAML frontmatter with CLI-owned fields, handoff in the
  body), shared `inbox.md` and append-only `session-close-log.md` with rows
  tagged by run id, `snapshots/`, `digests/`, `rescued/`. `init` is
  idempotent and adopts existing files without overwriting.
- Decision 8: handover closes the outgoing run with a handoff section (in
  flight, linked sessions, last questions asked) and links the successor.

### Prior art check

- **Duplication search:** no `lrh steward` command or run-record store exists.
  Related: `lrh sessions` (`src/lrh/sessions_workflow.py`) mirrors and
  reconciles the session archive but keeps no runs; `lrh chain-defaults
  status` is the model for a JSON-emitting CLI that a skill reads;
  `src/lrh/atomic_write.py` provides atomic writes. Verdict: proceed, reusing
  `resolve_archive_root` and `atomic_write`.
- **Demand search:** `WS-LRH-SESSION-STEWARD` work item 1 (this item);
  the private pilot inbox tracks the steward build. No backlog entry.
  Verdict: link to the workstream; close nothing.

## Scope

- A new module (e.g. `src/lrh/steward_workflow.py`) and an `lrh steward`
  subparser in `src/lrh/cli/main.py`.
- Subcommands: `init`, `start`, `status`, `handover`, `inbox add`,
  `log append`. A `--heartbeat`/renew path for the lease (as a `status`
  flag or a small `renew` subcommand, implementer's choice, documented).
- An `--archive-root` override on every subcommand, defaulting to
  `resolve_archive_root()`, so tests never touch the live store.
- `--format json` on every subcommand that reports.

## Required Changes

1. **Store and init.** Resolve `<archive-root>/claude/triage/`. Create missing
   directories (`runs/`, `snapshots/`, `digests/`, `rescued/`) and missing
   files (`inbox.md` with frontmatter including `next_id: INBOX-001`;
   `session-close-log.md`). If a file exists, leave it byte-for-byte unchanged
   and report it as adopted. Leave unknown files (`controller.md`, `tools/`,
   dated folders) untouched. Report what was created vs. adopted.
2. **Run records.** `start --scope <kind>:<value> ... --steward-session <id>`
   writes `runs/<run-id>.md`: frontmatter `run_id`, `steward_session`,
   `scope` (list of `{kind, value}` with kind in session|folder|repository|
   machine), `status` (active|closed), `started_at`, `heartbeat_at`,
   `closed_at`, `predecessor`, `successor`; body sections for notes and
   handoff. Run ids are sortable and unique (date plus short suffix).
3. **Leases and resolution.** A run whose `heartbeat_at` is older than the
   stale threshold (default 24 hours, configurable by flag) reports as stale
   and does not own sessions. Given a session id and/or folder/repository,
   resolve the owning run by specificity; report equal-specificity conflicts
   and broader runs that must delegate. `start` refuses to open a run that
   would tie an active run's specificity on the same target unless
   `--allow-overlap` is passed, and then prints a warning.
4. **Handover.** `handover <run-id> --handoff-file <path> [--successor <id>]`
   closes the run, writes the handoff into its body, and links
   predecessor/successor both ways.
5. **Inbox and close log.** `inbox add --run <id> --destination <d>
   --summary <text> --source <text>` allocates `next_id`, increments it, and
   appends a row in the existing table format with a run-id column or tag.
   `log append --run <id> ...` appends one row to `session-close-log.md` and
   never edits earlier rows. Both writes use `atomic_write`. If the existing
   table has no run-id column, tag the row in an existing column rather than
   rewriting the table header (adopt, don't migrate).
6. **Docs.** `docs/reference/cli/steward.md`, following
   `docs/reference/cli/chain-defaults.md`.

## Non-Goals

- `lrh steward evidence` and `lrh steward scan` (workstream steps 2-3).
- Any skill (`/lrh-steward-*`, `/lrh-session-triage`).
- Migrating the pilot's `controller.md` into a run record; the first real
  `/lrh-steward-start` handles that (workstream step 5).
- Moving the store to the LRH meta workspace.
- Calling Claude desktop app session tools; the CLI only reads and writes
  files.

## Acceptance Criteria

- `lrh steward init` creates the layout when absent and, against an existing
  store, adds only missing pieces and never overwrites or reformats an
  existing file (tested against a fixture copy of the pilot layout).
- `lrh steward start` writes `runs/<run-id>.md` with the CLI-owned
  frontmatter and refuses an equal-specificity overlap with an active run
  unless explicitly overridden (with a warning).
- `lrh steward status` reports active, stale and closed runs and resolves the
  owning run for a session/folder/repository by the specificity rule,
  flagging equal-specificity conflicts; `--format json` works everywhere.
- `lrh steward handover` closes a run with its handoff and links the
  successor; `inbox add` allocates the next `INBOX-NNN` and appends a
  run-tagged row; `log append` appends a run-tagged row; both are atomic.
- Unit tests cover the above; `scripts/test` passes; `lrh validate` reports 0
  errors; `docs/reference/cli/steward.md` documents every subcommand.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward init --archive-root "$(mktemp -d)" --format json

## Risk Notes

- **Live store safety:** the pilot steward is still writing the live store.
  Tests must use temporary roots; manual checks against the live store should
  be read-only (`status`) until the maintainer approves an `init` there.
- **Table formats:** the pilot's inbox and close-log tables were hand-written.
  Appending must preserve them; a parser that is too strict will reject the
  live files, one that is too loose may write misaligned rows. Fixture tests
  should copy the real header shapes.
- **Clock and staleness:** use UTC timestamps throughout; the 24-hour
  threshold is a default, not a hard rule.

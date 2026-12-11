---
id: WI-LRH-STEWARD-SNAPSHOT-SCHEMA
title: "Steward snapshot schema v1 and threads.yaml format, with lrh steward snapshot/threads validate"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #900 (merge c2db30c1): steward snapshot schema v1 and the threads.yaml format documented in docs/reference/schemas/steward-snapshot.md, lrh steward snapshot validate and lrh steward threads validate, synthetic fixtures and tests.'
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
  - WI-LRH-STEWARD-STORE-AND-RUNS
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
  - "implement lrh steward snapshot build, snapshot render or threads resolve (dashboard track D2-D4)"
  - "add a runtime dependency such as jsonschema; validate in plain Python as src/lrh/pr_brief/render.py does"
  - "call Claude desktop app session tools or the network from the validator"
  - "create or publish an artifact"
acceptance:
  - "docs/reference/schemas/steward-snapshot.md documents steward snapshot schema v1 (PROP-LRH-WORK-DASHBOARD Decisions 3-4): every top-level, thread, user_action, session, ask, parked, done, verified and PR field; all seven fixed vocabularies (lifecycle, triage, ask.kind, ask.gate, done.reason, generator.kind, assigned_by); the action-batch section mapping; content limits; and the evolution rules. It also documents the threads.yaml format (Decision 1): thread fields, match keys and pins. It is linked from docs/reference/schemas/README.md"
  - "lrh steward snapshot validate PATH and lrh steward threads validate PATH report errors and warnings in text or --format json, and exit 0 when valid, 1 when invalid, and 2 for a usage error or an unreadable or unparsable file"
  - "The snapshot and threads validators enforce every rule in Required Changes 2-3. Unknown fields are ignored; a schema_version other than 1 is an error"
  - "tests/fixtures/steward/ holds synthetic fixtures only (no real session ids, titles, PRs or transcript text): one valid snapshot that uses every lifecycle value and every ask kind, one valid threads.yaml with nesting three deep and pins, and one invalid fixture per rule"
  - "Unit and CLI tests cover every rule; scripts/test passes; lrh validate reports 0 errors; docs/reference/cli/steward.md documents both subcommands"
required_evidence:
  - test_output
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/steward_snapshot.py (snapshot and threads loaders and validators)"
  - "src/lrh/cli/main.py (lrh steward snapshot validate and lrh steward threads validate wiring)"
  - "tests/steward_snapshot_test.py and tests/cli_tests/steward_snapshot_test.py"
  - "tests/fixtures/steward/ (synthetic snapshot and threads fixtures)"
  - "docs/reference/schemas/steward-snapshot.md and docs/reference/schemas/README.md"
  - "docs/reference/cli/steward.md"
---

# WI-LRH-STEWARD-SNAPSHOT-SCHEMA

## Summary

Define the steward snapshot, the JSON file the work dashboard is rendered from,
and the `threads.yaml` thread map as stable, documented formats, and add
`lrh steward snapshot validate` and `lrh steward threads validate` so a
snapshot can be checked whether the hand-run steward wrote it or a later
`lrh steward snapshot build` did. This is D1, the first step of the dashboard
track in `WS-LRH-SESSION-STEWARD`.

## Problem / Context

`PROP-LRH-WORK-DASHBOARD` makes the snapshot schema, not the page, the stable
contract (Summary; Decision 4). It also says the hand-run steward writes
snapshots before any build command exists (Implementation Plan, Phase 1).
Until there is a written format and a validator:

- hand-written snapshots can drift from what D2 (render), D3 (thread
  resolution) and D4 (build) will expect;
- the pilot's known mechanical errors go uncaught: a PR read in the wrong
  repository, and session ids typed from memory.

The decisions this item encodes:
- **Decision 1:** `threads.yaml` is a private tree. A workflow is a root
  thread, nesting uses an explicit `parent`, and the file holds `match` rules
  and `pins`.
- **Decision 3:** `lifecycle` reuses the pilot's agreed values. `task_done`
  and `triage` are side fields, not states. `ask` carries `kind`, `gate`,
  `question`, `ready_reply`, `locks` and `after_reply`.
- **Decision 4:** the top-level fields, provenance (`verified`, `checked_at`,
  `run_id` null until runs exist), `owner/repo#n` PR keys, a 300-character
  `question`, no stored dashboard aggregates (per-PR `ci` results are
  stored as observed), and the evolution rules.

### Prior art check

- **Duplication search:** no steward snapshot format or validator exists.
  `src/lrh/pr_brief/render.py:185` is the model: a plain-Python
  `validate(data) -> (errors, warnings)` behind `lrh pr-brief render --check`,
  for a `schema_version: 1` data file documented in the skill's
  `references/data-schema.md`. The project's only runtime dependency is
  PyYAML (`pyproject.toml`), so no JSON Schema library is added.
  `WI-LRH-STEWARD-STORE-AND-RUNS` (PR #892) adds the `lrh steward` command
  group and the store's `snapshots/` directory that this item builds on.
  Verdict: proceed, following the pr-brief validator pattern.
- **Demand search:** `WS-LRH-SESSION-STEWARD` dashboard track D1 (this item)
  and `PROP-LRH-WORK-DASHBOARD`'s Implementation Plan step 1. No backlog
  entry. Verdict: link; close nothing.

## Scope

- A new module (for example `src/lrh/steward_snapshot.py`) that loads and
  validates a snapshot JSON file and a `threads.yaml` file.
- Two subcommands under the existing `lrh steward` group:
  `snapshot validate PATH` and `threads validate PATH`, each with
  `--format text|json`.
- A schema reference doc, synthetic fixtures, and unit and CLI tests.

## Required Changes

1. **Schema doc.** Write `docs/reference/schemas/steward-snapshot.md`:
   - field tables for the snapshot (`schema`, `schema_version`,
     `generated_at`, `generator`, `sources`, `threads`, `user_actions`,
     `sessions`, `prs`, `ready_to_start`) and for each nested object;
   - all seven fixed vocabularies: `lifecycle`, `triage`, `ask.kind`,
     `ask.gate`, `done.reason`, `generator.kind` and `assigned_by`;
   - the `assigned_by` vocabulary, naming the assigning rule of the
     proposal's Decision 2 that decided: `pin` (rule 1), `work_item` or
     `workstream` (rule 2), `pr_author` (rule 3), `repo` (rule 4),
     `sidebar_group` (rule 5). Title keywords only suggest a thread, and an
     Unsorted session has no thread, so neither has an `assigned_by` value;
   - a session's `thread` object, `{id, assigned_by, candidates}`. An
     Unsorted session has `id: null` and `assigned_by: null`, and
     `candidates` lists the thread ids that tied (Decision 2's "its
     candidates");
   - whether each field is required or optional, including the fields this
     item adds beyond the proposal's text: `parked.waits_on`,
     `parked.trigger`, `done.evidence` and `close_log_row`;
   - the action-batch mapping (sections 0 and A–F);
   - content limits and evolution rules;
   - a section on the `threads.yaml` format;
   - a link from `docs/reference/schemas/README.md`.
2. **Snapshot validation.** Errors for each of these:
   - `schema` is not `lrh.steward.snapshot`, or `schema_version` is not `1`;
   - a required field is missing;
   - a value is outside its vocabulary (`lifecycle`, `triage`, `ask.kind`,
     `ask.gate`, `done.reason`, `generator.kind`, `assigned_by`);
   - a lifecycle lacks its detail:
     - `waiting_on_user` needs `ask`, which needs `kind`, `gate` and
       `question`;
     - `parked` needs `parked.waits_on` and `parked.trigger`;
     - `done` needs `done.reason` and `done.evidence`;
     - `archived` needs `close_log_row`;
   - a `simple_yes` or `choose` ask lacks a non-empty `ready_reply`
     (`outside_step`, `real_decision` and `moot` asks may have none);
   - a session's `thread.id` and `thread.assigned_by` are not both set or
     both null;
   - a `thread.id` or a `thread.candidates` entry names no declared thread;
   - a thread id is not a lowercase slug, or appears twice;
   - a thread's `parent` is unknown, or parents form a cycle;
   - a PR key is not of the form `owner/repo#n`;
   - an `ask.locks[].pr` names no key in `prs`;
   - a timestamp is not an ISO-8601 date-time with seconds and a `Z` or
     `+HH:MM` / `-HH:MM` offset;
   - a session id does not start with `local_`, or appears twice;
   - `question` is longer than 300 characters.

   Warnings for each of these:
   - a session's `prs` entry is missing from `prs`;
   - `verified.at` is older than `generated_at` by more than 24 hours;
   - thread nesting deeper than three.

   Unknown fields are ignored.
3. **Threads validation.** Errors for each of these:
   - a duplicate thread id, or one that is not a lowercase slug;
   - a missing `title`;
   - an unknown `parent`, or a cycle;
   - a `match` key outside `repos`, `workstreams`, `work_items`,
     `pr_authors` and `sidebar_groups`;
   - a pin to an unknown thread, or a pin whose key does not start with
     `local_`.

   Warning: nesting deeper than three (Decision 1 recommends at most three).
4. **CLI.**
   - Wire `lrh steward snapshot validate` and `lrh steward threads validate`
     next to the subcommands from `WI-LRH-STEWARD-STORE-AND-RUNS`.
   - Exit codes: `0` valid, `1` invalid, `2` for a usage error or an
     unreadable or unparsable file.
   - JSON output: `{path, valid, errors, warnings}`.
   - Document both in `docs/reference/cli/steward.md`.
5. **Fixtures and tests.** Add synthetic fixtures under
   `tests/fixtures/steward/` and tests for every rule above.

## Non-Goals

- `lrh steward snapshot build`, `snapshot render` or `threads resolve`
  (dashboard track D2–D4).
- Writing a snapshot, or adding `threads.yaml` to `lrh steward init`. The
  maintainer curates the thread map; `init` already creates `snapshots/`.
- Publishing or rendering the dashboard artifact.
- Validating that sessions, PRs or work items exist in the app, on GitHub or
  in repositories. The validator checks the file only.
- Reading or writing the live store.

## Acceptance Criteria

- `docs/reference/schemas/steward-snapshot.md` documents:
  - schema v1, with every field and vocabulary;
  - the action-batch mapping;
  - content limits and evolution rules;
  - the `threads.yaml` format.

  It is linked from the schemas README.
- `lrh steward snapshot validate` and `lrh steward threads validate` report
  errors and warnings in text or JSON. They exit `0`, `1` or `2` as specified.
- The validators enforce every rule in Required Changes 2–3. Unknown fields
  are ignored, and a `schema_version` other than `1` is an error.
- `tests/fixtures/steward/` holds only synthetic data:
  - a valid snapshot covering every lifecycle value and ask kind;
  - a valid three-deep `threads.yaml` with pins;
  - one invalid fixture per rule.
- Tests cover every rule. `scripts/test` passes, `lrh validate` reports 0
  errors, and `docs/reference/cli/steward.md` documents both subcommands.

## Validation

- scripts/version tools
- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward snapshot validate tests/fixtures/steward/snapshot_valid.json --format json
- lrh steward threads validate tests/fixtures/steward/threads_valid.yaml --format json

## Risk Notes

- **Order of landing:** the `lrh steward` command group (PR #892) and the
  proposal this item cites (PR #893) have both merged.
- **Strictness:**
  - Too strict, and the hand-run steward can't write snapshots in Phase 1.
  - Too loose, and D2–D4 meet surprises.

  Keep checks to structure, identity and vocabulary. Freshness and a
  session's `prs` entry missing from `prs` are warnings. A `thread.id` or an
  `ask.locks[].pr` that names nothing is an error, because the dashboard
  cannot place the session or show the lock.
- **Privacy:** fixtures must be synthetic. Don't copy real session ids,
  titles or questions from the private store into the repository.

---
id: WI-LRH-STEWARD-THREADS-RESOLVE
title: "lrh steward threads resolve: assign sessions to threads by precedence"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented in PR #912: `lrh steward threads resolve` assigns each session one primary thread by PROP-LRH-WORK-DASHBOARD Decision 2''s precedence and reports Unsorted sessions with their candidates, with tests and docs.'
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
  - "modify threads.yaml or any snapshot (resolve reports only)"
  - "call the network or Claude desktop app session tools"
  - "implement lrh steward snapshot build or snapshot render (dashboard track D2, D4)"
  - "add a runtime dependency"
acceptance:
  - "lrh steward threads resolve THREADS FACTS [--format text|json] (default text) validates threads.yaml with the D1 validator and the session-facts file, then assigns each session by PROP-LRH-WORK-DASHBOARD Decision 2's precedence; it exits 0 when resolved (Unsorted sessions are not an error), 1 when either input is invalid, and 2 for a usage error or an unreadable or unparsable file"
  - "A tie at the deciding rule assigns nothing and stops evaluation: the session is Unsorted with the tied candidates. Rule 4 assigns only root threads. Title keywords (rule 6) only add suggestions to Unsorted sessions"
  - "Each session's thread object has the snapshot's sessions[].thread shape, so a snapshot built from it passes lrh steward snapshot validate"
  - "The session-facts input format and the resolution algorithm are documented in docs/reference/schemas/steward-snapshot.md, and the subcommand in docs/reference/cli/steward.md"
  - "Unit and CLI tests cover every rule, a tie at every rule, rule 4's root mapping, suggestions, and stale pins, on synthetic fixtures; scripts/test passes; lrh validate reports 0 errors"
---

# WI-LRH-STEWARD-THREADS-RESOLVE

## Summary

Add `lrh steward threads resolve`: given `threads.yaml` and a file of session
facts, it assigns each session one primary thread by the precedence in
`PROP-LRH-WORK-DASHBOARD` Decision 2, and reports the Unsorted sessions with
their tied candidates. It is a pure function of its two inputs. This is D3
of the dashboard track in `WS-LRH-SESSION-STEWARD`.

## Problem / Context

Decision 2 makes assignment deterministic and explainable: the first rule
that yields a single answer wins, and a tie at the deciding rule goes to
Unsorted rather than guessing. D1 (PR #900) defined `threads.yaml`, the
snapshot's `thread {id, assigned_by, candidates}` object and its validator;
nothing yet computes an assignment. D4 (`lrh steward snapshot build`) will
call this resolver, and the hand-run steward can use it before D4 exists.

The session facts the rules need (repository, branch, sidebar group, work
items, workstreams, PR authors) come from the desktop app's session list and
`lrh steward evidence`, which only a steward skill can combine. So the
resolver takes them as an input file rather than gathering them.

### Prior art check

- **Duplication search:** no code assigns sessions to threads.
  `src/lrh/control_plane/precedence.py` resolves control-plane artifact
  precedence, an unrelated domain. `src/lrh/steward_snapshot.py`
  (`validate_threads`, `ASSIGNED_BY_VALUES`, `MATCH_KEYS`) is reused, not
  duplicated. Verdict: proceed as a new module beside it.
- **Demand search:** `PROP-LRH-WORK-DASHBOARD` Implementation Plan item 3 and
  `WS-LRH-SESSION-STEWARD`'s dashboard track (D3) name this item; no backlog
  entry. Verdict: link to both; close nothing.

## Scope

- A new module `src/lrh/steward_threads.py` and a `resolve` subcommand under
  `lrh steward threads`.
- A documented session-facts input format.
- Reference docs and tests.

## Required Changes

1. **Session-facts input.** A JSON file
   `{"sessions": [{session_id, title, repo?, branch?, sidebar_group?,
   work_items?, workstreams?, pr_authors?}]}`. `session_id` (a `local_` id,
   unique) and `title` are required; the lists are lists of strings. Unknown
   fields are ignored. Invalid facts are reported with the D1 finding shape
   (`code`, `location`, `message`) and these codes: `facts_not_object` (the
   file is not an object), `missing_field`, `wrong_type`, `session_id` (D1's
   code for an id without the `local_` prefix) and `duplicate_session`.
2. **Resolution**, per session, stopping at the first rule with any
   candidates:
   1. **pin:** `pins[session_id]`.
   2. **work_item:** threads whose `match.work_items` meets the session's
      `work_items`; then **workstream:** the same for `workstreams`. Work items
      are tried first, being more specific. Both compare exactly, as does
      `sidebar_group`; `pr_author` and `repo` ignore case.
   3. **pr_author:** `match.pr_authors` (case-insensitive).
   4. **repo:** threads whose `match.repos` contains the session's `repo`
      (case-insensitive), each mapped to its root thread; the candidates are
      those roots, de-duplicated, so two matching threads under one root are
      one candidate rather than a tie.
   5. **sidebar_group:** `match.sidebar_groups` (exact).
   One candidate assigns it with that `assigned_by`. More than one is a tie:
   the session is Unsorted (`id: null`, `assigned_by: null`) with
   `candidates`, and later rules are not tried. No candidates at any rule is
   Unsorted with no candidates.
3. **Suggestions (rule 6).** For Unsorted sessions only, list threads whose
   `title` or `id` appears in the session title as whole words, folding case
   as rules 3 and 4 do and treating spaces and hyphens alike (so
   `alpha-tools` matches "Alpha Tools" and "alpha-tools"). Suggestions never
   assign.
4. **Report.** JSON: `{threads, facts, sessions: [{session_id, title, thread,
   suggestions?}], unsorted: [session_id], counts: {pin, work_item,
   workstream, pr_author, repo, sidebar_group, unsorted}, warnings}`, where
   `threads` and `facts` are the input paths as given. A pin
   for a session absent from the facts is a `stale_pin` warning. Text format:
   one line per session plus the counts.
5. **CLI.** `lrh steward threads resolve THREADS FACTS [--format text|json]`,
   defaulting to `text` like the D1 validators.
   Exit 0 resolved, 1 invalid `threads.yaml` or facts (nothing resolved), 2
   usage, unreadable or unparsable.
6. **Tests and fixtures.** Synthetic `tests/fixtures/steward/` additions
   (including `session_facts_valid.json`, which Validation runs): one
   case per rule, a tie at every rule (and that a tie does not fall through),
   rule 2's work-item-before-workstream order, rule 4 mapping a child match to
   its root and a two-root tie, suggestions only for Unsorted, a stale pin,
   invalid facts, and a round trip: resolved `thread` objects placed in a
   snapshot pass `validate_snapshot`.
7. **Docs.** `docs/reference/schemas/steward-snapshot.md`: a "Session facts"
   section and a "Thread resolution" section with the rule order and tie
   behaviour. `docs/reference/cli/steward.md`: a `## threads resolve` section.

## Non-Goals

- Gathering facts (the session list and `lrh steward evidence`), or deriving
  work items from branch names.
- Writing assignments into a snapshot (D4) or editing `threads.yaml`; the
  steward edits the map only with the maintainer's yes (Decision 1).
- Rendering (D2).

## Acceptance Criteria

- The CLI validates both inputs and assigns by Decision 2's precedence, with
  the stated exit codes.
- Ties stop evaluation and go to Unsorted with candidates; rule 4 assigns
  only roots; suggestions never assign.
- Resolved thread objects validate inside a snapshot.
- The facts format, algorithm and subcommand are documented.
- Tests cover every rule and tie; `scripts/test` and `lrh validate` pass.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward threads resolve tests/fixtures/steward/threads_valid.yaml tests/fixtures/steward/session_facts_valid.json --format json

## Risk Notes

- A wrong assignment hides a session in the wrong thread; Decision 2 prefers
  an honest Unsorted. The tie rule and the root-only repo rule are the
  safeguards, and both are tested.
- Rule 4's reading ("that repository's root thread") maps a child thread's
  repo match to its root, so listing a repo on a child never pulls a session
  into the child by repository alone.

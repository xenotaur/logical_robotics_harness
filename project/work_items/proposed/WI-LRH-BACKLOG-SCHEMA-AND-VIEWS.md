---
id: WI-LRH-BACKLOG-SCHEMA-AND-VIEWS
title: "Backlog entry schema, lrh validate checks, and read-only lrh backlog list/search"
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
owner: null
contributors: []
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams:
  - WS-PER-FILE-BACKLOG
related_design:
  - project/design/proposals/proposed/lrh-per-file-backlog/00_proposal.md
  - project/design/backlog.md
depends_on: []
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - add_cli_command
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - implement_lrh_backlog_write_side
  - migrate_lrh_backlog
  - implement_semantic_search
acceptance:
  - "lrh validate applies every PROP-LRH-PER-FILE-BACKLOG Decision 7 check to files under project/backlog/open/ and project/backlog/closed/, and runs no backlog checks when project/backlog/ is absent"
  - "lrh backlog list filters by --status, --kind and --priority, shows only open entries unless --status or --all says otherwise, and prints text, table and JSON"
  - "lrh backlog search does deterministic substring matching over frontmatter and body, consistent with lrh search and lrh memory search, and also searches non-stub legacy backlog files, labelling those matches legacy"
  - "lrh validate warns about any tracked file outside project/backlog/ whose basename matches *backlog*.md and that is neither a Decision 7 pointer stub (type: backlog_pointer frontmatter and a short, heading-free body) nor marked backlog_exempt"
  - "The schema reference documents the Decision 4 related: rule, and lrh validate warns on any related: item that is not bare or matches none of its shapes"
  - "lrh validate reports 0 errors and scripts/test passes"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/backlog_workflow.py
  - src/lrh/control/validator.py
  - src/lrh/cli/main.py
  - docs/reference/schemas/backlog-entry.md
  - docs/reference/cli/backlog.md
  - tests/backlog_workflow_test.py
  - tests/control_tests/validator_test.py
  - tests/cli_tests/backlog_test.py
---

# Backlog entry schema, lrh validate checks, and read-only lrh backlog list/search

## Summary

Deliver the read side of per-file backlog entries: a documented frontmatter
schema for `project/backlog/{open,closed}/<id>.md`, frontmatter-only checks
in `lrh validate`, and read-only `lrh backlog list` and `lrh backlog search`.
This is item 1 of `WS-PER-FILE-BACKLOG`.

## Problem / Context

`PROP-LRH-PER-FILE-BACKLOG` replaces hand-edited single-file backlogs with
one Markdown file per entry. Its Decision 8 ships the read side first:
read-only views cannot damage a repository, and making search-before-add
cheap addresses the observed dedupe failure (the duplicated LCATS entries
at LCATS `backlog.md:178` and `:845`). Until the write side exists, agents
create entry files directly, so `lrh validate` must catch schema errors from
the first phase (Decision 7). Item 2 (migrating LRH's backlogs) depends on
this item.

The PR #890 and PR #908 substitute self-reviews found that the first
`related:` shape rule misread values LRH backlogs already cite: PR numbers,
slash commands, and annotated prose. Decision 4 now settles it: one bare
reference per item, whole-value shapes read in order, and a validation warning
for anything unrecognized. This item implements that rule; it does not define
it.

### Duplication search
- In-repo: No existing implementation found. `git grep -i 'lrh backlog' --
  src project/work_items` matches only a docstring in
  `src/lrh/steward_workflow.py:69` saying the steward inbox is "not the LRH
  backlog". Precedents to follow: `lrh memory list|search`
  (`src/lrh/memory_workflow.py`, `src/lrh/prompt_workflow_memory.py`,
  delivered by `WI-LRH-MEMORY-READ-SIDE`) and `lrh search`
  (`src/lrh/prompt_workflow_search.py`) for substring search;
  `src/lrh/control/validator.py` for per-artifact schema and bucket checks.
- Sibling repos: prosoc `WI-CARD-AUDIT-BACKLOG-SYNC` (table-append helper,
  prosoc PR #148) writes to prosoc's legacy table format; not reusable here.
- External libraries: Backlog.md (`MrLesk/Backlog.md`) was assessed in the
  proposal and not adopted.
- Recommendation: Proceed.

### Demand search
- Work items: None found.
- Proposals: Found — `PROP-LRH-PER-FILE-BACKLOG` (this item implements the
  read side of its Decisions 2-8).
- Backlog: No matching LRH entry.
- Recommendation: No action; link from `WS-PER-FILE-BACKLOG` `work_items:`.

## Scope

- Document the backlog entry frontmatter schema, including Decision 4's
  `related:` shapes.
- Add frontmatter-only backlog checks to `lrh validate`.
- Implement read-only `lrh backlog list` and `lrh backlog search`.

## Required Changes

1. Add `docs/reference/schemas/backlog-entry.md` documenting the schema from
   Decision 4 (required `id`, `title`, `status`, `noted`; optional `source`,
   `priority`, `kind`, `subject`, `revisit_when`, `promoted_to`, `closed`,
   `related`), the status set `open | deferred | promoted | resolved |
   dropped`, the bucket rule (`open` and `deferred` in `open/`, all others in
   `closed/`; Decision 2), slug IDs (Decision 3), and the legacy pointer stub
   and `backlog_exempt` marker (Decision 7). Link it from
   `docs/reference/schemas/README.md`.
2. Document Decision 4's `related:` rule in that reference, with its
   patterns as written there: one bare reference per item (no `;` and no
   whitespace apart from the space in `PR #<n>`), read by shape with the
   first match winning and each shape matching the whole item (URL, slash
   command including `/<plugin>:<name>`, pull request, repository path
   including the `./` root prefix, trailing `/`, and `:<line>` or
   `:<start>-<end>` suffixes, LRH artifact ID, commit, backlog entry ID), and
   anything not bare or unmatched unrecognized. Implement the bare check
   and shape classifier once, for the validator to use. `lrh validate` does
   not resolve `related:` values, and `list`/`search` treat them as opaque
   strings.
3. Add backlog checks to `src/lrh/control/validator.py`, run only when
   `project/backlog/` exists, implementing every Decision 7 rule: `id`
   present, lowercase-kebab and equal to the filename stem; `id` unique across
   `open/` and `closed/`; `title` present and non-empty; `status` in `open |
   deferred | promoted | resolved | dropped`; status/bucket agreement as a
   warning; `noted` parses as a date; `promoted_to` set when `status` is
   `promoted`; `revisit_when` non-empty when `status` is `deferred`;
   `closed`, when present, parses as a date; `closed` present for every
   entry in `closed/` (warning); `(kind, subject)` unique among the entries
   in `open/` (`open` and `deferred`) when both are set; each `related:` item
   is bare and matches a Decision 4 shape (warning). Also warn about any
   tracked file outside `project/backlog/` whose basename matches
   `*backlog*.md` (case-sensitive) and that is neither a pointer stub nor
   marked `backlog_exempt`, using Decision 7's stub test (`type:
   backlog_pointer` frontmatter, no heading below the title, at most 20
   non-blank lines). Bodies of entries are not validated.
4. Implement `src/lrh/backlog_workflow.py` with `list` (filters `--status`,
   `--kind`, `--priority`, `--all`; `--format text|table|json`; shows only
   `open` entries by default, per Decision 6) and `search` (deterministic,
   case-folded substring match over frontmatter and body, modelled on
   `src/lrh/prompt_workflow_search.py` and `lrh memory search`, which also
   searches legacy backlog files that fail Decision 7's stub test and labels
   those matches `legacy`). Implement the stub test once, shared by `search`
   and the validator.
5. Register the `backlog` noun with `list` and `search` in
   `src/lrh/cli/main.py`, and add `docs/reference/cli/backlog.md` linked from
   `docs/reference/cli/README.md`.
6. Add tests using fixture directories (not a real `project/backlog/` in this
   repository): `tests/control_tests/validator_test.py` for each check,
   including the absent-directory, `deferred`-without-`revisit_when`, and
   stray-legacy-file cases; `tests/backlog_workflow_test.py` for list
   filters, the default hiding of `deferred` and closed entries, all three
   output formats, and search matching, including legacy matches; and
   `tests/cli_tests/backlog_test.py` for the `backlog list` and `backlog
   search` CLI wiring.

## Non-Goals

- Does not begin implementation before `PROP-LRH-PER-FILE-BACKLOG` is
  adopted, following the `WS-LRH-MEMORY-COMMAND` precedent of treating
  adoption as the entry gate.
- Does not create `project/backlog/` in this repository or migrate any entry
  from `project/design/backlog.md` — that is item 2.
- Does not implement `lrh backlog add`, `close` or `organize` — that is item
  3, gated on an automated writer.
- Does not implement semantic or ranked search.
- Does not implement the `/lrh-backlog-sweep` cleanup skill — that is
  workstream item 5.
- Does not validate entry bodies or resolve `related:` values.

## Acceptance Criteria

- `lrh validate` applies every Decision 7 check to files under
  `project/backlog/open/` and `project/backlog/closed/`, reports status/bucket
  disagreement as a warning, and runs no backlog checks when
  `project/backlog/` is absent.
- `lrh backlog list` filters by `--status`, `--kind` and `--priority`,
  shows only `open` entries unless `--status` or `--all` says otherwise, and
  prints text, table and JSON output.
- `lrh backlog search <query>` returns entries by deterministic substring
  match across frontmatter and body, consistent with `lrh search` and `lrh
  memory search`, and labels matches from non-stub legacy files `legacy`.
- `lrh validate` warns about any tracked file outside `project/backlog/`
  whose basename matches `*backlog*.md` and that is neither a pointer stub
  nor marked `backlog_exempt`, with tests for a stub with an appended entry,
  an over-long stub, an exempt file, and an execution record named
  `..._BACKLOG_...`.
- `docs/reference/schemas/backlog-entry.md` documents Decision 4's
  `related:` rule, and `lrh validate` warns on a `related:` item that is not
  bare or matches none of its shapes, with a test for each shape, an
  annotated item, a `;`-joined item, a comma-joined item, a backtick-wrapped
  path, an absolute path, and a path with a trailing note.
- `lrh validate` reports 0 errors and `scripts/test` passes.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh backlog list --help`
- `lrh backlog search --help`

## Risk Notes

- The validator change runs on every `lrh validate`; the absent-directory
  guard keeps repositories without `project/backlog/` unaffected, and needs
  its own test.
- The `related:` classifier is easy to get subtly wrong at the shape
  boundaries (`PR #<n>` versus `<owner>/<repo>#<n>` versus a path, a commit
  versus a backlog entry ID) and in matching a prefix instead of the whole
  item; test each shape, the bare check, and the unrecognized case.
- Scope creep toward the write side or migration; both are later items.

## Related Workstream and Designs

- Workstream: `project/workstreams/proposed/WS-PER-FILE-BACKLOG.md` (item 1)
- Design: `project/design/proposals/proposed/lrh-per-file-backlog/00_proposal.md`
  (Decisions 2-8)

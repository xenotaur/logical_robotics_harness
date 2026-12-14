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
  - "lrh backlog list filters by --status, --kind and --priority and prints text, table and JSON"
  - "lrh backlog search does deterministic substring matching over frontmatter and body, consistent with lrh search and lrh memory search"
  - "The schema reference defines related: value shapes that cover URLs, PR references and slash commands as well as paths, planning IDs and backlog entry IDs"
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

The PR #890 substitute self-review found that Decision 4's `related:` shape
rule misreads values LRH backlogs already cite: PR numbers ("PR #510; PR
#514", `project/design/backlog.md:109`) would read as backlog entry IDs, and
slash commands (`/lrh-work-remains`, `:1764`) as repository paths. Defining
the schema is this item's job, so it settles that rule.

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
- Proposals: Found — `PROP-LRH-PER-FILE-BACKLOG` (this item implements its
  Decisions 3-8 read side).
- Backlog: No matching LRH entry.
- Recommendation: No action; link from `WS-PER-FILE-BACKLOG` `work_items:`.

## Scope

- Document the backlog entry frontmatter schema, including the `related:`
  value shapes.
- Add frontmatter-only backlog checks to `lrh validate`.
- Implement read-only `lrh backlog list` and `lrh backlog search`.

## Required Changes

1. Add `docs/reference/schemas/backlog-entry.md` documenting the schema from
   Decision 4 (required `id`, `title`, `status`, `noted`; optional `source`,
   `priority`, `kind`, `subject`, `revisit_when`, `promoted_to`, `related`),
   the `open/` and `closed/` bucket rule (Decision 2), and slug IDs
   (Decision 3). Link it from `docs/reference/schemas/README.md`.
2. Define `related:` value shapes in that reference, extending Decision 4 so
   every value LRH backlogs cite has exactly one reading. Proposed order,
   first match wins:
   - a value with a URL scheme (`https://...`) is a URL;
   - a value starting with `/` is a slash command (repository paths are
     repo-relative and never start with `/`);
   - `PR #<n>` or `<owner>/<repo>#<n>` is a pull-request reference;
   - a value containing `/` is a repository path, with root-level files
     written as `./<file>`;
   - a value starting with `WI-`, `WS-` or `PROP-` is a planning ID;
   - anything else is a backlog entry ID.
   Update the proposal's Decision 4 to match. `lrh validate` does not resolve
   `related:` values, and `list`/`search` treat them as opaque strings.
3. Add backlog checks to `src/lrh/control/validator.py`, run only when
   `project/backlog/` exists, implementing every Decision 7 rule: `id`
   present, lowercase-kebab and equal to the filename stem; `id` unique across
   `open/` and `closed/`; `title` present and non-empty; `status` in `open |
   promoted | resolved | dropped`; status/bucket agreement as a warning;
   `noted` parses as a date; `promoted_to` set when `status` is `promoted`;
   `(kind, subject)` unique among open entries when both are set. Bodies are
   not validated.
4. Implement `src/lrh/backlog_workflow.py` with `list` (filters `--status`,
   `--kind`, `--priority`; `--format text|table|json`) and `search`
   (deterministic, case-folded substring match over frontmatter and body,
   modelled on `src/lrh/prompt_workflow_search.py` and `lrh memory search`).
5. Register the `backlog` noun with `list` and `search` in
   `src/lrh/cli/main.py`, and add `docs/reference/cli/backlog.md` linked from
   `docs/reference/cli/README.md`.
6. Add tests using fixture directories (not a real `project/backlog/` in this
   repository): `tests/control_tests/validator_test.py` for each check,
   including the absent-directory case; `tests/backlog_workflow_test.py` for
   list filters, all three output formats, and search matching; and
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
- Does not validate entry bodies or resolve `related:` values.

## Acceptance Criteria

- `lrh validate` applies every Decision 7 check to files under
  `project/backlog/open/` and `project/backlog/closed/`, reports status/bucket
  disagreement as a warning, and runs no backlog checks when
  `project/backlog/` is absent.
- `lrh backlog list` filters by `--status`, `--kind` and `--priority`, and
  prints text, table and JSON output.
- `lrh backlog search <query>` returns entries by deterministic substring
  match across frontmatter and body, consistent with `lrh search` and `lrh
  memory search`.
- `docs/reference/schemas/backlog-entry.md` defines `related:` value shapes
  covering URLs, PR references and slash commands as well as paths, planning
  IDs and backlog entry IDs, and the proposal's Decision 4 matches it.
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
- The `related:` shape rule is easy to under-specify again; check it against
  every `**Related:**` value in `project/design/backlog.md` before settling.
- Scope creep toward the write side or migration; both are later items.

## Related Workstream and Designs

- Workstream: `project/workstreams/proposed/WS-PER-FILE-BACKLOG.md` (item 1)
- Design: `project/design/proposals/proposed/lrh-per-file-backlog/00_proposal.md`
  (Decisions 2-8)

---
resolution: 'Added a paragraph to STYLE.md § Test Tree Layout documenting the per-subcommand grouping of tests/meta_tests/ in PR #1037 (commit 913d0e15)'
blocked_reason: null
blocked: false
id: WI-STYLE-META-TESTS-GROUPING-NOTE
title: Document the per-subcommand grouping of tests/meta_tests/ in STYLE.md
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/audits/2026-12-20-meta-tests-layout-audit.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - move_any_test_files
  - edit_test_logic
  - change_existing_layout_rules
acceptance:
  - "STYLE.md section Test Tree Layout gains one short paragraph saying tests/meta_tests/ groups tests by lrh meta subcommand alongside its module mirrors"
  - "The paragraph says a subcommand's file usually pairs a library class with a CLI class but need not, and that new lrh meta subcommands follow the same grouping"
  - "The paragraph cites project/audits/2026-12-20-meta-tests-layout-audit.md for the reasoning"
  - "No other rule in the section changes"
  - lrh validate passes with 0 errors
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - STYLE.md
---

## Summary

Add one paragraph to `STYLE.md` § Test Tree Layout recording that
`tests/meta_tests/` groups tests by `lrh meta` subcommand, so the layout is
read as a documented choice and not as a convention violation.

## Problem / Context

`STYLE.md` § Test Tree Layout describes two layouts: a test file that mirrors
its source module, and a `<module>_tests/` subdirectory of per-feature files.
`tests/meta_tests/` follows neither exactly. Seven of its eleven test files
are named for an `lrh meta` subcommand (`config`, `init`, `inspect`, `list`,
`register`, `set_unset`, `where`), and `src/lrh/meta/` has no modules with
those names.

The audit in `project/audits/2026-12-20-meta-tests-layout-audit.md` (PR #986)
evaluated splitting the directory and recommended leaving it in place: six
files hold both library and CLI tests, so a split would cut files in two for
no gain in coverage. It also recommended writing the grouping down.

Prior-art check:

- Duplication: none. `STYLE.md` does not mention the grouping.
- Demand: the audit above.

## Scope

- One paragraph in `STYLE.md` § Test Tree Layout

## Required Changes

1. Add a short paragraph to `STYLE.md` § Test Tree Layout, after the
   `<module>_tests/` rules and before the paragraph on exceptions, saying:
   - `tests/meta_tests/` groups tests by `lrh meta` subcommand alongside its
     module mirrors;
   - a subcommand's file usually pairs a library class with a CLI class, but
     need not (`where_test.py` is CLI-only);
   - new `lrh meta` subcommands follow the same grouping;
   - the reasoning is in `project/audits/2026-12-20-meta-tests-layout-audit.md`.

## Non-Goals

- Do not move, rename or edit any test file.
- Do not change the module-mirror rule, the `<module>_tests/` rule, or the
  `tests/cli_tests/main_tests/` layout.
- Do not generalize the exception to other packages.

## Acceptance Criteria

- `STYLE.md` § Test Tree Layout gains one short paragraph saying
  `tests/meta_tests/` groups tests by `lrh meta` subcommand alongside its
  module mirrors.
- The paragraph says a subcommand's file usually pairs a library class with a
  CLI class but need not, and that new `lrh meta` subcommands follow the same
  grouping.
- The paragraph cites `project/audits/2026-12-20-meta-tests-layout-audit.md` for
  the reasoning.
- No other rule in the section changes.
- `lrh validate` passes with 0 errors.

## Validation

- `lrh validate`
- `git diff --stat` shows `STYLE.md` as the only changed file apart from the
  implementation's execution record

## Dependencies / Order

None. Independent of `WI-META-CLI-WIRING-TESTS-CONFIG-SET-UNSET`; they can
land in either order.

## Risk Notes

- `STYLE.md` is guidance other agents follow. Keep the paragraph specific to
  `tests/meta_tests/` so it is not read as permission to group by subcommand
  elsewhere.

---
resolution: 'Moved the 23 per-subcommand test files into tests/cli_tests/main_tests/ and updated path depth and current references in PR #980 (commit e03ad68670bfe2315cc943532485182db9d221d7)'
blocked_reason: null
blocked: false
id: WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION
title: Migrate remaining per-subcommand cli_tests files into cli_tests/main_tests/
type: operation
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on:
  - WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION
blocked_by: []
expected_actions:
  - edit_file
  - create_file
  - delete_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - address_meta_tests_ambiguity
  - add_cli_wiring_tests
acceptance:
  - All per-subcommand test files for main.py subcommands live under tests/cli_tests/main_tests/
  - True module mirrors (argcomplete_adapter, completion_sources, desktop_protocol, desktop_supervisor, github_cli, pr_brief, serve, serve_triage, vcs) remain at tests/cli_tests/
  - tests/cli_tests/main_test.py remains at tests/cli_tests/ (whole-CLI wiring)
  - No orphaned files remain at the old paths
  - No current guidance names a moved file at its old path, including in adopted or resolved artifacts
  - Every test file left at tests/cli_tests/ is listed as staying or was classified as staying by the same rule
  - scripts/test runs the same number of tests before and after the move
  - scripts/test passes with 0 failures
  - lrh validate passes with 0 errors
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - tests/cli_tests/main_tests/chain_defaults_test.py
  - tests/cli_tests/main_tests/conversation_test.py
  - tests/cli_tests/main_tests/dependency_map_test.py
  - tests/cli_tests/main_tests/design_test.py
  - tests/cli_tests/main_tests/match_test.py
  - tests/cli_tests/main_tests/memory_test.py
  - tests/cli_tests/main_tests/pii_test.py
  - tests/cli_tests/main_tests/planning_id_check_test.py
  - tests/cli_tests/main_tests/project_doctor_test.py
  - tests/cli_tests/main_tests/project_init_test.py
  - tests/cli_tests/main_tests/prompt_test.py
  - tests/cli_tests/main_tests/request_test.py
  - tests/cli_tests/main_tests/search_test.py
  - tests/cli_tests/main_tests/secrets_test.py
  - tests/cli_tests/main_tests/sessions_test.py
  - tests/cli_tests/main_tests/skills_test.py
  - tests/cli_tests/main_tests/snapshot_test.py
  - tests/cli_tests/main_tests/steward_test.py
  - tests/cli_tests/main_tests/steward_dashboard_test.py
  - tests/cli_tests/main_tests/steward_snapshot_test.py
  - tests/cli_tests/main_tests/steward_snapshot_build_test.py
  - tests/cli_tests/main_tests/steward_threads_resolve_test.py
  - tests/cli_tests/main_tests/work_items_test.py
---

## Summary

Migrate all remaining per-subcommand test files for `src/lrh/cli/main.py`
subcommands from `tests/cli_tests/` into `tests/cli_tests/main_tests/`,
completing the layout reorganization begun in
`WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION`.

## Dependencies / Order

This work item depends on `WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION`, which is
resolved (PR #958). That WI documented the `<module>_tests/` convention in
`STYLE.md`, created `tests/cli_tests/main_tests/__init__.py`, and moved
`survey_test.py` as the proof of concept.

PR #700 adds `tests/cli_tests/branches_test.py` and was still open on
2026-12-17. Check its state before starting: landing it first means its new
file can move with the others instead of appearing at the old location later.

## Problem / Context

The `<module>_tests/` convention is established and `survey_test.py` already
follows it. However, 23 more per-subcommand test files remain at
`tests/cli_tests/` as peers of true module mirrors. Their placement is
inconsistent with the rule and creates ambiguity for contributors adding
future subcommand tests. This WI completes the migration, leaving
`tests/cli_tests/` containing only true module mirrors and the whole-CLI
wiring file `main_test.py`.

## Scope

- Move the 23 per-subcommand test files into `tests/cli_tests/main_tests/`
- Leave true module mirrors and `main_test.py` in place at `tests/cli_tests/`
- Verify the full test suite still passes after all moves

## Required Changes

A file moves when it tests a subcommand through `src/lrh/cli/main.py`, either
in-process (`cli_main.main()`) or as a subprocess. A file stays when it mainly
tests another module directly, even if a few of its tests also go through
`main.py`.

Before moving anything, compare these lists with `tests/cli_tests/*_test.py`
and classify any file added since the refresh by the same rule.

Move the following files from `tests/cli_tests/` to
`tests/cli_tests/main_tests/`:

1. `chain_defaults_test.py`
2. `conversation_test.py`
3. `dependency_map_test.py`
4. `design_test.py`
5. `match_test.py`
6. `memory_test.py`
7. `pii_test.py`
8. `planning_id_check_test.py`
9. `project_doctor_test.py`
10. `project_init_test.py`
11. `prompt_test.py`
12. `request_test.py`
13. `search_test.py`
14. `secrets_test.py`
15. `sessions_test.py`
16. `skills_test.py`
17. `snapshot_test.py`
18. `steward_test.py`
19. `steward_dashboard_test.py`
20. `steward_snapshot_test.py`
21. `steward_snapshot_build_test.py`
22. `steward_threads_resolve_test.py`
23. `work_items_test.py`

Update the `Path(__file__).resolve().parents[N]` expressions in the moved
files, since each file ends up one level deeper:

- `parents[2]` (repo root) becomes `parents[3]` in:
  - `chain_defaults_test.py`
  - `conversation_test.py`
  - `match_test.py`
  - `memory_test.py`
  - `pii_test.py`
  - `project_doctor_test.py`
  - `project_init_test.py`
  - `prompt_test.py`
  - `search_test.py`
  - `secrets_test.py`
  - `sessions_test.py`
  - `skills_test.py`
  - `snapshot_test.py`
  - `steward_test.py`
  - `steward_dashboard_test.py`
  - `steward_snapshot_test.py`
  - `steward_snapshot_build_test.py`
  - `steward_threads_resolve_test.py`
- `parents[1]` (the `tests/` directory, used for `fixtures/steward_scan`)
  becomes `parents[2]` in `steward_test.py`.

Check every moved file for these patterns before committing. No other logic
changes are permitted.

Update references to the moved files' old paths wherever they act as current
guidance, even in an adopted or resolved artifact (`AGENTS.md` § Gate policy).
Search the repository for the old paths and judge each statement. Known at the
refresh:

- `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` names `sessions_test.py`, including in
  a validation command.
- `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS` names `work_items_test.py`.
- `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` plans a new `backlog_test.py` at the old
  location.
- The adopted proposal
  `project/design/proposals/adopted/lrh-skills-target-aware-install/00_proposal.md`
  lists `skills_test.py` under "Existing tests to extend, not replace".

Leave historical narrative as it is, such as execution records, audits,
evidence, and completed acceptance criteria that say where a file was when the
work was done.

Files that stay at `tests/cli_tests/` (true module mirrors or whole-CLI):

- `main_test.py` — whole-CLI wiring tests
- `argcomplete_adapter_test.py` → mirrors `src/lrh/cli/argcomplete_adapter.py`
- `completion_sources_test.py` → mirrors `src/lrh/cli/completion_sources.py`
- `desktop_protocol_test.py` → mirrors `src/lrh/desktop_protocol.py`
- `desktop_supervisor_test.py` → mirrors `src/lrh/desktop_supervisor.py`
- `github_cli_test.py` → mirrors `src/lrh/cli/github.py`
- `pr_brief_test.py` → mirrors `src/lrh/cli/pr_brief.py`
- `serve_test.py` → mirrors `src/lrh/serve.py`
- `serve_triage_test.py` → mirrors `src/lrh/serve_triage.py`
- `vcs_test.py` → mirrors `src/lrh/cli/vcs.py`

## Non-Goals

- Do not address the `meta_tests/` directory ambiguity — that is
  `WI-META-TESTS-LAYOUT-AUDIT`.
- Do not modify test logic beyond updating the `parents[N]` path expressions necessitated by the directory move.
- Do not create new tests for any subcommand.
- Do not add CLI wiring tests for subcommands lacking them — that is
  `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`.

## Acceptance Criteria

- All 23 per-subcommand files listed in Required Changes exist under
  `tests/cli_tests/main_tests/` and no longer exist at `tests/cli_tests/`.
- Every `*_test.py` file left at `tests/cli_tests/` is on the "Files that
  stay" list or was classified as staying by the same rule.
- `scripts/test` runs the same number of tests before and after the move.
- No current guidance names a moved file at its old path, including in adopted or
  resolved artifacts.
- True module mirror files and `main_test.py` remain at `tests/cli_tests/`.
- `scripts/test` passes with 0 failures.
- `lrh validate` passes with 0 errors.

## Validation

- `lrh validate`
- `scripts/test`
- `scripts/lint`

## Risk Notes

- **Path-depth breakage:** after the move, `parents[2]` resolves to `tests/`
  instead of the repo root, which breaks subprocess `cwd`, project-root
  arguments and fixture paths. `steward_test.py` also needs its `parents[1]`
  updated, which a search for `parents[2]` alone would miss.
- **Silent test loss:** `unittest` discovery silently skips a directory without
  an `__init__.py` and still reports OK. `tests/cli_tests/main_tests/__init__.py`
  exists, but a passing run alone does not prove the moved tests ran, so compare
  the test count before and after.
- Moving 23 files in one PR is the minimum necessary to reach a
  consistent state; splitting further would leave `tests/cli_tests/` in a
  partially-migrated state that contradicts the new rule.

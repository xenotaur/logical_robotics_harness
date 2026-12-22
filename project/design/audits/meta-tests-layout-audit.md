---
title: "meta_tests/ Layout Audit"
date: 2026-12-20
status: completed
type: audit
scope: meta-tests-layout
---

# `tests/meta_tests/` Layout Audit (2026-12-20)

Prompt ID: `PROMPT(WI-META-TESTS-LAYOUT-AUDIT:WI_META_TESTS_LAYOUT_AUDIT)[2026-12-20T23:28:23+00:00]`
Work item: `WI-META-TESTS-LAYOUT-AUDIT`. Audited at `origin/main` commit
`63b21312`, after `WI-TEST-LAYOUT-SUBDIRECTORY-CONVENTION` (PR #958) and
`WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION` (PR #980) landed.

## Recommendation

**Leave the files where they are, and fix the two gaps the audit found.**

- Do not split `tests/meta_tests/` into module mirrors and
  `tests/cli_tests/main_tests/meta_tests/`. The split cannot be done by moving
  files: six of the eleven files hold both library tests and CLI tests.
- Add CLI wiring tests for `lrh meta config` and `lrh meta unset`. Neither is
  invoked through the CLI by any test. `lrh meta set` is invoked only on an
  error path.
- Record in `STYLE.md` that `tests/meta_tests/` groups tests by `lrh meta`
  subcommand, so the next contributor does not read it as a convention
  violation.

Both follow-ons need their own work items. Drafts are under
"Follow-on actions".

## Method

Each file under `tests/meta_tests/` was read and each test class was
classified by whether its tests run `python -m lrh.cli.main` in a subprocess
(directly or through a `_run_lrh` helper) or call `lrh.meta` functions
directly. No test under `tests/meta_tests/` calls `cli_main.main()`
in-process. CLI coverage per
subcommand was traced by searching every file under `tests/` for an argument
list that names `"meta"` followed by the subcommand.

Nothing was moved or edited, and no tests were run for this audit.

## Classification

`src/lrh/meta/` has three modules: `workspace.py`, `local_state_model.py` and
`profiles.py`. The directory holds 117 tests in 20 classes; 29 tests go
through the CLI.

| File | Tests | Through the CLI | Category |
|---|---|---|---|
| `workspace_test.py` | 15 | 3 | Mixed: module mirror of `workspace.py`, plus one CLI class |
| `local_state_model_test.py` | 11 | 0 | Module mirror of `local_state_model.py` |
| `profiles_test.py` | 17 | 0 | Module mirror of `profiles.py` |
| `config_test.py` | 7 | 0 | Library tests for the config functions in `workspace.py`; no CLI dispatch |
| `init_test.py` | 14 | 5 | Mixed: `TestMetaInitRuntime` (library) and `TestMetaInitCli` |
| `inspect_test.py` | 9 | 4 | Mixed: `TestMetaInspectRuntime` and `TestMetaInspectCli` |
| `list_test.py` | 9 | 1 | Mixed: `TestMetaListRuntime` and `TestMetaListCli` |
| `register_test.py` | 19 | 5 | Mixed: `TestMetaRegisterRuntime` and `TestMetaRegisterCli`, which itself holds 2 library tests |
| `set_unset_test.py` | 6 | 1 | Mixed: `TestMetaSetUnset` and `TestMetaSetUnsetCli` |
| `where_test.py` | 9 | 9 | CLI-dispatch test for `lrh meta where` |
| `cli_flow_integration_test.py` | 1 | 1 | Integration test across `init`, `list` and `register` |

Three files are named for a source module. Two of them,
`local_state_model_test.py` and `profiles_test.py`, are library-only mirrors;
`workspace_test.py` also holds three CLI tests, so it is one of the six mixed
files. One file is an integration test whose name already says so. Seven files are named for a `lrh meta` subcommand
(`where_test.py` among them). Five of those pair a library class with a CLI
class; `config_test.py` has no CLI class.

The work item lists nine files. It omits `cli_flow_integration_test.py`,
which predates it, and `profiles_test.py`, added in December. The directory
holds 11.

## CLI wiring coverage for `lrh meta`

| Subcommand | Invoked through the CLI in |
|---|---|
| `init` | `init_test.py`, `cli_flow_integration_test.py`, `tests/cli_tests/main_test.py` (`--help` only, in-process) |
| `list` | `list_test.py`, `workspace_test.py`, `cli_flow_integration_test.py` |
| `where` | `where_test.py` |
| `register` | `register_test.py`, `workspace_test.py`, `cli_flow_integration_test.py`, `tests/cli_tests/main_test.py` (`--help` only, in-process) |
| `refresh` | `register_test.py` |
| `inspect` | `inspect_test.py`, `tests/cli_tests/main_tests/request_test.py` |
| `set` | `set_unset_test.py` (argument-rejection path only) |
| `config` (`list`, `get`, `set`, `unset`) | **none** |
| `unset` | **none** |

- **`lrh meta config` is a real gap.** The work item asked for this to be
  settled. `config_test.py` calls `workspace.get_meta_config_value`,
  `set_meta_config_value`, `unset_meta_config_value` and `read_meta_config`
  directly. No test parses or dispatches `lrh meta config` or any of its four
  subcommands.
- **`lrh meta unset` is a second gap**, not named in the work item.
  `set_unset_test.py` tests `workspace.unset_project_fields_in_workspace`
  directly, and its one CLI test covers `lrh meta set` only.
- **`lrh meta set` is covered thinly.** Its one CLI test,
  `test_set_rejects_unknown_args`, checks that an unknown flag is rejected. The
  test does reach the `set` dispatch branch, which rejects the flag as its
  first step (`src/lrh/cli/main.py:2604-2606`). The update itself never runs,
  so no test dispatches a successful `lrh meta set`.

## Assessment

**The ambiguity is real but mostly cosmetic.** The directory name follows the
package-mirror rule, while seven of its files are organized by subcommand. A
reader who expects one test file per source module will not find
`init.py` or `register.py` under `src/lrh/meta/`. That is confusing on first
read. It has not caused a maintenance problem that this audit could find: the
files are discovered and run, and each subcommand's tests are easy to locate
by name.

**The grouping is deliberate and useful.** `workspace.py` implements nearly
all of `lrh meta`, so the per-subcommand files are per-feature tests of one
large module. Keeping each subcommand's library tests next to its CLI tests
means one file answers "is `lrh meta register` tested?".

**The layout hid the wiring gaps.** A file named `config_test.py` in a
directory where most subcommand files pair library and CLI classes looks like
it covers
the command. It does not. This is the one place where the layout carried a
cost.

## The proposed split, evaluated

The work item proposed keeping module mirrors in `tests/meta_tests/` and
moving CLI-dispatch tests to `tests/cli_tests/main_tests/meta_tests/`.

- **It is not a relocation.** Only `where_test.py` and
  `cli_flow_integration_test.py` could move whole. Five files would have to be
  cut in two, and `workspace_test.py` would lose one class. The cut is not
  always at a class boundary: `TestMetaRegisterCli` holds two library-only
  tests, so `register_test.py` would need splitting method by method.
  The work item's risk note calls the follow-on "a low-risk pure relocation";
  that no longer holds.
- **It would duplicate setup.** The library and CLI classes in each file share
  imports and workspace-building code.
- **It adds a third directory level** that `STYLE.md` does not describe:
  `tests/cli_tests/main_tests/meta_tests/`.
- **It separates tests that are read together.** After the split, checking one
  subcommand means opening two files in two trees.
- **It would not close the gaps.** Moving tests does not add the missing ones.

An alternative, `tests/meta_tests/workspace_tests/<feature>_test.py`, would
follow the new `<module>_tests/` rule literally. It moves the seven
subcommand-named files for a purely nominal gain and still leaves the CLI classes outside `cli_tests/`.

Leaving the files in place and documenting the grouping costs one paragraph
in `STYLE.md` and no test churn.

## Follow-on actions

Neither is written to disk by this audit; each needs confirming first.

1. **Add CLI wiring tests for `lrh meta config`, `lrh meta unset` and a
   successful `lrh meta set`.**
   Suggested title: "Add CLI wiring tests for lrh meta config and lrh meta
   unset". Scope: a `TestMetaConfigCli` class in `config_test.py` covering
   `list`, `get`, `set` and `unset` through `python -m lrh.cli.main`, plus an
   `unset` test and a successful `set` test in `TestMetaSetUnsetCli`. This fits the pattern the other
   files already use. `WI-CLI-WIRING-TESTS-VALIDATE-GITHUB-WORKSTREAMS`
   excludes `meta_tests/`, so this needs its own work item or an explicit
   widening of that one.
2. **Document the `meta_tests/` grouping in `STYLE.md` § Test Tree Layout.**
   Suggested title: "Document the per-subcommand grouping of
   tests/meta_tests/ in STYLE.md". Scope: one short paragraph saying that
   `tests/meta_tests/` groups tests by `lrh meta` subcommand alongside its
   module mirrors, that a subcommand's file usually pairs a library class
   with a CLI class but need not (`where_test.py` is CLI-only), and that new
   `lrh meta` subcommands follow the same grouping. This audit may not edit `STYLE.md`.

## Notes

- This report is at `project/design/audits/`, the path the work item names.
  The repository's other audit reports are under `project/audits/`, which has
  an index in its `README.md`. Moving this file there is a separate decision.
- `profiles_test.py` reads a fixture through `parents[1]`. It would need the
  same depth fix the `main_tests/` migration applied if it ever moved.

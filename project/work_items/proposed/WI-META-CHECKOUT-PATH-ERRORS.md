---
id: "WI-META-CHECKOUT-PATH-ERRORS"
title: "Report unreadable checkouts correctly in lrh meta and lrh serve on every Python version"
type: "deliverable"
status: "proposed"
blocked: false
blocked_reason: null
resolution: null
owner: "anthony"
contributors:
- "anthony"
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
- "docs/reference/cli/serve.md"
- "docs/reference/cli/meta.md"
- "docs/reference/cli/steward.md"
depends_on: []
blocked_by: []
expected_actions:
- "edit_file"
- "run_tests"
- "create_pr"
forbidden_actions:
- "force_push"
- "delete_branch"
- "merge_pr"
- "publish_package"
- "deploy_remote_service"
acceptance:
- "On Python 3.11 and 3.14, /meta and /api/meta return 200 with one bad record of each of the four kinds registered, show each one as inaccessible, and still show the other projects normally."
- "On Python 3.11 and 3.14, the /project/<id>/ routes for such a record return 409 project_path_unreadable, and a checkout that is truly missing still returns no_local_checkout."
- "On Python 3.11 and 3.14, lrh meta inspect on such a record gives the reason without a traceback and does not call the path missing."
- "docs/reference/cli/steward.md and the three docstrings mention the 200-level nesting limit, and a command-line test checks that lrh steward snapshot validate exits 2 without a traceback on JSON nested past it."
required_evidence:
- "test_output"
- "lrh_validate"
artifacts_expected:
- "src/lrh/meta/workspace.py"
- "src/lrh/serve.py"
- "src/lrh/steward_build.py"
- "src/lrh/steward_threads.py"
- "tests/meta_tests/inspect_test.py"
- "tests/cli_tests/serve_test.py"
- "tests/cli_tests/main_tests/steward_snapshot_test.py"
- "docs/reference/cli/steward.md"
- "docs/reference/cli/serve.md"
- "docs/reference/cli/meta.md"
---

## Summary

When Meta checks a registered project's checkout, tell "missing" apart from
"cannot be read or resolved". One bad record should not take down `/meta`, and
no Python version should call an unreadable checkout missing. Also finish
documenting and testing the 200-level snapshot nesting limit added in PR #1018.

## Problem / Context

`inspect_registered_project_in_workspace` in `src/lrh/meta/workspace.py`
resolves the checkout path and calls `Path.exists()` on it. How that fails
depends on the Python version. Probed on macOS with 3.11.16 and 3.14.6, using a
registered checkout that was, in turn:

1. a folder with mode 000
2. a folder inside a mode-000 folder
3. a symlink loop
4. a path whose name is 300 characters long

All four behaved alike:

| Surface | Python 3.11 | Python 3.14 |
|---|---|---|
| `/meta` and `/api/meta` | connection dropped, for every project | 200 |
| `lrh meta inspect <project>` | traceback, exit 1 | reports the path as `missing` |
| `/project/<id>/` routes (cases 2 to 4) | 409 `project_path_unreadable` | 409 `no_local_checkout`, "which no longer exists" |

- **3.11:** resolving the path or calling `exists()` raises `OSError` or
  `RuntimeError`. `_inspect_registered_project` in `src/lrh/serve.py` and the
  `meta inspect` command catch only registry errors.
- **3.14:** `resolve()` no longer raises on a loop, and `exists()` returns
  `False` for any `OSError`.

The project routes were not probed for case 1.

`/meta` already has an `inaccessible` source state, with the diagnostic
`PROJECT_SOURCE_STATE_INACCESSIBLE`, that fits these records.

Separately, PR #1018 made `load_snapshot` reject JSON nested more than 200
levels deep. `docs/reference/cli/steward.md` and docstrings in
`src/lrh/steward_build.py` (two) and `src/lrh/steward_threads.py` (one) still
describe the error only as unreadable or invalid JSON, and no command-line test
covers the limit.

**Prior-art check**

- Duplication search: nothing in the repository handles this. Reuse the
  `inaccessible` source state and the `project_path_unreadable` error that
  `lrh serve` already has.
- Demand search: no existing work item, backlog entry or open PR asks for this.
  It follows up the closeout note of PR #1018.

## Scope

- How Meta classifies a registered checkout path and project path.
- How `/meta`, `/api/meta`, the `/project/<id>/` routes and `lrh meta inspect`
  report an unusable one.
- The documentation and test gaps for the snapshot nesting limit.

## Required Changes

1. `src/lrh/meta/workspace.py`: report a checkout or project path as existing,
   missing, or unusable with a reason, instead of raising or returning `False`.
   Cover errors from resolving the path as well as from checking it.
2. `src/lrh/serve.py`: show such a project as inaccessible on `/meta` and
   `/api/meta`, with the other projects unaffected. Its project routes return
   `project_path_unreadable` on every supported version.
3. `src/lrh/cli/main.py`, if needed: `lrh meta inspect` shows the reason without
   a traceback.
4. `docs/reference/cli/steward.md`, `src/lrh/steward_build.py` and
   `src/lrh/steward_threads.py`: mention the nesting limit.
5. `tests/meta_tests/inspect_test.py`, `tests/cli_tests/serve_test.py` and
   `tests/cli_tests/main_tests/steward_snapshot_test.py`: cover the behavior
   above.
6. `docs/reference/cli/serve.md` and `docs/reference/cli/meta.md`: update where
   the behavior changes.

## Non-Goals

- Changing what a checkout that is truly missing reports.
- Changing how project selectors match.
- Repairing bad records automatically.
- Fixing the `lrh steward threads validate` crash on a contrived YAML alias
  chain.

## Acceptance Criteria

- On Python 3.11 and 3.14, `/meta` and `/api/meta` return 200 with one bad
  record of each of the four kinds registered, show each one as inaccessible,
  and still show the other projects normally.
- On both versions, the `/project/<id>/` routes for such a record return 409
  `project_path_unreadable`, and a checkout that is truly missing still returns
  `no_local_checkout`.
- On both versions, `lrh meta inspect` on such a record gives the reason
  without a traceback and does not call the path missing.
- `steward.md` and the three docstrings mention the 200-level nesting limit,
  and a command-line test checks that `lrh steward snapshot validate` exits 2
  without a traceback on JSON nested past it.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `PYTHON=python3.14 scripts/test`
- `lrh validate`

## Risk Notes

- Other code reads the current exists/missing value. Its meaning for ordinary
  paths must not change.
- Tests that rely on permission bits must be skipped when run as root or on
  Windows.

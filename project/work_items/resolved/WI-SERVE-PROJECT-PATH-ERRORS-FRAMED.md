---
id: "WI-SERVE-PROJECT-PATH-ERRORS-FRAMED"
title: "Return a framed error, not a dropped connection, for unresolvable or unreadable project paths in lrh serve"
type: "deliverable"
status: "resolved"
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #964: lrh serve returns a framed 409 project_path_unreadable for unresolvable or unreadable project paths.'
owner: "anthony"
contributors:
- "anthony"
assigned_agents: []
parent_id: "WS-LRH-CONSOLE-LOCAL-DOGFOOD"
related_focus: []
related_roadmap: []
related_workstreams:
- "WS-LRH-CONSOLE-LOCAL-DOGFOOD"
related_design:
- "project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md"
- "docs/reference/cli/serve.md"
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
- "A registered project whose explicit project_dir is a symlink loop returns a 409 with error project_path_unreadable on the dependency-map, work-item detail, and work-item prompt HTML routes (framed page), HEAD, and /api/project/<id>/dependency-maps/<view> (JSON), instead of a dropped connection."
- "A registered project whose bound checkout, or the target of its project-directory symlink, cannot be read (permission denied) returns the same framed 409 project_path_unreadable on those routes instead of a dropped connection. This includes a project directory that passes is_dir() but lacks read or search access, such as a symlink target whose own mode is 000."
- "The page and the JSON message name the path and say why it cannot be used (symlink loop, or permission denied), and give lrh meta set <name> --project-dir DIR, plus lrh meta set <name> --local-repo-path PATH when the checkout itself is unreadable."
- "Existing outcomes are unchanged: the main fallback, project_not_found 404, no_local_checkout 409, no_project_directory 409 (including the unset-project_dir symlink-loop case), and the existing pages and payloads."
- "docs/reference/cli/serve.md replaces the not-yet-handled sentence for an explicit project_dir symlink loop and documents the new error."
required_evidence:
- "test_output"
- "lrh_validate"
artifacts_expected:
- "src/lrh/serve.py"
- "tests/cli_tests/serve_test.py"
- "docs/reference/cli/serve.md"
---

# Return a framed error, not a dropped connection, for unresolvable or unreadable project paths in lrh serve

## Summary

Two kinds of registered project make the `lrh serve` project routes fail
with a dropped connection and no HTTP status:

- a record whose explicit `project_dir` is a symlink loop;
- a checkout, or project-directory symlink target, that the server cannot
  read.

Catch both in serve and return a framed 409 that says what is wrong and how
to fix it, the same way PR #850 handles a missing project directory.

## Problem / Context

PR #850 (`WI-SERVE-PROJECT-DIR-MISSING-PAGE`, merged `89abb409`) found these
crashes while it was being reviewed. Both reproduce on `main` as well, and its
closeout note
(`project/executions/WI-SERVE-PROJECT-DIR-MISSING-PAGE/2026_12_12_19_40_59_WI_SERVE_PROJECT_DIR_MISSING_PAGE_CLOSEOUT_NOTE.md`)
records them as follow-ups. Its docs say the explicit `project_dir` symlink
loop is "not yet handled by these routes".

1. **Explicit `project_dir` symlink loop.**
   `meta_workspace.inspect_registered_project_in_workspace` resolves paths
   through `_normalize_path` (`src/lrh/meta/workspace.py:1275`, which calls
   `expanduser().resolve()`). On Python 3.11 that raises
   `RuntimeError: Symlink loop`. `_config_for_project_selector` catches only
   `(MetaRegistryError, ValueError)` (`src/lrh/serve.py:2876`), so the
   exception escapes the request handler.
2. **Unreadable checkout or link target.** Python 3.11's `Path.is_dir()`
   re-raises `PermissionError` (`EACCES`). The unguarded
   `resolved_path.is_dir()` (`src/lrh/serve.py:2922`) then escapes. Meta's
   own resolve or exists calls can raise the same way.
3. **A directory that exists but cannot be read.** Catching exceptions is
   not enough on its own. If a project directory, or a symlink target, has
   mode `000` while its parents are searchable, `resolve()`, `exists()`, and
   `is_dir()` all succeed. Later reads then fail with `PermissionError`, and
   the routes use the project as though it were valid. This was confirmed on
   Python 3.11.16 for a `<repo>/project` symlink to a `000` directory:
   `os.access(path, R_OK | X_OK)` was False, and `iterdir()` raised
   `PermissionError`.

The server's `handle_error` (`src/lrh/serve.py:4077`) reports the exception,
but no response is written. The browser, or LRH Console, sees a dropped
connection.

PR #850's PR-mode self-review round 4 reproduced both crashes with probes
against a real `serve` HTTP server, on the PR branch and on `main`.

### Duplication search

- In-repo: there is no existing work item or backlog entry. PR #850 handled
  only the case where `project_dir` is unset, through
  `_symlink_target_state` (`src/lrh/serve.py:3014`). Its closeout note names
  these two cases as follow-ups.
- External: not applicable; this is internal error handling in `lrh serve`.
- Recommendation: proceed.

### Demand search

- The demand comes from PR #850's closeout note and the owner's request to
  file it. Nothing to close or link.

## Scope

- In `_config_for_project_selector`, catch `OSError` and `RuntimeError` from:
  - the registry inspection;
  - the project-directory `is_dir()` check.
- After `is_dir()` passes, check read and search access explicitly.
- Map all of these to a new 409 `ProjectSelectorError` with
  `error: project_path_unreadable` and a framed page.
- Add tests and update the docs.

## Required Changes

1. Wrap `inspect_registered_project_in_workspace` and the
   `resolved_path.is_dir()` check in `_config_for_project_selector`. Catch
   `OSError` (including `PermissionError`) and `RuntimeError`, and raise a
   `ProjectSelectorError`:
   - status 409, error `project_path_unreadable`;
   - the selector's registry name, when it is known;
   - a message that names the path and the reason: "symlink loop" for a
     `RuntimeError`, and the OS error text such as "Permission denied" for an
     `OSError`.

   When the registry lookup itself raised, the record isn't available yet.
   Read the registry name from a plain registry listing
   (`list_registered_projects_in_workspace`), or fall back to the selector.
2. After `resolved_path.is_dir()` passes, also check
   `os.access(resolved_path, os.R_OK | os.X_OK)`. If that fails, raise the
   same `project_path_unreadable` error, with "permission denied" as the
   reason. Keep this guard narrow: it covers only the project directory,
   right before the scoped config is returned.
3. Set next actions with the existing `next_actions` mechanism:
   - `lrh meta set <name> --project-dir DIR` for a project-directory
     problem;
   - add `lrh meta set <name> --local-repo-path PATH` when the checkout
     itself can't be read.

   Keep the existing `no_local_checkout` and `no_project_directory` payloads
   unchanged.
4. Add a `project_path_unreadable` branch to
   `render_project_selector_error_page` (`src/lrh/serve.py:3045`). Its title
   is "Project path can't be used", and it shows the message and the
   commands.
5. Make HEAD return the same status and content type as GET. The existing
   selector pre-checks should cover this; verify it in tests.
6. Add tests in `tests/cli_tests/serve_test.py`:
   - An explicit `project_dir` symlink loop returns 409
     `project_path_unreadable`, for both `project` and a custom `control`.
     Check all four HTML routes, HEAD, and JSON.
   - A checkout directory with mode `000` returns the same.
   - A `<repo>/project` symlink into an unreadable directory returns the
     same.
   - A `<repo>/project` symlink whose target directory itself has mode
     `000`, with searchable parents, returns the same. This is the case that
     passes `is_dir()` and needs the access check.
   - Skip the permission tests where they can't fail: when running as root,
     or on Windows. Restore permissions in cleanup so the temporary
     directory can still be removed.
   - Regression: an unset `project_dir` symlink loop still gets
     `no_project_directory`.
7. In `docs/reference/cli/serve.md`, replace the "not yet handled" sentence
   and document `project_path_unreadable`.

## Non-Goals

- No change to Meta path resolution (`src/lrh/meta/`). This work catches
  Meta's exceptions in serve.
- No generic catch-all 500 handler for unrelated request errors.
- No change to `/meta`, the dashboard, or the design and workstream routes.
- No change to the `no_local_checkout` or `no_project_directory` cases or
  payloads.

## Acceptance Criteria

- An explicit `project_dir` symlink loop gets a framed 409
  `project_path_unreadable` on the HTML routes, HEAD, and JSON. The
  connection is not dropped.
- An unreadable checkout or symlink target gets the same treatment,
  including a target directory that exists but lacks read or search
  access.
- The message names the path and the reason, and the commands are the
  relevant `lrh meta set` repairs.
- Every existing selector outcome and payload is unchanged, including the
  unset-`project_dir` loop case.
- `docs/reference/cli/serve.md` documents the new error.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

## Dependencies / Order

- Builds on PR #850 (`WI-SERVE-PROJECT-DIR-MISSING-PAGE`, resolved). There
  are no open dependencies.

## Risk Notes

- Catch narrowly: only around the path-resolution calls, never around the
  whole route. Otherwise real bugs get reported as "path unreadable".
- Permission tests are environment-sensitive. Skip them under root, and
  restore the mode in `addCleanup` before the temporary directory is
  removed.
- `os.access` checks the real uid, so it always succeeds as root. The
  permission tests must still skip when running as root.
- Python 3.13 changed `Path.resolve` and `is_dir` error behavior. Test the
  outcome (the status and error code), not which exception type was raised.

## Related Workstream and Designs

- `project/workstreams/active/WS-LRH-CONSOLE-LOCAL-DOGFOOD.md`
- `docs/reference/cli/serve.md`
- PR #850: https://github.com/xenotaur/logical_robotics_harness/pull/850

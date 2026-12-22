---
id: "WI-LRH-PROFILES-WIRING"
title: "Select LRH profiles with --profile and LRH_PROFILE"
type: "deliverable"
status: "resolved"
blocked: false
blocked_reason: null
resolution: "Implemented and merged in PR #998: named profiles are selectable with --profile and LRH_PROFILE on lrh meta and lrh serve."
owner: "anthony"
contributors:
- "anthony"
assigned_agents: []
parent_id: "WS-LRH-PROFILES"
related_focus: []
related_roadmap: []
related_workstreams:
- "WS-LRH-PROFILES"
related_design:
- "project/design/proposals/proposed/lrh-profiles/00_proposal.md"
depends_on:
- "WI-LRH-PROFILES-RESOLVER"
blocked_by: []
expected_actions:
- "create_file"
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
- "With no profile selected, resolution, meta init, serve and assist templates behave as they do today."
- "lrh meta init --profile X creates a self-contained global profile, and lrh meta and lrh serve then use it."
- "A selected profile replaces only the global tier and never falls back to the default profile's config or state, even when the profile does not exist yet."
- "lrh meta where shows the selected profile and whether it is in use."
- "A bad profile name or directory is reported as an error by lrh meta and lrh serve, not as a traceback."
- "Tests, format, lint and lrh validate pass."
required_evidence:
- "test_output"
- "lrh_validate"
artifacts_expected:
- "src/lrh/meta/workspace.py"
- "src/lrh/meta/profiles.py"
- "src/lrh/cli/main.py"
- "src/lrh/serve.py"
- "src/lrh/assist/template_resolver.py"
- "src/lrh/assist/request_cli.py"
- "src/lrh/dev/release_smoke.py"
- "src/lrh/meta/paths.py"
- "tests/meta_tests/profiles_test.py"
---

# Select LRH profiles with --profile and LRH_PROFILE

## Summary

Make named profiles usable from the command line: select one with `--profile`
on `lrh meta` and `lrh serve`, or with `LRH_PROFILE`.

## Problem / Context

`lrh.meta.profiles` (WI-LRH-PROFILES-RESOLVER) decides where a named profile's
files live, but nothing calls it. This item connects it, following
PROP-LRH-PROFILES Decisions 1, 3, 4 and 7: a profile replaces only the global
(XDG) tier of `resolve_meta_workspace`, `--profile` exists only on `lrh meta`
and `lrh serve`, profiles are `global` mode, and assist templates are
per-profile.

Two traps shape the requirements:

- With `--mode global` and no config file, resolution falls back to built-in
  defaults, which would use the default profile's state for a missing profile.
- `init_hybrid_workspace` writes the global `config.toml`, so a hybrid init
  with a profile selected could overwrite the default profile's config.

The proposal does not settle how a profile interacts with other selectors. The
owner decided:

- `--profile` with `--config`, `--workspace`, or `--mode local` or `hybrid` is an
  error. An ambient `LRH_PROFILE` gives way to those flags instead.
- `LRH_CONFIG`, `LRH_WORKSPACE`, and a repository's own `.lrh/config.toml` still
  win over `--profile`, and a warning says the profile is not in use.
- An `LRH_CONFIG` that names the selected profile's own `config.toml` is that
  profile, not an override.

Decided by the owner when this item was executed (2026-12-22):

- `meta init` rejects `--mode local` or `hybrid` and a workspace root argument
  under an ambient `LRH_PROFILE` too; Required Change 3 wins there.
- `default` or an empty name selects no profile.
- `--profile` with `--mode global` uses the profile.
- A bad `LRH_PROFILE` is also a clean error in `lrh request` commands.
- `serve` fails at startup on a bad profile; the not-in-use warning goes to
  stderr.

### Duplication search

- In-repo: no existing wiring or work item. The resolver has no caller.
- Sibling repos: none identified. External libraries: none needed.
- Recommendation: proceed.

### Demand search

- Work items: none found. Proposals: PROP-LRH-PROFILES, implementation plan
  item 3. Backlog: no matching entry.
- Recommendation: no action.

## Scope

- Profile selection in Meta resolution, `lrh meta`, `lrh serve` and assist
  templates, help text, release-smoke sanitising, and two resolver fixes.

## Required Changes

1. Have `resolve_meta_workspace` take the profile from an explicit option or
   `LRH_PROFILE`, and apply the owner decisions above. A named profile's config
   is read from its directory and its paths go through
   `profile_workspace_paths`, including when `LRH_CONFIG` names that config (the
   LRH Console sets both).
2. Make a selected profile with no config file an error that suggests
   `lrh meta init --profile <name>`, including with `--mode global`.
3. Have `lrh meta init` create a named profile with relative paths and an
   explicit `global` mode. `meta init --mode` defaults to `hybrid`, so with a
   profile selected an omitted mode means `global`. Reject an explicit `local`
   or `hybrid` mode, and a workspace root argument, whether the profile came
   from the flag or the environment.
4. Add `--profile` to `lrh meta` and `lrh serve`, and report it in
   `lrh meta where`. Carry it to every workspace resolution `serve` makes,
   including where `ServeConfig` is rebuilt field by field, and accept it with
   `--desktop-protocol`.
5. Report `MetaProfileError` as a clean error in the `lrh meta` handlers and in
   `serve`, which do not catch it today.
6. Resolve assist templates from the profile's `templates/` directory when
   `LRH_PROFILE` selects one.
7. Update the help text in `src/lrh/cli/main.py`, and have release smoke clear
   `LRH_PROFILE`.
8. Fix two findings carried from PR #945: raise `MetaProfileError` when the
   profile directory's symlink check fails with an OS error, without re-wrapping
   the existing symlink message, and make the loop test assert the
   profiles-directory message so it proves that check.

## Non-Goals

- No LRH Console changes, user documentation, copy or save commands, or
  `hybrid` or `local` profiles.

## Acceptance Criteria

- Behavior without a profile is unchanged.
- A profile can be created and then used by `lrh meta` and `lrh serve`.
- A selected profile never falls back to the default profile's data.
- `lrh meta where` shows the profile and whether it is in use.
- A bad profile is reported as an error, not a traceback.
- All checks pass.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

## Risk Notes

- `profiles.py` imports `lrh.meta.workspace` and the template resolver. Having
  either import `profiles` back creates a cycle, so shared helpers may need to
  move to a smaller module.
- `resolve_meta_workspace` is called only by `lrh meta` and `lrh serve`, so
  elsewhere `LRH_PROFILE` affects only assist templates.

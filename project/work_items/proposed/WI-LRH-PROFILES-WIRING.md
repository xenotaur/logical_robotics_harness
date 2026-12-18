---
id: "WI-LRH-PROFILES-WIRING"
title: "Select LRH profiles with --profile and LRH_PROFILE"
type: "deliverable"
status: "proposed"
blocked: false
blocked_reason: null
resolution: null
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
- "src/lrh/dev/release_smoke.py"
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

Two behaviors the proposal does not settle were decided by the owner when this
item was drafted:

- `--profile` together with `--config` or `--workspace` is an error. An ambient
  `LRH_PROFILE` gives way to those flags instead.
- Inside a repository with its own `.lrh/config.toml`, the local config still
  wins over `--profile`, and a warning says the profile is not in use.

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
   `LRH_PROFILE`. A named profile's config is read from its directory and its
   paths go through `profile_workspace_paths`.
2. Make a selected profile with no config file an error that suggests
   `lrh meta init --profile <name>`, including with `--mode global`.
3. Have `lrh meta init` create a named profile with relative paths and an
   explicit `global` mode, and reject `local` and `hybrid` when a profile is
   selected by flag or environment.
4. Add `--profile` to `lrh meta` and `lrh serve`, pass it to every workspace
   resolution `serve` makes, report it in `lrh meta where`, and apply the two
   owner decisions above.
5. Resolve assist templates from the profile's `templates/` directory when
   `LRH_PROFILE` selects one.
6. Update the help text in `src/lrh/cli/main.py`, and have release smoke clear
   `LRH_PROFILE`.
7. Fix two findings carried from PR #945: move the profile directory's symlink
   check inside the block that raises `MetaProfileError`, and make the loop
   test assert the profiles-directory message so it proves that check.

## Non-Goals

- No LRH Console changes, user documentation, copy or save commands, or
  `hybrid` or `local` profiles.

## Acceptance Criteria

- Behavior without a profile is unchanged.
- A profile can be created and then used by `lrh meta` and `lrh serve`.
- A selected profile never falls back to the default profile's data.
- `lrh meta where` shows the profile and whether it is in use.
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
- `resolve_meta_workspace` has many callers, so `LRH_PROFILE` affects commands
  beyond `meta` and `serve`. That is intended for the global tier.

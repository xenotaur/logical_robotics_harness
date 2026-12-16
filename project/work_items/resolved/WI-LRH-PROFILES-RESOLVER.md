---
id: "WI-LRH-PROFILES-RESOLVER"
title: "Add the lrh.meta.profiles resolver for named profile paths"
type: "deliverable"
status: "resolved"
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #945: lrh.meta.profiles resolves named profile paths; no caller yet.'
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
depends_on: []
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
- "resolve_profile with no name or \"default\" returns today's config, state, cache and templates paths unchanged."
- "A named profile resolves to one directory under <config home>/lrh/profiles/<name>/; a relative XDG_CONFIG_HOME is ignored for it."
- "Names that do not fully match [a-z0-9][a-z0-9_-]{0,31} are rejected."
- "A profile config's missing path keys get profile-scoped defaults, and any path resolving outside the profile directory is rejected, including through a symlink."
- "A shared JSON fixture of names, environments and expected paths is checked by the Python tests; format, lint, tests and lrh validate pass."
required_evidence:
- "test_output"
- "lrh_validate"
artifacts_expected:
- "src/lrh/meta/profiles.py"
- "tests/meta_tests/profiles_test.py"
- "tests/fixtures/meta/profile_layout.json"
---

# Add the lrh.meta.profiles resolver

## Summary

Add the one module that decides where an LRH profile's files live. Nothing
calls it yet, so no existing behavior changes.

## Problem / Context

The XDG helpers in `src/lrh/meta/workspace.py` (`_xdg_config_path`,
`_xdg_state_path`, `_xdg_cache_path`) locate only one global setup. Named
profiles (PROP-LRH-PROFILES, Decision 3) need their own paths. A missing path
key in a profile's `config.toml` must not fall back to the shared state root,
which is what `_build_global_workspace` does for a global config today.

The profiles root is `$XDG_CONFIG_HOME/lrh/profiles`, by default
`~/.config/lrh/profiles` (owner decision, 2026-12-13).

### Duplication search

- In-repo: no existing profile resolver or work item. "Profile" also names
  bootstrap, chain-defaults and assistant profiles, which are unrelated.
- Sibling repos: none identified. External libraries: none needed.
- Recommendation: proceed.

### Demand search

- Work items: none found. Proposals: PROP-LRH-PROFILES, implementation plan
  item 2. Backlog: no matching entry.
- Recommendation: no action.

## Scope

- A resolver for profile paths, the workspace-path defaults and containment
  check for a named profile, the layout description, and tests.

## Required Changes

1. Add `src/lrh/meta/profiles.py` with `resolve_profile(name, environ)`,
   returning the profile's config path and its state, cache and templates
   directories. `default`, an empty name and no name return the paths used
   today.
2. Add a function that turns a named profile's parsed `config.toml` into the
   five workspace paths (`config_dir`, `catalog_root`, `projects_dir`,
   `state_dir`, `cache_dir`), resolving relative values against the profile
   directory, filling profile-scoped defaults, and rejecting any path that
   resolves outside the profile directory.
3. Describe the layout in the module docstring as a language-neutral contract,
   and add `tests/fixtures/meta/profile_layout.json`, which the Console's
   Rust tests will read in the Console stage.
4. Add unit tests, including invalid names (path separators, upper case, a
   trailing newline), a relative `XDG_CONFIG_HOME`, and a symlink escape.

## Non-Goals

- No wiring into `resolve_meta_workspace`, `meta init`, `serve`, assist
  templates, help text or release smoke (the next work item).
- No `--profile` flag, no `LRH_PROFILE`, no Console changes, and no copy, save
  or load commands.
- No change to how `default` treats relative XDG values.

## Acceptance Criteria

- `default` resolves to today's paths.
- A named profile resolves under `<config home>/lrh/profiles/<name>/`, ignoring
  a relative `XDG_CONFIG_HOME`.
- Invalid names are rejected.
- Missing path keys get profile-scoped defaults, and escapes are rejected.
- The shared fixture is checked by the Python tests, and all checks pass.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

## Risk Notes

- The module has no caller until the next work item, so its interface may need
  adjusting then.
- With a relative `XDG_CONFIG_HOME`, `default` and named profiles would use
  different roots. That is deliberate, to leave `default` unchanged.

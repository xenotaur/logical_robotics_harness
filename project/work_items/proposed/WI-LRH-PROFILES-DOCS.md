---
id: "WI-LRH-PROFILES-DOCS"
title: "Document LRH profiles"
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
- "WI-LRH-PROFILES-WIRING"
- "WI-LRH-CONSOLE-PROFILES"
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
- "Every documented command and flag matches the real --help output and behavior."
- "The how-to's CLI steps work with a temporary XDG_CONFIG_HOME, and its Console steps are checked on the owner's Mac."
- "All four meanings of profile are distinguished."
- "Console statements match what the implementation and macOS spike showed."
required_evidence:
- "test_output"
- "lrh_validate"
- "manual_macos_check"
artifacts_expected:
- "docs/how-to/use-lrh-profiles.md"
- "docs/how-to/README.md"
- "docs/how-to/lrh-console-local-dogfood.md"
- "docs/reference/cli/meta.md"
- "docs/reference/cli/serve.md"
- "docs/reference/cli/request.md"
- "docs/explanations/workspace-and-meta-model.md"
---

# Document LRH profiles

## Summary

A user can learn what an LRH profile is, create and select one, and tell it
apart from LRH's other meanings of "profile".

## Problem / Context

`lrh meta` and `lrh serve` accept `--profile` and `LRH_PROFILE`, but no page
under `docs/` mentions either. `LRH_PROFILE` also changes where `lrh request`
reads user template overrides: a named profile uses its own `templates/`
directory, so the default profile's overrides no longer apply. This is item 5
of PROP-LRH-PROFILES' implementation plan.

One item covers both the CLI and LRH Console, decided by the owner when it was
written (2026-12-31), so it waits for WI-LRH-CONSOLE-PROFILES.

### Duplication search

- In-repo: no existing documentation, work item or open pull request for this.
- Sibling repos: none identified. External libraries: none needed.
- Recommendation: proceed.

### Demand search

- Work items: none found. Proposals: PROP-LRH-PROFILES, implementation plan
  item 5.
- Recommendation: no action.

## Scope

- Documentation only, for the `default` profile and named `global` profiles.

## Required Changes

1. Add `docs/how-to/use-lrh-profiles.md`, linked from the how-to index:
   creating and selecting a profile, where its files live, naming rules, running
   two Console profiles, and copying a profile by copying its directory.
2. Add `--profile` and `LRH_PROFILE` to `docs/reference/cli/meta.md` and
   `docs/reference/cli/serve.md`. In `docs/reference/cli/request.md` and the
   how-to, say that `LRH_PROFILE` selects the profile's `templates/` directory
   for user overrides, replacing the default profile's.
3. Say in `docs/explanations/workspace-and-meta-model.md` that a profile
   replaces only the global step of workspace resolution.
4. Add `--profile` and `LRH_CONSOLE_PROFILE` to
   `docs/how-to/lrh-console-local-dogfood.md`.
5. In a short section, separate these profiles from the `lrh project init
   --profile` bootstrap profiles, the chain-defaults profile and assistant
   profiles.
6. State the limits plainly: what macOS cannot separate (from the spike
   results), that an app opened from the Dock does not see the shell's
   `XDG_CONFIG_HOME`, and that `default` is unchanged.

## Non-Goals

- No code changes and no new commands, such as list or create.
- No documentation of `hybrid` or `local` profiles, which do not exist.

## Acceptance Criteria

- Every documented command and flag matches the real `--help` output and
  behavior.
- The how-to's CLI steps work with a temporary `XDG_CONFIG_HOME`, and its
  Console steps are checked on the owner's Mac.
- All four meanings of "profile" are distinguished.
- Console statements match what the implementation and macOS spike showed.

## Validation

- `lrh validate`
- `scripts/test`
- Run the how-to's CLI commands against a temporary `XDG_CONFIG_HOME`
- Owner check of the Console steps on macOS. A temporary `XDG_CONFIG_HOME`
  does not isolate them, since app settings do not live under it.

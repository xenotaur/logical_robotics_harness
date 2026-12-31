---
id: "WI-LRH-CONSOLE-PROFILES"
title: "Run LRH Console under a named profile"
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
- "With no profile selected, LRH Console behaves as it does today, except that it removes an inherited LRH_PROFILE from the backend."
- "Two profiles run side by side with separate app settings and Meta data."
- "A named profile never reads or writes the default profile's settings or Meta data, nor its web data where macOS can separate it (14 and later)."
- "A bad or missing profile gives a clear message."
- "The macOS spike results are recorded, including any isolation limit."
- "Tests, desktop tests, format, lint and lrh validate pass."
required_evidence:
- "test_output"
- "lrh_validate"
- "manual_macos_check"
artifacts_expected:
- "apps/desktop/src-tauri/src/shell.rs"
- "apps/desktop/src-tauri/src/settings.rs"
- "apps/desktop/src-tauri/src/supervisor.rs"
- "apps/desktop/src-tauri/src/lib.rs"
- "apps/desktop/ui/status.js"
- "src/lrh/serve.py"
- "src/lrh/desktop_protocol.py"
- "docs/reference/desktop-server-protocol.md"
- "project/evidence/"
---

# Run LRH Console under a named profile

## Summary

`--profile X` or `LRH_CONSOLE_PROFILE=X` starts LRH Console with its own
settings and its own Meta data, alongside the default one.

## Problem / Context

`lrh meta` and `lrh serve` accept a named profile
(WI-LRH-PROFILES-WIRING), but LRH Console does not: it reads one settings file
from `app_config_dir()` and starts its backend without a profile. This is item 4
of PROP-LRH-PROFILES' implementation plan (Decisions 3 and 5).

The Console picks its settings file in Rust before it starts the Python
backend, so it cannot call `lrh.meta.profiles`. The layout is a shared
contract instead, checked by `tests/fixtures/meta/profile_layout.json`.

Decided by the owner when this item was written (2026-12-22):

- The macOS spike is the first step of this item. If it shows that web stores
  are not isolated, stop and ask.
- A profile with no Meta config is an error that shows
  `lrh meta init --profile <name>`. The Console does not create it.
- With the `LRH_CONSOLE_*` developer variables set, they choose the program and
  workspace, and the profile still chooses settings and Meta data.

### Duplication search

- In-repo: no existing work item, open pull request or Console code for
  profiles.
- Sibling repos: none identified. External libraries: none needed.
- Recommendation: proceed.

### Demand search

- Work items: none found. Proposals: PROP-LRH-PROFILES, implementation plan
  item 4. Backlog: "LRH Console: revisit Save-in-override once profiles land"
  becomes actionable after this item; it stays a separate item.
- Recommendation: no action.

## Scope

- A short macOS spike, then profile selection, per-profile app files, backend
  environment, window identity and web store in LRH Console, and one new
  desktop-protocol failure code.

## Required Changes

1. Run a manual macOS spike and record it under `project/evidence/`: whether
   `open -n -a "LRH Console" --args --profile X` starts a second copy, whether a
   separate `data_store_identifier` isolates web data, and what happens before
   macOS 14 (the app supports 11).
2. Select the profile from `--profile` or `LRH_CONSOLE_PROFILE`; the flag wins.
   Empty or `default` means no profile. A bad name shows a message on the
   status page, starts no backend and reads or writes no settings files; it
   never falls back to the default. A message only on stderr is not enough,
   since an app started with `open` shows none.
3. Add a Rust path function for name validation, the app config path and the
   profile's `LRH_CONFIG` path. Test names and `LRH_CONFIG` against
   `tests/fixtures/meta/profile_layout.json`, and the app config path, which
   the fixture does not have, with a Rust unit test.
4. Keep a named profile's settings, window position and zoom under
   `app_config_dir()/profiles/<name>/`. The default keeps today's locations.
5. Start a named profile's backend with `LRH_PROFILE` and `LRH_CONFIG`. For the
   default profile, remove an inherited `LRH_PROFILE`, which needs a way for the
   supervisor to remove a variable. Apply this to every place that builds a
   launch: startup, the developer override and Save.
6. Show the profile name in the window and Settings titles.
7. Give each named profile a `data_store_identifier` derived from its name,
   where the spike shows it works.
8. Report a bad or missing Meta profile from the desktop protocol as
   `profile_unavailable` rather than `bind_failed`, and update the protocol
   reference. Explain the code in `apps/desktop/ui/status.js`: show
   `lrh meta init --profile <name>` with that literal placeholder, say the
   profile name is in the window title, and point to Server Details. The
   status page receives only a code, so it cannot show the name itself.

## Non-Goals

- No profile picker, create or list commands, copying of settings between
  profiles, or user documentation (the next item).
- No change to how Save behaves under the developer override.

## Acceptance Criteria

- With no profile, the app behaves as it does today, except that it removes an
  inherited `LRH_PROFILE` from the backend.
- Two profiles run side by side with separate settings and Meta data.
- A named profile never reads or writes the default profile's settings or
  Meta data, nor its web data where macOS can separate it (14 and later).
- A bad or missing profile gives a clear message.
- The spike results are recorded, including any isolation limit.
- All checks pass.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `scripts/test --desktop`
- `lrh validate`
- Owner check on macOS, using a branch build the implementer bundles and launches

## Risk Notes

- An app opened from the Dock does not see the shell's `XDG_CONFIG_HOME`, so the
  app and a terminal could look in different profile directories if it is set.
- The spike needs the owner's Mac, so the item cannot finish unattended.

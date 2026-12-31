---
id: "WS-LRH-PROFILES"
kind: "planning_node"
title: "LRH Profiles"
status: "proposed"
stage: "planned"
origin: "design_review"
parent_id: null
children: []
summary: "Implement named, isolated LRH profiles (Meta config/state/cache and LRH Console config) shared by the lrh CLI and LRH Console, per PROP-LRH-PROFILES."
related_focus: []
related_roadmap: []
related_design:
- "project/design/proposals/proposed/lrh-profiles/00_proposal.md"
work_items:
- "WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD"
- "WI-LRH-PROFILES-RESOLVER"
- "WI-LRH-PROFILES-WIRING"
- "WI-LRH-CONSOLE-PROFILES"
- "WI-LRH-PROFILES-DOCS"
execution_records: []
evidence: []
exit_criteria:
- "PROP-LRH-PROFILES is reviewed and merged (as proposed), with its remaining open questions (spike results) resolved or recorded as evidence."
- "Under an LRH_CONSOLE_* override, Settings shows the saved configuration and warns before a Save, with tests (WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD)."
- "A profile resolver is used by resolve_meta_workspace, meta init, serve, and the assist template resolver, and the default profile resolves to today's paths unchanged."
- "LRH Console runs two profiles side by side with isolated app config and Meta, with webview-store isolation and the second-profile launch verified on macOS, or the limit recorded as evidence."
- "Docs explain profiles and disambiguate them from bootstrap, chain-defaults, and assistant profiles."
---

# LRH Profiles

## Purpose

Coordinate delivery of PROP-LRH-PROFILES: Chrome-style named profiles that give
a user several isolated LRH setups, and give developers a fresh profile with a
new Meta directory for testing a new installation. It spans the `lrh` CLI
resolver and the LRH Console app, so the work needs sequencing across both.

Related, not design inputs: the active workstream WS-LRH-CONSOLE-LOCAL-DOGFOOD
(owner of the Console settings work this builds on) and the how-to
`docs/how-to/lrh-console-local-dogfood.md` (the Console setup guide this
changes).

## Scope

- Make Console Settings non-destructive under an env override (show the saved values and warn), independently and first.
- A shared `lrh.meta.profiles` resolver, wired into Meta resolution, `meta init`,
  `serve`, and assist templates; `default` stays today's layout. Non-default
  profiles are self-contained, relocatable directories, global mode only.
- Console per-profile app config, child environment, window title, webview
  store, and second-profile launch.
- User documentation and naming disambiguation.

## Prior Art Check

### Duplication search
- In-repo: No existing implementation found. Related: PROP-LRH-PROFILES,
  WS-LRH-CONSOLE-LOCAL-DOGFOOD (owns the Console settings work this builds on).
- Sibling repos: None identified.
- External libraries: None identified.
- Recommendation: Proceed

### Demand search
- Work items: None found.
- Proposals: PROP-LRH-PROFILES is the governing proposal (PR #814, not yet merged).
- Backlog: No matching entries.
- Recommendation: No action

## Work Items

All five items below have work items; `WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD`,
`WI-LRH-PROFILES-RESOLVER` and `WI-LRH-PROFILES-WIRING` are resolved. The stage is `planned`
because they all exist (see PROP-LRH-PROFILES, "Decisions Recorded").
In proposed order:

1. **WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD** — make Settings non-destructive under an override (standalone; ships first).
2. **WI-LRH-PROFILES-RESOLVER**: the `lrh.meta.profiles` resolver plus tests.
3. **WI-LRH-PROFILES-WIRING**: wire the resolver into Meta resolution, `meta init`, `serve`, assist templates,
   help text, and release-smoke sanitising.
4. **WI-LRH-CONSOLE-PROFILES**: a short macOS spike (webview-store isolation, `open -n`), then
   per-profile app config dir, child `LRH_PROFILE` and `LRH_CONFIG`,
   window title, webview `data_store_identifier`, second-profile launch.
5. **WI-LRH-PROFILES-DOCS**: how-to and naming disambiguation.

## Exit Criteria

- PROP-LRH-PROFILES is reviewed and merged (as proposed), with its remaining
  open questions (spike results) resolved or recorded as evidence.
- Under an `LRH_CONSOLE_*` override, Settings shows the saved configuration and
  warns before a Save, with tests (`WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD`).
- The resolver is used by `resolve_meta_workspace`, `meta init`, `serve`, and the
  assist template resolver; `default` resolves to today's paths unchanged.
- Two Console profiles run side by side with isolated app config and Meta;
  webview-store isolation and `open -n` launch are verified on macOS, or the
  limit is recorded as evidence.
- Docs explain profiles and disambiguate the other "profile" meanings.

## Non-Goals

- Does not change bootstrap, chain-defaults, or assistant "profile" behavior.
- Does not add a persisted active profile, in-app profile picker, or
  `lrh profile list/create/use` in v1.
- Does not migrate existing configuration, add `--from`/save/load commands, or
  support `hybrid`/`local` profile modes in v1 (the latter is a backlog item).
- Does not move work out of WS-LRH-CONSOLE-LOCAL-DOGFOOD; the two are related, not nested.

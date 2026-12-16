---
id: "WS-LRH-CONSOLE-LOCAL-DOGFOOD"
kind: "planning_node"
title: "LRH Console Local Dogfood"
status: "active"
stage: "executing"
origin: "design_review"
parent_id: null
children: []
summary: "Make Serve, Meta, and dependency planning useful from a local app through evidence-gated dogfood increments."
related_focus: []
related_roadmap: []
related_design:
- "project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md"
- "project/design/execution_framework_mvp.md"
work_items:
- "WI-LRH-CONSOLE-DESKTOP-PROTOCOL"
- "WI-LRH-CONSOLE-DESKTOP-L0"
- "WI-LRH-CONSOLE-DESKTOP-SUPERVISOR"
- "WI-LRH-CONSOLE-DESKTOP-SHELL"
- "WI-LRH-CONSOLE-DESKTOP-SETTINGS"
- "WI-LRH-CONSOLE-DESKTOP-DOGFOOD"
- "WI-SERVE-QUIET-CLIENT-DISCONNECT"
- "WI-LRH-CONSOLE-DESKTOP-SHELL-POLISH"
- "WI-LRH-CONSOLE-DESKTOP-SETTINGS-POLISH"
- "WI-LRH-CONSOLE-TOKENS"
- "WI-LRH-CONSOLE-THEME"
- "WI-LRH-CONSOLE-FRAME"
- "WI-LRH-CONSOLE-MAP-SNAPSHOT"
- "WI-LRH-CONSOLE-MAP-STATIC"
- "WI-LRH-CONSOLE-INTERACTIVE"
- "WI-LRH-CONSOLE-STATUSBOARD"
- "WI-LRH-CONSOLE-PAGE-SPEED"
- "WI-LRH-CONSOLE-CACHE-WARMUP"
- "WI-LRH-CONSOLE-DESKTOP-LOADING-CUE"
- "WI-LRH-CONSOLE-DESKTOP-WINDOW-STATE"
- "WI-LRH-CONSOLE-L1-DOGFOOD"
- "WI-LRH-CONSOLE-MAP-OUTLINE-LAYOUT"
- "WI-LRH-CONSOLE-STATUS-SHAPES"
- "WI-LRH-PROJECT-UPDATE-SKILL"
- "WI-SERVE-PROJECT-SCOPED-WORK-ITEM-ROUTES"
- "WI-LRH-CONSOLE-WORK-ITEM-BROWSER"
- "WI-LRH-CONSOLE-READINESS-VOCABULARY"
- "WI-LRH-CONSOLE-MAP-FILTER-COLLAPSE"
- "WI-LRH-CONSOLE-DESKTOP-BACK-NAV"
- "WI-LRH-CONSOLE-MAP-PLANNING-CONTEXT"
- "WI-LRH-CONSOLE-RUN-PACKET-READINESS"
- "WI-LRH-CONSOLE-MAP-EDGE-READABILITY"
- "WI-LRH-CONSOLE-DESKTOP-ZOOM"
- "WI-LRH-CONSOLE-DESKTOP-RESTART-SHORTCUT"
- "WI-LRH-CONSOLE-RESTART-REQUEST-TOKEN"
- "WI-SERVE-PROJECT-DIR-MISSING-PAGE"
- "WI-LRH-CONSOLE-COPY-PROMPT-BUTTON"
- "WI-LRH-CONSOLE-INVALID-PROJECT-STILL-LOADS"
- "WI-SERVE-PROJECT-PATH-ERRORS-FRAMED"
execution_records:
- "2026_09_24_21_02_46_LRH_CONSOLE_LOCAL_DOGFOOD"
- "2026_09_24_21_02_46_WS_LRH_CONSOLE_LOCAL_DOGFOOD"
- "2026_09_24_21_02_47_WI_LRH_CONSOLE_DESKTOP_PROTOCOL"
- "2026_09_24_21_02_47_WI_LRH_CONSOLE_DESKTOP_L0"
- "2026_10_04_15_06_24_ACTIVATE_WS_LRH_CONSOLE_LOCAL_DOGFOOD"
evidence: []
exit_criteria:
- "Local L0-L4 slices have reviewed implementation/evidence, or an explicit reviewed scope revision records deferral."
- "LRH and LCATS dependency planning works in app and Chrome with source-traceable blockers, uncertainty, and structural\
  \ parallelism."
- "Owned-process lifecycle, recovery, capability isolation, and CLI coexistence are validated on every claimed platform."
- "Daily multi-project use, local packaging, and bounded handoff meet their recorded evidence gates."
- "Closeout reconciles work-item state, workstream scope, and the next remote decision without treating planning\
  \ capture as runtime completion."
---

# LRH Console local dogfood

## Purpose

Make Serve, Meta, and dependency planning convenient in ordinary coding and
browser work. Coordinate the local desktop lifecycle, shared graph semantics,
daily workspace use, packaging, and bounded handoff as a sequence of useful
prototypes. The first meaningful product outcome is L0 + L1: open from the Dock,
select LRH or LCATS, and answer a real dependency question without starting a
terminal server.

This is an active planning node. `stage: executing` records that L0 execution
is under way: the protocol, toolchain, supervisor, shell, and settings leaves
have resolved, and `WI-LRH-CONSOLE-DESKTOP-DOGFOOD` remains. Activation does not
reprioritize current focus. (It was activated on 2026-10-04. Until then it had
stayed `proposed`/`planned`, although its leaves had been executing since
PR #750.) Later leaves are added when preceding dogfood gates
have produced evidence. It is a top-level console workstream related to the
existing execution framework, without changing that workstream's ownership.

## Scope

- L0: explicit Python server protocol and Tauri app with one default content
  window, native lifecycle menus, on-demand Settings/Details, and Chrome handoff.
- L1: typed shared dependency map, workstream/conceptual lanes, explicit phase
  rows, accessible interactions, and honest readiness/parallelism semantics.
- L2–L3: daily multi-project Meta navigation and self-contained desktop packaging,
  with Mac first and platform-specific Linux/Windows validation later.
- L4: reuse prompt/packet previews for bounded coding-app handoff and evidence
  return, preserving existing execution/approval authority.

## Prior Art Check

### Duplication search

- In-repo: reuse `src/lrh/serve.py`, `src/lrh/core_state.py`, typed control models,
  planning relationships, and the existing execution-framework workbench. No
  complete Tauri supervisor or dependency-map renderer found in tracked source
  and planning searches at `8603b6514329ea242294da420aa448d2fc959fd1`.
- Sibling repos: LCATS is a consumer candidate, not inspected for this capture.
- External libraries: adopt Tauri and evaluate maintained graph rendering/layout
  components at L1 rather than building platform infrastructure.
- Open PR context: PR #719 concerns local-agent experiments, not this console
  lifecycle/map slice; coordinate later handoff work without duplicating runtime.
- Recommendation: proceed with a console workstream extending the current backend.

### Demand search

- Work items: `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS` is relevant to honest graph
  blocker display, but its policy change is not part of these first leaves.
- Proposals: related visual language, Serve triage, Meta triage, and activity-lane
  proposals are linked in the companion design; none is superseded here.
- Backlog: inconsistent blocked-field propagation at `project/design/backlog.md:641`
  must be assessed when implementing the graph projection.
- Recommendation: preserve these as related demands. This planning package does
  not close existing requests or claim their implementation is complete.

## Work Items

1. **WI-LRH-CONSOLE-DESKTOP-PROTOCOL** — implement and document a versioned
   machine startup/shutdown contract around the existing service, including
   loopback port discovery, workspace identity, bounded lifecycle, and parent loss.
2. **WI-LRH-CONSOLE-DESKTOP-L0**: set up the isolated Rust/Tauri toolchain,
   the `--desktop` script modes, desktop CI, and a minimal Tauri app. It
   depends on the protocol work item.
3. **WI-LRH-CONSOLE-DESKTOP-SUPERVISOR**: the Rust supervisor that owns one
   `lrh serve --desktop-protocol` backend under that contract, with
   integration tests against a real child.
4. **WI-LRH-CONSOLE-DESKTOP-SHELL**: the Tauri shell, with a default content
   window, native lifecycle menus wired to the supervisor, and navigation and
   capability boundaries.
5. **WI-LRH-CONSOLE-DESKTOP-SETTINGS**: private configuration, one on-demand
   Settings/Details window, recovery pages, browser handoff, and the dogfood
   how-to.
6. **WI-LRH-CONSOLE-DESKTOP-DOGFOOD**: five recorded macOS dogfood sessions
   and the L0 evidence record.

Items 2–6 were one L0 work item until 2026-09-29. It was split so that each
work item maps to one PR, and SHELL was split again at the
configuration/recovery boundary on 2026-09-30. The L0 decision gate below is
unchanged, and items 3–6 together satisfy it.

Only these leaves are created initially. L1's snapshot/view schema and
renderer, then L2–L4, will receive bounded items after the preceding evidence gates.
A partial L0 implementation cannot close this local dogfood workstream.

The four `execution_records` links above identify this package's AD_HOC planning
creation records under `project/executions/AD_HOC/`. They document creation of the
proposal, workstream, and leaves; they are not runtime implementation evidence.

## Sequence and decision gates

| Increment | Required evidence before advancing |
| --- | --- |
| L0 | Protocol failure tests and five terminal-free macOS sessions, including close/reopen, crash recovery, Stop/Restart/Quit, and browser handoff. |
| L1 | Three real planning questions across LRH and LCATS, traced to source; same semantics in Chrome and app; adverse graph fixtures and keyboard/table path. |
| L2 | Daily use across several projects; stable workspace/project identity, explicit stale state, and actionable errors. |
| L3 | Self-contained Mac operation through reboot and sleep/wake without shell setup; Linux/Windows distribution validated when added. |
| L4 | Several real prompt/packet handoff → coding → evidence/review cycles without inventing execution or completion state. |

R1 private snapshots, R2 private live hosting, R3 invited read-only access, R4 remote
commands, and native mobile are later candidate workstreams. The design keeps
those boundaries open but their delivery is not an exit criterion here.

## Exit Criteria

- L0–L4 local slices have reviewed implementation and evidence records, or an
  explicit reviewed scope revision documents any deferred slice.
- LRH and LCATS dependency planning is demonstrated from app and Chrome with
  source-traceable blockers and structural parallelism, including uncertainty.
- Process ownership, recovery, navigation/capability isolation, and CLI coexistence
  are validated on each platform claimed as supported.
- Local packaging and daily multi-project use meet their recorded gates; handoff
  preserves current execution policy and evidence semantics.
- Work-item states, workstream scope, and the next remote decision are reconciled
  in closeout; this creation PR alone does not satisfy any runtime exit criterion.

## Non-Goals

- Do not deploy or expose a remote server, implement mobile distribution, or
  deliver remote collaboration under this local workstream.
- Do not rewrite Python domain logic, build a scheduler, infer dates from graph
  placement, or change canonical blocker policy as a display shortcut.
- Do not activate autonomous execution, project mutation, merge, or publishing.
- Do not make the default UI a permanent server-management window.

## Relationship to Design

The governing proposal candidate is
`project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md`.
Its repository evidence, alternatives, semantic rules, and remote sequence are the
review basis. Existing execution authority remains with
`project/design/execution_framework_mvp.md`; current focus is unchanged.

## Open Questions

The first implementation item fixes the exact protocol and timeout/version rules.
L1 fixes view schema and graph components after inspecting real consumer data.
Platform signing and remote identity decisions are deferred to their delivery
stages. IDs, owner convention, and initial planning stage were inferred from the
approved discussion and repository conventions for this review package.

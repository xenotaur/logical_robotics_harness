---
id: WI-LRH-STEWARD-DASHBOARD-REFRESH
title: "Work dashboard refresh button: spike the local refresh path (Decision 8) and recommend one"
type: investigation
status: proposed
blocked: false
blocked_reason: null
resolution: null
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SESSION-STEWARD
related_design:
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
depends_on:
  - WI-LRH-STEWARD-SNAPSHOT-BUILD
  - WI-LRH-STEWARD-DASHBOARD-RENDER
blocked_by: []
expected_actions:
  - create_file
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "merge refresh code into src/lrh (prototypes stay in a scratch artifact; the button itself is a follow-up work item)"
  - "share or publish a prototype artifact beyond private"
  - "write to the live claude/triage store from a prototype"
  - "grant a page full disk or process access without the maintainer's yes"
acceptance:
  - "A spike report under project/design/proposals/proposed/lrh-work-dashboard/ compares at least: (a) a local MCP server the page reaches through the mcp capability, exposing named read tools; (b) the desktop capability with full access running lrh steward commands; for each, what it can refresh (evidence, scan, PR state, session list), its trust level, install steps, and whether it worked in a private prototype"
  - "The report answers whether the session list may be read from the desktop app's session metadata on disk, which Decision 8 currently keeps out, and what breaks if the app changes that format"
  - "The report recommends one option and drafts the Decision 7 and 8 amendments and the follow-up work item for the button; the maintainer's choice is recorded"
  - "lrh validate reports 0 errors"
---

## Summary

The maintainer asked for a refresh button on the work dashboard. The page is a
static render, and rebuilding it needs local commands, so a button needs a local
path. `PROP-LRH-WORK-DASHBOARD` Decision 8 already calls for a spike on that
path, listed as "later" in the workstream. This work item runs it and ends with
a recommendation, not shipped code.

## Problem / Context

- Decision 7 puts a page refresh button in Phase 3; Phase 2's refresh is one
  steward skill run (`/lrh-steward-digest`, step 7).
- Decision 8 prefers a local MCP server for least privilege over installing the
  page as a desktop app with full access, and keeps the session list out
  because reading the app's private session files is undocumented.
- The artifact runtime now documents a `desktop` capability (installed page,
  can run processes and read files) and an `mcp` capability.
- Today's live build read the session list through the app's session tool,
  which a page cannot call. The app also stores session metadata on disk under
  `~/Library/Application Support/Claude/claude-code-sessions/`.

Prior art: Decision 8 and the workstream's "live-refresh spike" entry; no
duplicate work item.

## Scope

Prototypes in a private scratch artifact and a scratch local server; a written
report and drafted amendments.

## Required Changes

1. Prototype option (a), a local MCP server exposing `steward_refresh` (runs
   evidence, scan, build and render against the existing session list).
2. Prototype option (b), the installed page with the `desktop` capability.
3. Test reading the session list from disk; note format stability risks.
4. Write the report and the drafted amendments and follow-up work item.

## Non-Goals

- Shipping the button or any `src/lrh` change.
- A scheduled refresh (still a non-goal).

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- lrh validate

## Risk Notes

- Full-access pages can run any command; the report must state the trust cost.
- The on-disk session format is undocumented and may change.

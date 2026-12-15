---
id: EV-LRH-CONSOLE-SESSION-LINK-CLICK
title: "LRH Console: a session link on the work item page opens that session"
type: manual_review
status: recorded
related_work_items:
  - WI-LRH-CONSOLE-SESSION-LINK-RENDER
related_focus: []
source:
  kind: manual_click_check
  operator: anthony
  command: "LRH Console branch build launched by the agent with LRH_CONSOLE_PYTHON=<python> apps/desktop/scripts/run launch --workspace <throwaway fixture project>; the owner clicked and reported the result in chat"
  captured_at: 2026-12-13
  base_commit: cb257c69
summary_result: pass
---

# Session link click check

Closes exit criterion 4 of `WS-LRH-SESSION-DEEP-LINKING` for the Claude route:
a link shown by the Console opens the session it names.

## Setup

- macOS 27.2. Bundle built with `apps/desktop/scripts/run bundle` from the
  implementation branch, with `src/` changes not yet committed.
- A throwaway project with one work item, one dependency-map view and two
  execution records: one with this session's `claude-app:` pointer and a pull
  request URL, one with an `antigravity-app:` pointer.
- Path clicked: project card, Dependency maps, Main, WI-A, Open full page,
  Execution records.

## Result

| Check | Result |
| --- | --- |
| Switch to another Claude session, return to the Console, click the `claude-app:` link | The Claude app opened the named session |
| `antigravity-app:` value (no route) | Plain text, no link |

The HTML was not inspected inside the Console window. The same fixture rendered
by `serve.render_project_work_item_page` from the same source tree showed the
`antigravity-app:` value as `<code>…</code>` with no anchor.

The pasted page text showed both records oldest first, with status, pull
request, commit and session on each.

## Not covered

- The Codex route was not clicked here. Its link is covered by unit tests, and
  the owner separately confirmed that opening a `codex://threads/<uuid>` link
  works.
- The pull request link and the "Last link handoff" label in Server Details
  were offered as optional checks and were not reported.
- A refused link was not clicked, as the work item directs.

## Found on the way

The first launch used a meta workspace folder with no `project/` directory.
`lrh serve` accepts such a folder; the Console's desktop protocol rejects it
(`workspace_not_lrh_project`), so no server started. The fixture was corrected.
This is existing behavior and not part of this change.

Work item pages are reachable from the Console only through a dependency map.

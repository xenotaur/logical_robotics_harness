---
id: EV-LRH-CONSOLE-SESSION-LINK-CLICK-CODEX
title: "LRH Console: a Codex session link opens that thread"
type: manual_review
status: recorded
related_work_items:
  - WI-LRH-CONSOLE-SESSION-LINK-RENDER
related_focus: []
source:
  kind: manual_click_check
  operator: anthony
  command: "LRH Console built from main and launched by the agent on a throwaway fixture project; the owner clicked and reported the result in chat"
  captured_at: 2026-12-14
  base_commit: 9a3a8ceb
summary_result: pass
---

# Codex session link click check

Covers the Codex half of exit criterion 4 of `WS-LRH-SESSION-DEEP-LINKING`,
which `EV-LRH-CONSOLE-SESSION-LINK-CLICK` left unclicked.

## Setup

- Bundle built with `apps/desktop/scripts/run bundle` from `main` at 9a3a8ceb.
- The fixture gained one execution record with
  `codex-app:01a032cd-cef2-73c0-9714-b61b36ae4513`.
- Before asking for the click, the running Console's server was confirmed to
  serve the `codex://threads/…` link.
- The app registered for the `codex:` scheme on this machine is `ChatGPT.app`.

## Result

The owner clicked the `codex-app:` link and reported that the thread
"LCATS: Visualization" appeared. Codex's local session index gives that name to
the thread id in the link, so the link opened the thread it named.

## Not covered

- The owner did not say whether a different thread was open before the click.
- A refused link was not clicked.

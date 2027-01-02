---
id: EV-LRH-CONSOLE-PROFILES-MACOS-SPIKE
title: "LRH Console profiles: second copy, web data isolation and older macOS"
type: manual_review
status: recorded
related_work_items:
  - WI-LRH-CONSOLE-PROFILES
related_focus: []
source:
  kind: agent_run_probe
  operator: claude_app
  command: "A temporary probe in a branch build (apps/desktop/scripts/run bundle), started with open -n -a <bundle> --args; the probe was removed before commit"
  captured_at: 2027-01-02
  base_commit: f78e18e8
summary_result: pass
---

# macOS spike for Console profiles

Required change 1 of `WI-LRH-CONSOLE-PROFILES`. macOS 27.3 (`sw_vers`).

## Setup

The probe started no server and read no settings. It opened one window on the
bundled status page with a `data_store_identifier` per profile name, logged
what `localStorage` held, and wrote the name there. For `default` it only read.

## Result

| Question | Observed |
| --- | --- |
| Does `open -n -a <bundle> --args` start a second copy with its own arguments? | Yes. Two processes ran at once. |
| Without `-n`, while a copy runs? | No second copy, and the new arguments are dropped. |
| Do separate identifiers keep web data apart? | Yes. Each name read back only its own value; the default store read none. |
| Where are the stores? | `~/Library/WebKit/io.github.xenotaur.lrh-console/WebsiteDataStore/<identifier>/` |

## Limits

- **Before macOS 14 profiles share web data.** This was not run: it follows
  from `wry` 0.57.0 (`src/wkwebview/mod.rs`), which uses the default store when
  the major version is below 14, without an error. The app supports 11.
- Only `localStorage` was probed. That cookies and other website data follow
  the same store is Apple's documented behavior of `WKWebsiteDataStore`.
- The probe never wrote to the default store, so it did not test that data
  already there is invisible to a named profile, beyond the stores being
  separate directories.

## End-to-end run of the implementation

A branch build under a throwaway profile, removed afterwards:

| Case | Observed |
| --- | --- |
| Named profile with no Meta config | No backend stayed running. |
| After `lrh meta init --profile` | Backend ran with `LRH_PROFILE` and `LRH_CONFIG` for that profile. |
| `--profile 'BAD!'` | No backend; no profile directory created. |
| Default settings and Meta config | Unchanged (same SHA-1 before and after). |

The windows' contents (status pages and titles) were not inspected in this run.

---
execution_id: 2027_01_02_08_57_19_WI_LRH_CONSOLE_PROFILES
prompt_id: PROMPT(WI-LRH-CONSOLE-PROFILES:WI_LRH_CONSOLE_PROFILES)[2027-01-02T08:26:06+00:00]
work_item: WI-LRH-CONSOLE-PROFILES
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1052
commit:
created_at: 2027-01-02T08:57:19+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-CONSOLE-PROFILES.md
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Implemented WI-LRH-CONSOLE-PROFILES: LRH Console runs under a named profile (PR #1052).

# Result

macOS spike first: a second copy starts with `open -n`, and separate data store identifiers keep web data apart on 27.3; before macOS 14 `wry` shares one store. Then profile selection, per-profile app files, backend environment, titles, data stores, the `profile_unavailable` protocol code and status page text. Demand search found no other entry than PROP-LRH-PROFILES item 4.

# Validation

`scripts/test` 3467 tests, 1 skipped (a later test-only Python edit re-ran its two modules); `scripts/test --desktop` 111 + 14 + 24 passed; Rust clippy, `scripts/lint`, format check and `lrh validate` (0 errors, 1 existing warning) clean; `scripts/version tools` ran.

# Follow-up

Owner macOS check of a branch build before merge. Then the docs work item, WI-LRH-PROFILES-DOCS.

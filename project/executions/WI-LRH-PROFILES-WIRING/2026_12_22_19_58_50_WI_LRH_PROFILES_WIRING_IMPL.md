---
execution_id: 2026_12_22_19_58_50_WI_LRH_PROFILES_WIRING_IMPL
prompt_id: PROMPT(WI-LRH-PROFILES-WIRING:WI_LRH_PROFILES_WIRING_IMPL)[2026-12-22T19:19:33+00:00]
work_item: WI-LRH-PROFILES-WIRING
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/998
commit: e1f2bd82edc0e9941d740cfac51fe8020cf4b1bb
created_at: 2026-12-22T19:58:50+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-PROFILES-WIRING.md
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Implemented WI-LRH-PROFILES-WIRING: `--profile` / `LRH_PROFILE` on `lrh meta` and `lrh serve`, `meta init --profile`, per-profile assist templates, and the two PR #945 findings.

# Result

Opened PR #998 from xenotaur/feat/wi-lrh-profiles-wiring-impl. Shared path helpers moved to `lrh.meta.paths` to break an import cycle.

# Validation

`scripts/format --check --diff` and `scripts/lint` clean; `scripts/test` 3283 tests OK; `lrh validate` 0 errors, 1 existing warning; hand runs of `meta init`, `meta where` and `serve` in a temporary home.

# Follow-up

The Console item should decide whether the desktop protocol needs its own failure code for a bad profile (it reports `bind_failed` today).

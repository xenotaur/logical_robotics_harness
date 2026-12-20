---
execution_id: 2026_12_16_04_31_42_WI_LRH_PROFILES_RESOLVER_IMPL
prompt_id: PROMPT(WI-LRH-PROFILES-RESOLVER:WI_LRH_PROFILES_RESOLVER_IMPL)[2026-12-15T19:50:37+00:00]
work_item: WI-LRH-PROFILES-RESOLVER
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/945
commit: 5bcc34d8fe83958051f126649456810aabd9bf24
created_at: 2026-12-16T04:31:42+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-PROFILES-RESOLVER.md
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Implemented WI-LRH-PROFILES-RESOLVER: the lrh.meta.profiles module that resolves where a named profile's files live.

# Result

Opened https://github.com/xenotaur/logical_robotics_harness/pull/945. Added src/lrh/meta/profiles.py, tests/meta_tests/profiles_test.py and tests/fixtures/meta/profile_layout.json; nothing calls the module yet. The fixture path moved from tests/meta_tests/fixtures to tests/fixtures/meta to follow the repo convention, approved by the owner during the run. Also applied the findings recorded at PR #924: default state and cache directories are <state root>/private/state and <cache root>/cache, named profiles take HOME from the given environ then the process home, the stale "profiles root" open question was removed from WS-LRH-PROFILES, and create_file was added to the work item's expected actions.

# Validation

scripts/format --check and scripts/lint pass; scripts/test 3002 tests OK; the new tests also pass on Python 3.14; lrh validate 0 errors, 1 warning on an unrelated resolved work item.

# Follow-up

/lrh-land the PR; then the wiring work item (--profile, LRH_PROFILE, meta init, serve, templates).

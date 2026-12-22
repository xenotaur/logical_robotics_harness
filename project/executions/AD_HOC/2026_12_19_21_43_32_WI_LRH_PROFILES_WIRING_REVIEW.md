---
execution_id: 2026_12_19_21_43_32_WI_LRH_PROFILES_WIRING_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_PROFILES_WIRING_REVIEW)[2026-12-19T21:43:29+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_22_04_56_WI_LRH_PROFILES_WIRING_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/972
commit: c566256d96c9d0412e3d18f63e86a0d855d40568
created_at: 2026-12-19T21:43:32+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/972
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Second review round on PR #972: fixed the cold self-review's findings in WI-LRH-PROFILES-WIRING before merge, at the owner's choice.

# Result

The owner chose to fix before merging. The work item now says: an omitted meta init --mode means global under a profile, and explicit local or hybrid modes and a workspace root argument are rejected; --profile with --config, --workspace or a local or hybrid mode is an error; LRH_CONFIG, LRH_WORKSPACE and a local config still win over --profile with a warning, except an LRH_CONFIG naming the profile's own config, which is treated as the profile; a bad profile is a clean error in the CLI and serve; serve carries the profile through ServeConfig rebuilds and accepts it with --desktop-protocol; the symlink-check fix must not re-wrap its own message. The false risk note about other callers was replaced.

# Validation

lrh validate 0 errors, 1 warning on an unrelated resolved work item; readiness prompt_ready yes; git grep confirms resolve_meta_workspace is called 8 times in cli/main.py and 5 in serve.py outside lrh.meta. No tests run: planning-only change.

# Follow-up

CI and a self-review of the new head, then the merge ask.

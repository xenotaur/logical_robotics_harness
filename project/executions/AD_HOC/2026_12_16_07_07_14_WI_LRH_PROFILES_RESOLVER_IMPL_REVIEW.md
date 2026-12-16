---
execution_id: 2026_12_16_07_07_14_WI_LRH_PROFILES_RESOLVER_IMPL_REVIEW
prompt_id: PROMPT(WI-LRH-PROFILES-RESOLVER:WI_LRH_PROFILES_RESOLVER_IMPL_REVIEW)[2026-12-16T07:01:46+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_16_04_31_42_WI_LRH_PROFILES_RESOLVER_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/945
commit: 5bcc34d8fe83958051f126649456810aabd9bf24
created_at: 2026-12-16T07:07:14+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/945
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Addressed the one Copilot review thread on PR #945, run inline from /lrh-land.

# Result

Fixed: a symlink loop in the config home or lrh/profiles raised a raw RuntimeError on Python 3.11 and returned unusable paths on 3.13. The profiles directory is now resolved through a helper that rejects any symlink left after resolution, ancestors included, and normalization failures become MetaProfileError. Reproduced on both versions before the fix; one test added.

# Validation

scripts/format --check and scripts/lint pass; scripts/test 3003 tests OK; the profile tests pass on 3.11 and 3.13.

# Follow-up

/lrh-confirm-fixes.

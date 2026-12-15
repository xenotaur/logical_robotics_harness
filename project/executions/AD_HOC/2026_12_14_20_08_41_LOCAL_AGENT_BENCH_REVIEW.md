---
execution_id: 2026_12_14_20_08_41_LOCAL_AGENT_BENCH_REVIEW
prompt_id: PROMPT(AD_HOC:LOCAL_AGENT_BENCH_REVIEW)[2026-12-14T20:08:24+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_19_56_33_LOCAL_AGENT_BENCH_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/837
commit: fa2652089dd76b65312f1b2e85835ce1e6b93d72
created_at: 2026-12-14T20:08:41+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/837
session_transcript: claude-app:e29882f8-2da8-4e83-a1d9-2f5c9a5618ea
---

# Summary

Third review-response round for PR #837, run inline from /lrh-land. It acts on the one finding from the second substitute self-review (record 2026_12_14_19_58_45_LOCAL_AGENT_BENCH_CONFIRM_SELFREVIEW). The owner chose to fix it before merge.

# Result

- Decision 2's Fetch Metadata rule was unscoped ("a request"). Read literally, it would reject page-shell navigations that arrive as `none` (a typed URL) or `same-site` (the `lrh serve` link from another loopback port), breaking Decision 6's browser link.
- The rule now applies to the API routes and `/auth/check` only. The page shell is explicitly exempt and holds no content.
- The step 2 test list now includes "page-shell navigations with `none` or `same-site` still load".

# Validation

- `scripts/format --check`: passed.
- `scripts/lint`: passed.
- `lrh validate`: 0 errors, 0 warnings. Only the proposal text changed.

# Follow-up

- Confirm-fixes, then the merge question.

---
execution_id: 2026_12_14_19_56_33_LOCAL_AGENT_BENCH_REVIEW
prompt_id: PROMPT(AD_HOC:LOCAL_AGENT_BENCH_REVIEW)[2026-12-13T18:19:39+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_13_18_16_29_LOCAL_AGENT_BENCH_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/837
commit: fa2652089dd76b65312f1b2e85835ce1e6b93d72
created_at: 2026-12-14T19:56:33+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/837
session_transcript: claude-app:e29882f8-2da8-4e83-a1d9-2f5c9a5618ea
---

# Summary

Second review-response round for PR #837, run inline from /lrh-land. It acts on findings from the PR-mode substitute self-review at 662d96a7 (record 2026_12_13_18_19_38_LOCAL_AGENT_BENCH_CONFIRM_SELFREVIEW), not on GitHub threads. Each finding was verified against origin/main; the owner approved all of them.

# Result

1. **PR body:** rewritten for header-based auth (no cookie).
2. **Citations:** serve.py updated to main — 405 handlers at 4356-4369, `_safe_capabilities` at 3149-3165, `DEFAULT_PORT` at line 40 — and `model.py` ModelRequest at 42-51.
3. **Work items:** WI-LRH-CONSOLE-WORK-ITEM-BROWSER (PR #851) and WI-LRH-CONSOLE-DEEPLINK-HANDOFF are marked resolved, with their paths moved to `resolved/`.
4. **Prompt header:** Decision 4 now states that the bench uses one versioned chat header for every turn, including the opening brief, because `brief_v2` puts its briefing rules and READINESS line before `{{CONTEXT}}`. It also states the consequence for the cache: none shared with CLI `brief` runs, while later turns reuse the session's own prefix.
5. **Precision edits:**
   - Fetch Metadata is enforced when present; without it, Origin plus the secret apply (OWASP fallback).
   - "cross-origin", not "cross-site".
   - Both loopback origins are allowed, and the secret is entered once per origin.
   - A threat-model limit: the secret is the only defence against same-user non-browser processes.
   - The bench has its own store env var and never reads `LRH_LOCAL_AGENT_STORE`.
   - A context-headroom open question was added.

Nothing was skipped.

# Validation

- `scripts/format --check`, `scripts/lint` and `lrh validate`: pass, with 0 errors and 0 warnings.
- This round changes only the proposal file and the PR body. The test suite was last run on this branch in the first review round (2288 tests, OK).

# Follow-up

- Confirm-fixes, then the merge question.

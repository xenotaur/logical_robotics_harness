---
execution_id: 2026_12_13_18_16_29_LOCAL_AGENT_BENCH_REVIEW
prompt_id: PROMPT(AD_HOC:LOCAL_AGENT_BENCH_REVIEW)[2026-12-13T18:11:44+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_12_23_25_10_LOCAL_AGENT_BENCH
pr: https://github.com/xenotaur/logical_robotics_harness/pull/837
commit: fa2652089dd76b65312f1b2e85835ce1e6b93d72
created_at: 2026-12-13T18:16:29+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/837
session_transcript: claude-app:e29882f8-2da8-4e83-a1d9-2f5c9a5618ea
---

# Summary

Review response for PR #837 (PROP-LOCAL-AGENT-BENCH), run inline from /lrh-land Step 4. Four threads, from copilot-pull-request-reviewer on 608aba8e and chatgpt-codex-connector on d1c0a069, reduced to three design fixes. All were verified; the owner approved all three.

# Result

- **Cookie scope:** fixed. Thread PRRT_kwDOR7l1D86rp1_V: cookies are scoped to a host, not a port (RFC 6265), so another loopback server could capture a bench cookie. Decision 2 now uses no cookie. The per-launch secret is kept in sessionStorage (origin-scoped, port included) and sent as a custom header on every API call. Fetch Metadata and Origin checks remain. Unauthenticated responses carry no repository content.
- **Bootstrap:** fixed. Threads PRRT_kwDOR7l1D86rp1_k and PRRT_kwDOR7l1D86rp4Ji: requiring a cookie on every POST left no way to submit the secret. Header auth removes the cookie, and `POST /auth/check` validates a pasted secret under the same Host, Origin and Fetch Metadata checks, setting no state.
- **Console link:** fixed. Thread PRRT_kwDOR7l1D86rp4Jf: verified on main that `is_external_link` (shell.rs:487-512) never treats loopback as external and `LinkHandoff::offer` (shell.rs:545-555) drops it. The proposal's earlier claim that the shell hands the link to Chrome was wrong. Decision 6 now shows the bench URL as copyable text inside LRH Console and a link only in a browser. An allowlisted loopback handoff is listed as later, separate work.
- Also updated: Implementation Plan step 1 is marked done (PR #851); the step 2 test list now matches header auth; `updated_on` is set.
- Nothing was skipped.

# Validation

All in the `LrhConsoleBrowser` env:

- `scripts/version tools`: Black 26.3.1, Ruff 0.15.12.
- `scripts/format --check`: passed.
- `scripts/lint`: passed.
- `scripts/test`: 2288 tests, OK, on the branch's October base.
- `lrh validate`: 0 errors, 0 warnings.

# Follow-up

- Confirm-fixes resolves the threads.

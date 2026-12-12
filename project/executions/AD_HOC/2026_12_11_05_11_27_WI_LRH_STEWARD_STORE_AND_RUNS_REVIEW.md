---
execution_id: 2026_12_11_05_11_27_WI_LRH_STEWARD_STORE_AND_RUNS_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_STORE_AND_RUNS_REVIEW)[2026-12-11T05:02:36+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_04_26_08_WI_LRH_STEWARD_STORE_AND_RUNS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/892
commit: 1a005280374e50e4d62e656f5c481b174fae0354
created_at: 2026-12-11T05:11:27+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/892
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

`/lrh-review-response` round 1 for PR #892, inlined from `/lrh-land`
Step 4. Codex and Copilot reviewed commit `6ca1217a` and left 5 open
threads, which raise 3 distinct issues. The maintainer approved fixing all
three ("Fix all three").

# Result

All 3 issues passed the presence, validity and feasibility checks and were
fixed:

1. **`init` didn't hold the store lock.** Codex `PRRT_kwDOR7l1D87Cs2a2` and
   Copilot `PRRT_kwDOR7l1D87Cs6Vn`.
   - The risk: a paused `init` could replace a filled `inbox.md` with the
     empty template, erasing rows and resetting `next_id`.
   - Fix: directory creation now tolerates a concurrent `init`. `init`
     holds `.steward.lock` while it checks for and writes the inbox and
     close log.
2. **An explicit `--successor` could fork a continuation.** Codex
   `PRRT_kwDOR7l1D87Cs2a6` and Copilot `PRRT_kwDOR7l1D87Cs6WY`.
   - Fix: `handover` now refuses a successor other than the run already
     started with `--predecessor` pointing at the closing run. It checks
     before writing either record.
3. **Filesystem and decoding errors escaped the CLI.** Copilot
   `PRRT_kwDOR7l1D87Cs6WA`.
   - Fix: the `lrh steward` dispatcher now also catches `OSError` and
     `UnicodeDecodeError`. Both report `error: ...` on stderr and exit 2.
- **Tests:** 5 regression tests were added:
  - `init` writes files only while holding the lock;
  - a re-run of `init` adopts a filled inbox;
  - a forked successor is refused;
  - a non-UTF-8 inbox gives a clean error;
  - an unwritable archive root gives a clean error.
- **Changed by these fixes:**
  - The pilot-adoption test now checks that existing files are unchanged
    and that `.steward.lock` is the only new file, since `init` now creates
    the lock.
  - `docs/reference/cli/steward.md` was updated for the lock, the error
    handling and the successor rule.

# Validation

- `scripts/format --check --diff` clean, `scripts/lint` clean.
- `scripts/test`: 2530 tests OK.
- `lrh validate`: 0 errors (1 pre-existing unrelated warning).

# Follow-up

- `/lrh-land` Step 5: confirm-fixes resolves the 5 threads against the new
  head.

---
execution_id: 2026_12_11_05_21_27_WI_LRH_STEWARD_STORE_AND_RUNS_PR_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_STORE_AND_RUNS_PR_SELFREVIEW)[2026-12-11T05:21:27+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_04_26_08_WI_LRH_STEWARD_STORE_AND_RUNS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/892
commit: 1a005280374e50e4d62e656f5c481b174fae0354
created_at: 2026-12-11T05:21:27+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/892
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

PR-mode `/lrh-self-review` for PR #892, run from `/lrh-land` Step 5 as the
substitute review signal. Codex and Copilot reviewed only `6ca1217a`, and no
hosted review covered head `bb6b3e6f`. A cold-context general-purpose
subagent got the PR URL, the head SHA and the work item path, nothing else.
It ran the steward tests and drove the CLI against temporary archive roots
only.

# Result

- **The 5 bot threads:** all are genuinely satisfied at `bb6b3e6f`.
- **Lock:** no deadlock risk. `_store_lock` is never nested, and six
  concurrent `init` runs on one store all completed.
- **Should-fix, confirmed by the invoking session in `handover_run`:**
  - The problem: `handover B --successor A`, where A is B's own
    predecessor, passed the successor check. A later `handover A` then
    linked B back, leaving two closed runs that each name the other as
    predecessor and successor, with no command to repair it.
  - It was already present at `6ca1217a`, so it is not a regression from the
    review fixes.
  - Fixed at the maintainer's choice ("Fix it first"):
    - `handover` now refuses a successor that appears in the closing run's
      predecessor chain;
    - it refuses an explicit successor that is already closed;
    - two regression tests were added, and `docs/reference/cli/steward.md`
      was updated.
- **Nits, left as they are:**
  - `init` creates `.steward.lock` without listing it under `created`.
  - When an intermediate path is a file, the error message can name the
    store rather than that path. The command still exits 2 cleanly.
- **Verdict:** merge after fixes. The fix is in this push.

# Validation

- After the fix: `scripts/test` 2532 OK, format and lint clean, and
  `lrh validate` 0 errors (1 pre-existing unrelated warning).

# Follow-up

- `/lrh-land` Step 6: the combined merge and closeout ask, after CI passes
  on the new head.

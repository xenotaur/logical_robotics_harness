---
execution_id: 2026_12_11_04_25_30_WI_LRH_STEWARD_STORE_AND_RUNS_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_STORE_AND_RUNS_SELFREVIEW)[2026-12-11T04:25:30+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_04_26_08_WI_LRH_STEWARD_STORE_AND_RUNS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/892
commit: 1a005280374e50e4d62e656f5c481b174fae0354
created_at: 2026-12-11T04:25:30+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-STORE-AND-RUNS.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

Diff-mode `/lrh-self-review` for `WI-LRH-STEWARD-STORE-AND-RUNS`, run from
`/lrh-implement` Step 7.5 before the first push. A cold-context
general-purpose subagent got the work item path and the uncommitted diff
against `origin/main`, and nothing else. It ran the new tests and drove the
CLI against temporary archive roots only; on the live store it read only
table headers, `next_id` and line endings.

# Result

- **Mode:** diff-mode, report-only. The invoking session re-verified the top
  finding by reading `_entry_rank` and `find_overlaps`, then applied the
  verified fixes itself before the commit.
- **Findings: 3 should-fix, 5 nits. All 3 should-fix items and 4 nits were
  fixed.**
  1. `machine` scopes never overlapped each other on `start`, although every
     machine entry matches every target, so two machine runs silently tied
     and owned nothing. Fixed: all `machine` entries count as one target.
  2. `start --predecessor` could give one run two successors. Fixed: refused
     when another run already continues it, and `handover` without
     `--successor` adopts the run that names it as predecessor.
  3. `renew` could revive a stale run whose scope another run had taken over,
     making both tie. Fixed: refused with exit 1 (`renew` gained
     `--stale-hours`).
  4. Nits fixed: run ids now use `fullmatch`; `--stale-hours` must be
     positive; `inbox add` and `log append` need an open run; appends keep
     the file's permission bits and its LF or CRLF line endings.
  5. Nit not changed: the advisory lock can't stop a human hand-editing the
     same files, so the pilot steward must stop hand-editing before using
     the CLI. That is inherent in the design.
- **Verified correct by the reviewer:** fixture table headers match the live
  pilot shapes; appends pick the right table and never rewrite headers;
  writes are atomic and locked; errors go to stderr with an empty stdout;
  exit codes match the docs; imports follow STYLE.md.
- Eight regression tests were added for the fixes. `docs/reference/cli/steward.md` was
  updated to match.

# Validation

- After the fixes: `scripts/format --check --diff` clean, `scripts/lint`
  clean, `scripts/test` 2525 tests OK, `lrh validate` 0 errors (1
  pre-existing unrelated warning).

# Follow-up

- None from this pass.

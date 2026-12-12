---
execution_id: 2026_12_11_04_26_08_WI_LRH_STEWARD_STORE_AND_RUNS
prompt_id: PROMPT(WI-LRH-STEWARD-STORE-AND-RUNS:WI_LRH_STEWARD_STORE_AND_RUNS)[2026-12-11T04:06:09+00:00]
work_item: WI-LRH-STEWARD-STORE-AND-RUNS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/892
commit: 1a005280374e50e4d62e656f5c481b174fae0354
created_at: 2026-12-11T04:26:08+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-STORE-AND-RUNS.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

`/lrh-execute WI-LRH-STEWARD-STORE-AND-RUNS` (inlined `/lrh-implement`)
built the `lrh steward` command group: the session steward's store under
`<archive-root>/claude/triage/`, run records with renewable leases,
specificity-based ownership, and run-tagged appends to the shared inbox and
close log. The maintainer approved the run plan at the `/lrh-execute` chain
gate; the live plan matched it, so `/lrh-implement` Step 4 asked nothing new.

# Result

- New `src/lrh/steward_workflow.py`; `lrh steward` subparsers and a
  `_run_steward` dispatcher in `src/lrh/cli/main.py`.
- Subcommands: `init`, `start`, `status`, `renew`, `handover`, `inbox add`,
  `log append`, each with `--archive-root` and `--format json`.
- Choices the work item left open:
  - lease renewal is a `renew` subcommand;
  - run ids are `YYYYMMDDTHHMMSSZ-<hex>`;
  - a deeper folder scope beats a shallower one;
  - all `machine` entries count as one target, since the store is
    per-machine;
  - exit 1 for a refused overlap, exit 2 for other errors.
- Tables are matched by first header cell (`ID` for the inbox, `Date` for
  the close log) and columns by header name. Without a `Run` column the run
  tag goes in the `Source`/`Session` cell, so headers are never rewritten.
- The branch is `xenotaur/feat/wi-lrh-steward-store-and-runs-impl`: the
  conventional name was taken by the merged creation PR #889.
- A diff-mode self-review before the first push found 3 should-fix issues;
  all were fixed with regression tests (see the `_SELFREVIEW` record).
- The live store was only read (`status`, which reports it as not yet
  initialized). No `init` was run there.

# Validation

- `scripts/format --check --diff`: clean (LRH conda env, pinned black).
- `scripts/lint`: clean.
- `scripts/test`: 2525 tests OK, including 42 new steward tests.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh steward init --archive-root "$(mktemp -d)" --format json`: created
  the full layout.

# Follow-up

- With the maintainer's approval, run `lrh steward init` against the live
  store (it adopts the pilot files without changing them).
- Workstream step 2: `lrh steward evidence`.

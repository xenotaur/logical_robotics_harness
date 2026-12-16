---
execution_id: 2026_12_15_20_11_15_WI_LRH_STEWARD_SNAPSHOT_BUILD
prompt_id: PROMPT(WI-LRH-STEWARD-SNAPSHOT-BUILD:WI_LRH_STEWARD_SNAPSHOT_BUILD)[2026-12-15T16:16:10+00:00]
work_item: WI-LRH-STEWARD-SNAPSHOT-BUILD
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/942
commit: 61b2207ad0a3e76cfa637d1f5aad49b1e776e040
created_at: 2026-12-15T20:11:15+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-SNAPSHOT-BUILD.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Implemented WI-LRH-STEWARD-SNAPSHOT-BUILD (D4 of the PROP-LRH-WORK-DASHBOARD
track): `lrh steward snapshot build`. This was a `/lrh-execute` run, and
the user approved the run plan and chain conditions with "Approve all".

The command assembles a schema v1 steward snapshot from:

- the session list;
- `threads.yaml`;
- the optional evidence and scan batch JSON;
- the inbox;
- a judgments file.

It assigns threads with the D3 resolver and validates the result with the
D1 validator before writing.

# Result

PR https://github.com/xenotaur/logical_robotics_harness/pull/942:

- `src/lrh/steward_build.py` (new): loading, input validation, the
  fact/judgment mapping, the build, and the three writes. These are stdout
  as UTF-8 bytes; `--out`, atomic and refusing inputs; and the
  `--archive-root` store write. The store write holds the lock, publishes
  the timestamped file with `os.link`, applies newer-wins on `latest.json`
  using parsed datetimes from its own temporary file, and cleans up if the
  second step fails.
- `src/lrh/cli/main.py`: the `snapshot build` subparser and handler, with
  exit codes 0, 1 and 2 as the work item specifies.
- `src/lrh/steward_workflow.py`: `read_table` and a public `column`, so
  build reads the inbox exactly as `inbox add` does.
- Tests: unit tests, CLI subprocess tests including build-then-render, and
  fixtures under `tests/fixtures/steward/build/` (force-added past the
  repo-wide `build/` ignore rule).
- Docs: a Snapshot build section in the schema reference, a snapshot build
  section in the CLI reference, and the schemas index.

Departures from the work item, all disclosed in the PR:

- The branch got an `-impl` suffix, because the filing PR's branch
  already had the usual name.
- Four extra warnings: `pr_url`, `pr_incomplete`, `inbox_no_status` and
  `inbox_no_id`.

The diff-mode self-review
(`2026_12_15_20_06_00_WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW`) found 0
blocking issues, 2 non-blocking findings and 5 nits. All were fixed before
the PR opened.

# Validation

All run on the branch after rebasing onto origin/main:

- `scripts/test --log`: PASS.
- `scripts/format --check --diff`: clean.
- `scripts/lint`: clean.
- `lrh validate`: 0 errors, 1 pre-existing warning.
- The work item's fixture build command (`--now 2026-12-13T00:00:00Z`):
  exit 0, with a valid snapshot of 9 sessions, 2 of them unjudged.

# Follow-up

- `/lrh-land` for PR #942: review, confirm-fixes, merge, and closeout,
  which resolves the work item.
- A possible follow-up: a `.gitignore` negation for
  `tests/fixtures/**/build/`, so that new fixture files there don't need
  `git add -f`.

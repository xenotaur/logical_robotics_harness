---
execution_id: 2026_12_15_20_06_00_WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW)[2026-12-15T20:06:00+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_15_20_11_15_WI_LRH_STEWARD_SNAPSHOT_BUILD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/942
commit: 61b2207ad0a3e76cfa637d1f5aad49b1e776e040
created_at: 2026-12-15T20:06:00+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-SNAPSHOT-BUILD.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Diff-mode `/lrh-self-review` of the WI-LRH-STEWARD-SNAPSHOT-BUILD
implementation, run before the PR was opened. A cold-context
general-purpose subagent reviewed the uncommitted working tree against the
work item, including the ignored fixture folder.

# Result

Verdict: no blocking issues. The reviewer confirmed:

- the fact/judgment split;
- the exit codes;
- the store write (lock, `os.link` publish, newer-wins on parsed
  datetimes, separate `latest.json` file, cleanup when step 2 fails);
- that the `_find_table` refactor leaves `inbox add` and `log append`
  unchanged.

It found 2 non-blocking findings and 5 nits. All 7 were applied with
`--apply` semantics:

1. Non-blocking: stdout output depended on the locale's encoding. A
   non-UTF-8 stdout crashed with exit 1. Re-verified directly with
   `PYTHONIOENCODING=ascii` and a non-ASCII title, which gave exit 1 and a
   UnicodeEncodeError. Fixed: build writes the UTF-8 bytes to
   `sys.stdout.buffer`, and a stdout `OSError` exits 2. A test was added.
2. Non-blocking: the fractional-seconds newer-wins test didn't compare
   values that sort the other way as strings. Fixed: it now uses
   `latest.json` at `00:00:01.5Z` against a build at `00:00:01Z`.
3. Nit: an empty `--out` or `--archive-root` silently fell back to
   stdout. Fixed: exit 2. Archive-root resolution errors and
   `expanduser` errors also exit 2.
4. Nit: an evidence `records.items` that isn't a list crashed. Fixed: it is
   ignored.
5. Nit: an inbox table without a `Status` column, or an open row with an
   empty `ID`, was dropped silently. Fixed: the new warnings
   `inbox_no_status` and `inbox_no_id`.
6. Nit: the doc didn't say a scan finding without detail is written as
   `code` alone. Fixed in the doc.
7. Nit: a `--steward-session` not starting with `local_` exited 1. Fixed:
   exit 2, documented.

# Validation

- The build, CLI-build and store unit tests: 114 tests, OK.
- `scripts/format --check --diff` and `scripts/lint`: clean.
- The full suite passed before the fixes. It is re-run after the rebase.

# Follow-up

- `pr:` and `rerun_of:` were backfilled after PR #942 and the primary record
  were created.

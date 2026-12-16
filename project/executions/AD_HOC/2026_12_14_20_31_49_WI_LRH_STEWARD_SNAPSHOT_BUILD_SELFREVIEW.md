---
execution_id: 2026_12_14_20_31_49_WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW)[2026-12-14T20:31:48+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_27_WI_LRH_STEWARD_SNAPSHOT_BUILD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/922
commit: b955202157396419d1d15cc0eca63715122e3c7c
created_at: 2026-12-14T20:31:49+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/922
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

PR-mode `/lrh-self-review` of PR #922 at head
8da0f5e9d3308af32c4cb1786336845ff7fc2844, run from `/lrh-land` Step 5 as the
substitute review signal (Copilot and Codex review only when a PR opens). A
cold-context general-purpose subagent checked the work item's claims against
the D1, D2, D3, evidence, scan and store code.

# Result

Verdict: ready to merge, no blocking findings. All four Copilot fixes were
confirmed in the file. It found 5 non-blocking spec gaps and 8 nits.

The top finding was re-verified directly: `project/executions/AD_HOC/`
exists (2050 records), and evidence reports bare record paths
(`steward_evidence.py:493`), so the spec would have added `AD_HOC` as a
work item.

The user chose "Fix first". All 13 are fixed in the work item:

1. Only `WI-*` path segments become `work_items`; AD_HOC records are in the
   fixtures.
2. Evidence and scan input must be produced with `--format json`.
3. Timestamped snapshot files are named from `generated_at`
   (`YYYYMMDDTHHMMSSZ`), are created exclusively, and are never
   overwritten. A collision exits 2.
4. `user_actions` and `ready_to_start` default to `[]`, and `prs` to `{}`.
5. Only a `matched` evidence PR adds a `prs` entry, keyed `owner/repo#n`
   from its URL.
6. `--store ARCHIVE_ROOT` is now `--archive-root PATH`, with no default.
7. The D1 report form is described correctly (`format_text`).
8. The acceptance list of judgment-only fields is complete.
9. A judgment for an unknown session is an input error (exit 1), and its
   fixture is kept apart from the main set.
10. An "open" inbox row is defined: `Status` is `open`, in the first `ID`
    table.
11. `--out` naming an input, an existing timestamped file, and a write
    failure all exit 2.
12. The forbidden action is scoped to the build command.
13. `depends_on` now lists D2 (`WI-LRH-STEWARD-DASHBOARD-RENDER`).

# Validation

- `lrh validate`: 0 errors, 1 pre-existing warning.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-BUILD`: prompt_ready
  yes, no warnings.

# Follow-up

- One more substitute review covers the fix commit.

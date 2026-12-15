---
execution_id: 2026_12_15_06_50_58_WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW)[2026-12-15T06:50:57+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_27_WI_LRH_STEWARD_SNAPSHOT_BUILD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/922
commit: b955202157396419d1d15cc0eca63715122e3c7c
created_at: 2026-12-15T06:50:58+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/922
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Second PR-mode `/lrh-self-review` of PR #922, at head
1856242bf57c53767b2d56571a2f8d9dc2f6aa3c (the 13-fix commit). It ran from
`/lrh-land` Step 5 as the substitute review signal for that commit. A
cold-context general-purpose subagent reviewed the diff from 8da0f5e9 and
the whole work item.

# Result

Verdict: ready to merge, with no blocking findings. All 13 earlier fixes
were confirmed present, and every new claim about existing code was
checked: `new_run_id`'s format, `--archive-root` resolution, evidence
`pr.status` values, `format_text`, and the inbox template.

The top finding was re-verified directly. The forbidden action said "the
only file build replaces is snapshots/latest.json", while `--out` replaces
its target.

The user chose "Fix and re-review". All 7 findings are fixed in the work
item:

1. The forbidden action is scoped to the store, and `--out` is stated to
   replace its target.
2. Store writes:
   - The timestamped snapshot is written to a temporary file and published
     without replacing an existing file.
   - It is removed if replacing `latest.json` then fails, so a failed write
     leaves no new file and `latest.json` is unchanged.
3. A missing store or `snapshots/` exits 2.
4. Inbox columns are matched by case-insensitive header prefix
   (`steward_workflow._column`).
5. An evidence or scan file that parses but is not a list is an input
   error (exit 1).
6. Build holds the store lock (`_store_lock`) through both store steps.
7. Over-long lines are reflowed.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing warning.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-BUILD`: prompt_ready
  yes.

# Follow-up

- A third substitute review covers this fix commit, at the user's request.

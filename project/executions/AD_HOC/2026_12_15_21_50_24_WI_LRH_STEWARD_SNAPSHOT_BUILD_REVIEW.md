---
execution_id: 2026_12_15_21_50_24_WI_LRH_STEWARD_SNAPSHOT_BUILD_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_BUILD_REVIEW)[2026-12-15T21:50:23+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_15_20_11_15_WI_LRH_STEWARD_SNAPSHOT_BUILD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/942
commit: 61b2207ad0a3e76cfa637d1f5aad49b1e776e040
created_at: 2026-12-15T21:50:24+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/942
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

The review-response round for PR #942, run inside `/lrh-land` after the
user confirmed the run's conditions with "Yes, they apply".

Copilot reviewed head 88c47289 and marked it "Changes recommended", with
3 open threads. None was marked blocking. Each was re-checked against the
code and holds up.

# Result

All 3 were fixed:

1. `steward_build.py` `_map_pr`: when two sessions saw one PR with a
   different state or head, `setdefault` kept whichever came first.
   Fixed: the conflict gets a `pr_conflict` warning, and the PR is dropped
   from `prs` and from every session's `prs` list, so no possibly stale
   head is published as freshly checked.
2. `validate_inputs`: a given file holding JSON `null` was treated as
   omitted. Fixed: any file that was given is validated, so null evidence
   or scan exits 1 with `not_a_list`, and null judgments exits 1 with
   `wrong_type`.
3. `_map_session`: duplicate work item IDs from the session list survived
   into the snapshot. Fixed: they are now deduplicated, keeping order.

Docs (the schema reference's warning table and mapping) and tests (4 new:
conflict, shared PR, duplicate work items, null files) were updated.

# Validation

- The build, CLI-build and store tests: 118 OK.
- `scripts/test --log`: PASS.
- `scripts/format --check --diff` and `scripts/lint`: clean.
- `lrh validate`: 0 errors.
- Manual run: `--judgments` pointing at a `null` file exits 1.

# Follow-up

- Confirm-fixes resolves the 3 threads against the new head.

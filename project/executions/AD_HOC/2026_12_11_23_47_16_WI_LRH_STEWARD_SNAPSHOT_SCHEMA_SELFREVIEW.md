---
execution_id: 2026_12_11_23_47_16_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_SCHEMA_SELFREVIEW)[2026-12-11T23:47:16+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_21_22_14_WI_LRH_STEWARD_SNAPSHOT_SCHEMA
pr: https://github.com/xenotaur/logical_robotics_harness/pull/900
commit: c2db30c197882009d3bea4e6557cf75ed1210249
created_at: 2026-12-11T23:47:16+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/900
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

PR-mode `/lrh-self-review` of PR #900 at head `b7494e19` (after the
review-response fixes), as the substitute review signal for
`/lrh-confirm-fixes` Step 8: Copilot does not re-review on push here.

# Result

The cold-context subagent rated the PR safe to merge, with no blocking or
non-blocking findings. It confirmed all six resolved threads are fixed at the
head, ran 31 malformed inputs and an 8853-case fuzz with no exceptions, and
checked that every finding code in the schema doc is emitted by the code, and
the reverse. Nits, not fixed:

1. Items inside string lists (`work_items`, `inbox`, ...) are not
   type-checked, so `work_items: [1]` passes. Consistent with the doc's
   "other scalar types are not checked".
2. The `lifecycle_detail` row says a retained `parked`/`done`/`work_remains`
   object is "checked whenever it is present", but only `parked.since`,
   `parked.fired`, `done.reason` and `work_remains.checked_at` are.
   Re-verified directly: a cleanup session with `done: {evidence: 7}` and
   `parked: {waits_on: 5, trigger: []}` validates clean.
3. The threads-map `wrong_type` row omits a thread entry, `match` or `pins`
   that is not an object.
4. A `null` `schema` or `schema_version` yields two findings
   (`missing_field` plus its own code).
5. The session-id check is prefix-only (`local_ ` passes), as documented.
6. A UTF-8 BOM makes a JSON file unparsable (exit 2), as documented.

No finding was routed to `/lrh-confirm-fixes`; the maintainer approved the
merge with the nits recorded here.

# Validation

- Top finding (nit 2) re-verified by the invoking session with the CLI.
- PR CI on `b7494e19`: 5/5 passed.

# Follow-up

- Nits 1-3 are candidates for a small doc/validator tidy-up alongside D2.

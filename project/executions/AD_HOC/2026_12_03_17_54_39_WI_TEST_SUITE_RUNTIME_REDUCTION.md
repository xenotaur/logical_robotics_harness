---
execution_id: 2026_12_03_17_54_39_WI_TEST_SUITE_RUNTIME_REDUCTION
prompt_id: PROMPT(AD_HOC:WI_TEST_SUITE_RUNTIME_REDUCTION)[2026-12-03T17:51:47+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr:
commit:
created_at: 2026-12-03T17:54:39+00:00
agent: claude-code
instruction_source: project/work_items/proposed/WI-TEST-SUITE-RUNTIME-REDUCTION.md
session_transcript: pending
---

# Summary

Filed the planning work item WI-TEST-SUITE-RUNTIME-REDUCTION through
/lrh-work-item. It came out of a session-triage pass: the PR #843 session's
/lrh-work-remains report listed "speed up the ~190s test suite" as an offer the
user had raised ("we should speed them up") but that was never filed. The user
asked for it to be filed.

# Result

- Created `project/work_items/proposed/WI-TEST-SUITE-RUNTIME-REDUCTION.md`
  (type: deliverable, status: proposed).
- Opened PR #881 on branch `xenotaur/feat/wi-test-suite-runtime-reduction`.
- Prior-art check: no duplicate. The open bot PRs (#866, #752, #667, #659,
  #559, #537) target the lint-time `test_guardrails` scan, not test runtime.
- Nothing was implemented; this is only the planning artifact.

# Validation

- `lrh prompt check-execution --slug wi-test-suite-runtime-reduction
  --work-item AD_HOC`: no prior execution record.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning
  (`OWNER_NOT_IN_CONTRIBUTORS` in `WI-LRH-DURABLE-MANUAL-RUN-STATE`).

# Follow-up

- Implement the work item with `/lrh-implement
  WI-TEST-SUITE-RUNTIME-REDUCTION`, optionally after `/lrh-readiness`.
- Update `session_transcript` from `pending` to the durable pointer at
  closeout.

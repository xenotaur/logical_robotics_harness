---
execution_id: 2026_12_24_21_17_21_WI_LRH_STEWARD_SNAPSHOT_REPORT_GAPS
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_REPORT_GAPS)[2026-12-24T21:14:14+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1024
commit:
created_at: 2026-12-24T21:17:21+00:00
agent: claude_app
instruction_source: project/executions/AD_HOC/2026_12_22_23_09_48_WI_LRH_STEWARD_SNAPSHOT_REPORT_CLOSEOUT_NOTE.md
session_transcript: claude-app:b2bafd39-3d16-4de4-8a3c-d47facad7c22
---

# Summary

Settle the four findings left open in the closeout note of PR #999 in
`WI-LRH-STEWARD-SNAPSHOT-REPORT`, as the maintainer asked ("Fix the work item").
Planning text only.

# Result

- **Scan status:** a transcript id that matches several files becomes
  `transcript_ambiguous`, and an app data folder that can't be resolved or has no
  `projects/` folder becomes `error`. This adds `steward_scan.py` and
  `claude_session.py` to the work item's scope.
- **Issues:** a waiting session named by several issues has its question listed
  and counted once.
- **Both missing:** a `done` session with no folder and no transcript shows both
  reasons.
- **`--check`:** malformed `--scope` and `--sections` still fail; whether the
  scope's session or thread exists is not checked.
- One cold review by a fresh subagent before the first push: no blocking or
  important findings, four minor ones, all fixed in the same commit. It checked
  the resolver, its callers and the build, and ran 238 related tests on a scratch
  copy with the new statuses. The fixes for its findings were not reviewed again.

# Validation

- `lrh validate`: 0 errors, 1 warning already on `main`.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-REPORT`: prompt-ready.
- The test suite was not run on this branch; no code changed.

# Follow-up

- Land this PR before implementing the work item, which stays `proposed`.

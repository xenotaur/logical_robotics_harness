---
execution_id: 2026_12_18_03_39_41_WI_CLOSING_QUESTION_HOOK_REVIEW
prompt_id: PROMPT(AD_HOC:WI_CLOSING_QUESTION_HOOK_REVIEW)[2026-12-18T01:59:12+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/963
commit: 734842fbc64b03912433475e20daacec0020a4df
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/963
session_transcript: claude-app:125fec3b-9757-484f-9234-42a89f4808cf
created_at: 2026-12-18T03:39:41+00:00
---

# Summary

Review-response round 1 for PR #963 (filing WI-CLOSING-QUESTION-HOOK). Two
open threads, both from copilot-pull-request-reviewer, on
`project/work_items/proposed/WI-CLOSING-QUESTION-HOOK.md` Required Changes.

# Result

- Fixed (thread PRRT_kwDOR7l1D87Fv9T6, line 99): the text collected every
  `WI-*` ID from a question naming `/lrh-execute`, so "Run /lrh-execute
  WI-READY instead of WI-BLOCKED?" would be denied. Required Changes 1 now
  checks only offered IDs (directly after the command, or after it in `ask`
  when a label carries the bare command) and ignores other mentions. The
  tests acceptance item adds an allow test for that mixed question, and the
  Acceptance Criteria section says a blocked item that is only mentioned
  does not deny.
- Fixed (thread PRRT_kwDOR7l1D87Fv9Uf, line 102): the text implied one fetch
  per ID. Required Changes 2 now fetches `origin/main` once per hook call and
  checks every offered ID against that snapshot.
- Commit 8ef9fcac. The user approved both fixes ("Apply both").

# Validation

- `lrh validate` (PYTHONPATH=src): 0 errors, 1 pre-existing warning
  (OWNER_NOT_IN_CONTRIBUTORS on WI-LRH-DURABLE-MANUAL-RUN-STATE).
- Docs-only change to a work item; no code or tests touched.

# Follow-up

- None. Thread resolution happens in the confirm-fixes pass.

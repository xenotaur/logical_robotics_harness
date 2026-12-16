---
execution_id: 2026_12_14_20_43_49_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED)[2026-12-12T19:52:00+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/928
commit: b8fa6f3b76995d1055d787f8a004dfb98984ab08
created_at: 2026-12-14T20:43:49+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SERVE-PROJECT-PATH-ERRORS-FRAMED.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Created work item `WI-SERVE-PROJECT-PATH-ERRORS-FRAMED` with `/lrh-work-item`.
It is the follow-up recorded in PR #850's closeout note. Two kinds of
registered project make the `lrh serve` project routes drop the connection
with no HTTP status: a record whose explicit `project_dir` is a symlink loop,
and an unreadable checkout or link target. Both crashes also occur on
`main`.

# Result

- **File:** `project/work_items/proposed/WI-SERVE-PROJECT-PATH-ERRORS-FRAMED.md`.
  A `deliverable` under `WS-LRH-CONSOLE-LOCAL-DOGFOOD`, with no
  dependencies.
- **Workstream:** `WS-LRH-CONSOLE-LOCAL-DOGFOOD` `work_items:` gains the
  item. The owner approved this at the confirm gate.
- **PR:** https://github.com/xenotaur/logical_robotics_harness/pull/928
- **Line citations:** checked against current `origin/main` (`90b5e94b`)
  just before writing. `main` had moved since the proposal, so
  `serve.py:2876`, `serve.py:2922`, `serve.py:3014`, `serve.py:3045`,
  `serve.py:4077`, and `workspace.py:1275` reflect the new positions. The
  code itself was unchanged.
- **Prior-art check:** no duplicate. The only demand is PR #850's closeout
  note.

# Validation

- `lrh validate`: 0 errors and 1 warning. The warning is
  `OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`, which is
  already present on `main` and not from this PR.
- `lrh work-items readiness WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`:
  prompt-ready, with no blocking items or warnings.

# Follow-up

- After merge, run `/lrh-land` on PR #928, then
  `/lrh-execute WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`.

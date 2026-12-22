---
execution_id: 2026_12_18_21_53_14_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-SERVE-PROJECT-PATH-ERRORS-FRAMED:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CLOSEOUT_NOTE)[2026-12-18T21:53:14+00:00]
work_item: WI-SERVE-PROJECT-PATH-ERRORS-FRAMED
status: landed
rerun_of: 2026_12_17_18_55_53_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/964
commit: d7734ac56eb3681a5e7ed4f234d854206fc16eb8
created_at: 2026-12-18T21:53:14+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/964
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

Closeout note for PR 964, which implemented
`WI-SERVE-PROJECT-PATH-ERRORS-FRAMED` through `/lrh-execute` and `/lrh-land`.

# Result

Merged as `d7734ac56eb3681a5e7ed4f234d854206fc16eb8`, locked to the reviewed
head `c0cd0a1e153bf3410920978500f84d317b1a28c3`. Four execution records
landed and the work item is resolved. `WS-LRH-CONSOLE-LOCAL-DOGFOOD` stays
active because other work items in it are still proposed.

CHAIN-NOTE: cycles=2; stops=2; gates=[execute-chain, self-review-fix, land-chain, review-response, blocking-fix, merge-and-closeout]; friction="Python 3.13+ path semantics are invisible to the 3.11-only CI"; note="Both stops were blocking self-review findings. The diff-mode pass caught a search-only checkout regression before the first push. The PR-mode pass caught swallowed permission errors on Python 3.13+. The owner approved each fix. A usage limit also interrupted the run before the first push, with no work lost."

# Validation

- All 7 CI checks passed on the merged head, and no review threads were open.
- Local runs before merge: format and lint exit 0, `scripts/test` 3012 tests
  OK, `lrh validate` 0 errors.
- The serve suite passed on Python 3.11. On 3.14.6 it had one failure, which
  also occurs on `main` before this PR (see Follow-up).

# Follow-up

None of these is filed as a work item yet.

- **Older problem, not from this PR:** on Python 3.14,
  `test_project_routes_offer_only_fixes_that_work_around_a_project_file`
  (the `looping` case) fails. `requires-python` is `>=3.11` but CI runs only
  3.11, so nothing catches this. Candidate work item: fix that case and add a
  newer-Python CI job.
- **Docs nit:** `docs/reference/cli/serve.md` does not name two cases that the
  409 also covers: an unreadable directory nested inside a readable checkout,
  and other OS errors such as a path that is too long.
- **Docstring nit:** `_config_for_project_selector` has a line break in the
  middle of a sentence.

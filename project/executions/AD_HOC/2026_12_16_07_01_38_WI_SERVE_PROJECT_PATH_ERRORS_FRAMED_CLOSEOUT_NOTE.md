---
execution_id: 2026_12_16_07_01_38_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_CLOSEOUT_NOTE)[2026-12-16T07:01:38+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_20_43_49_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/928
commit: b8fa6f3b76995d1055d787f8a004dfb98984ab08
created_at: 2026-12-16T07:01:38+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/928
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Closeout note for PR #928. That planning PR created
`WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`, which asks for framed errors instead
of dropped connections for unresolvable or unreadable project paths in
`lrh serve`. The PR also added the item to `WS-LRH-CONSOLE-LOCAL-DOGFOOD`.
It went through `/lrh-work-item` and then `/lrh-land`.

# Result

CHAIN-NOTE: cycles=1; stops=0; gates=[work-item-confirm, chain-init-live-confirm, review-response-round1-confirm, confirm-fixes-autopilot-routine, merge-and-closeout-single-ask]; friction=valid skip consent was not used, because the run started from a question-box click rather than a typed /lrh-land, so the human-initiation evidence was inconclusive; long idle gaps between asks; the installed landing skills lagged main, so main's versions were followed; self_review_rounds=1; note="PR merged as b8fa6f3b via lrh vcs merge --merge --match-head-commit 9534c5c0. Codex reacted +1. Copilot's single thread found a real gap: a target directory with mode 000 under searchable parents passes resolve, exists and is_dir, so catching exceptions alone misses it. Reproduced on Python 3.11.16 and fixed in the work item with an os.access(R_OK | X_OK) check and a test on the target itself. The substitute review found nothing blocking and reproduced all four failure modes. Five records landed, including this note. The work item stays in proposed/ for implementation."

# Validation

`lrh validate` after closeout: 0 errors and 1 warning. The warning,
`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`, is already
present on `main` and is not caused by this PR.

# Follow-up

Implement the work item with `/lrh-execute WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`.
The review raised five non-blocking points. The first four are notes for
whoever implements it:

1. **Route coverage.** The frontmatter acceptance lists three HTML routes
   and one JSON route. Required Change 6 says "all four HTML routes". The
   code also has the work-item browser page (`render_work_item_browser_page`)
   and the `/api/project/<id>/work-items` route. Put the fix in the shared
   `_config_for_project_selector` so that every route gets it.
2. **Where the loop error comes from.** `inspect_registered_project_in_workspace`
   reaches `_normalize_path` through
   `local_state_model.resolve_project_context` and `_resolve_project_path`.
   Catch the error in serve, around the inspect call.
3. **An unreadable checkout is not specified.** "The checkout itself can't
   be read" (Required Change 3) has no test defined. One option is
   `os.access` on the resolved repo path. Choose one and document it.
4. **Keep the `RuntimeError` catch narrow.** Catching `RuntimeError` around
   the whole inspect call could relabel unrelated Meta errors as
   `project_path_unreadable`.
5. **Cosmetic.** Two of this PR's execution records have prompt-ID
   timestamps that differ from their filename timestamps.

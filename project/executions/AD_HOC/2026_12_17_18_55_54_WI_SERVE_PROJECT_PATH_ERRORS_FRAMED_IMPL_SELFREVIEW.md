---
execution_id: 2026_12_17_18_55_54_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SERVE_PROJECT_PATH_ERRORS_FRAMED_IMPL_SELFREVIEW)[2026-12-17T18:55:54+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_18_55_53_WI_SERVE_PROJECT_PATH_ERRORS_FRAMED
pr: https://github.com/xenotaur/logical_robotics_harness/pull/964
commit: d7734ac56eb3681a5e7ed4f234d854206fc16eb8
created_at: 2026-12-17T18:55:54+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SERVE-PROJECT-PATH-ERRORS-FRAMED.md
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Diff-mode `/lrh-self-review` of the `WI-SERVE-PROJECT-PATH-ERRORS-FRAMED`
implementation. It ran once, before the first push, on `git diff HEAD`
against `e1aa6aa5`, in report-only mode. The cold subagent executed its
probes in the scratchpad rather than reasoning from the code alone.

# Result

The subagent judged that the diff meets the acceptance criteria for every
named case. It ran 151 serve tests, all OK, and confirmed the new tests fail
on HEAD's `serve.py`. It also confirmed that the catch is narrow (a
`RuntimeError("boom")` still propagates), that HTML escaping works, and that
HEAD matches GET.

1. **BLOCKING, fixed.** An up-front `os.access(repo, R_OK | X_OK)` check
   gave a search-only checkout (mode `0o111`), which HEAD serves with 200, a
   409 instead. The subagent reproduced this over HTTP. Fix: search access on
   the checkout (`X_OK`) is now checked only after the project directory
   fails, and is used only to pick the reason and the `--local-repo-path`
   offer. A regression test covers it.
2. **Non-blocking, fixed.** `--local-repo-path` was offered for a nested
   `project_dir` whose middle directory is unreadable. Fix: the checkout is
   now derived from the record's `project_dir` by
   `_failed_checkout_unsearchable`. A nested `a/b` test covers it.
3. **Non-blocking, fixed.** The checkout branch and the `is_dir()` except
   branch were untested. A locked checkout with no `project_dir` now
   exercises them.
4. **Non-blocking, fixed.** The message said "cannot be used" twice. The
   reason now reads `"<path>": permission denied`.

The invoking session re-verified the blocking finding at `serve.py:2935`
before fixing it.

# Validation

After the fixes:

- `tests.cli_tests.serve_test`: 152 tests, OK
- full `scripts/test`: 3010 tests, OK
- format and lint: exit 0
- `lrh validate`: 0 errors

# Follow-up

- None. All findings were fixed before the push.

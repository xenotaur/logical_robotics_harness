---
execution_id: 2026_12_13_18_33_41_WI_LRH_STEWARD_SCAN_IMPL_REVIEW_2
prompt_id: PROMPT(WI-LRH-STEWARD-SCAN:WI_LRH_STEWARD_SCAN_IMPL_REVIEW_2)[2026-12-13T18:33:41+00:00]
work_item: WI-LRH-STEWARD-SCAN
status: landed
rerun_of: 2026_12_13_18_21_31_WI_LRH_STEWARD_SCAN_IMPL_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/918
commit: a8a1344d1f3eafef8e64a002b0400947a28bc391
created_at: 2026-12-13T18:33:41+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/918
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

Second review-response round for PR #918 (inline in `/lrh-land`): nine
threads from the hosted Copilot review of `6692a1ab`. One was already fixed
by round 1; the other eight were valid, non-blocking and in scope, and are
fixed here.

# Result

- **Already fixed in `5b506bc2`:** `PRRT_kwDOR7l1D87DhK5e` (read-only
  `gh api` calls counted as PR actions).
- **Fixed now:**
  - `PRRT_kwDOR7l1D87DhK4o`: fd-prefixed redirects (`1> path`) into memory
    are memory writes.
  - `PRRT_kwDOR7l1D87DhK42`: wrapper options with separate values (`xargs
    -n 1`, `env -u FOO`) are consumed.
  - `PRRT_kwDOR7l1D87DhK4-`: heredoc delimiters are read as whole words,
    quoted or not (`<<EOF-CASE`, `<<'EOF-CASE'`).
  - `PRRT_kwDOR7l1D87DhK5D`: an interrupted tool result is a
    `user_interrupted`.
  - `PRRT_kwDOR7l1D87DhK5H`: commands are judged by their executable, so
    `echo gh pr merge 12` and `echo lrh vcs merge` are only text.
  - `PRRT_kwDOR7l1D87DhK5N`: gh's global `-R`/`--repo` before `pr` is read,
    for both PR targets and `gh pr merge`.
  - `PRRT_kwDOR7l1D87DhK5X`: value-taking options are per subcommand
    (`review --comment`, `merge -m` are flags).
  - `PRRT_kwDOR7l1D87DhK5i`: a transcript with only malformed lines gives
    an `uncertain:` `open_question`.
- Implementation: the regex detectors were replaced by `command_words`,
  which finds each simple command's executable after assignments and
  wrapper commands, with word-level checks for `gh`, `git`, `rm`, lrh's CLI
  and the copy/tee/in-place writers.
- Docs (`docs/reference/cli/steward.md`) updated.

# Validation

- `scripts/test tests.steward_scan_test`: 71 tests OK (regressions:
  `test_copilot_review_shapes`, `test_interrupted_tool_result_is_an_interrupt`,
  `test_all_lines_malformed_is_uncertain`).
- `scripts/test --log`: pass. `lrh validate`: 0 errors, 1 pre-existing
  warning.
- Private nine-case run: 9/9 still pass.

# Follow-up

- None.

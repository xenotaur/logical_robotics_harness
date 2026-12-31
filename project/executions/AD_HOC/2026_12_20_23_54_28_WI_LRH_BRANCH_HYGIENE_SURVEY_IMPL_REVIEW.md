---
execution_id: 2026_12_20_23_54_28_WI_LRH_BRANCH_HYGIENE_SURVEY_IMPL_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_BRANCH_HYGIENE_SURVEY_IMPL_REVIEW)[2026-12-20T23:42:49+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_09_22_04_53_28_WI_LRH_BRANCH_HYGIENE_SURVEY
pr: https://github.com/xenotaur/logical_robotics_harness/pull/700
commit: 91f8803190edd7b9754aac243c37a02569b8bfc0
created_at: 2026-12-20T23:54:28+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BRANCH-HYGIENE-SURVEY.md
session_transcript: claude-app:8ee165ab-2feb-41e3-bad5-feddfd7a49e7
---

# Summary

Review-response round on PR #700 (the implementation PR for
`WI-LRH-BRANCH-HYGIENE-SURVEY`), resumed after a three-month pause. A
distinct `-impl-review` slug is used because this branch name is shared
with the planning PR #690, whose `_REVIEW` record
(`2026_09_22_02_11_13_WI_LRH_BRANCH_HYGIENE_SURVEY_REVIEW`) is already
landed; the user approved an explicit rerun under a distinct slug.
Rerun of the PR #700 primary record.

# Result

Four findings (Copilot x2, Codex x2) were each verified before fixing,
two by direct reproduction: `git merge-base --is-ancestor` exits 1 for
"not an ancestor" but 128 for a real failure, and
`for-each-ref %(refname:short)` returns `heads/release` when a tag shares
the branch's name.

1. Ancestor check treated every nonzero exit as "not an ancestor", so a
   stale origin ref could yield a delete-eligible class. It now raises on
   anything other than 0 or 1.
2. Markdown report: `|`, backtick and backslash in a branch name could
   corrupt the table or code span. They are now escaped.
3. `%(refname:short)` mangled branch names that collide with a tag. Now
   `%(refname:lstrip=2)`.
4. `--format json --write-delete-commands` appended a non-JSON line to
   stdout. The confirmation, and all errors, now go to stderr.

The same bug classes were fixed everywhere they occurred in the new
modules: upstream presence (`rev-parse @{upstream}` exits 128 both for
"none" and for real failures) now comes from `for-each-ref %(upstream)`,
the tip and ancestor lookups use fully qualified `refs/heads/` and
`refs/remotes/origin/` refs, and the CLI error path writes to stderr.

Found while resuming: the branch was 2085 commits behind `main` and the
PR was CONFLICTING (which also stops CI). Merged `origin/main`
(`9cf0d833`): `src/lrh/cli/main.py` had adjacent insertions, kept all of
`branches`, `pr-brief` and `vcs`; `project/sessions/index.jsonl` was
merged semantically per host_id (74 rows, sorted, unique, every row and PR
from both sides preserved). Prior art was re-checked against current
`main`: no branch-survey command or module exists, the `steward`
subsystem gathers per-session facts rather than surveying local branches,
and the work item is still `proposed`.

AGENTS.md's testing policy note and STYLE.md forbid Git remotes in unit
tests, and the original tests pushed to a temporary bare origin. The
real-git coverage moved to `tests/smoke/branch_hygiene_smoke.py`; the unit
file now uses fake `git_runner`/`gh_runner` only, with a fake that
permits just the four read-only git verbs the survey may use.

Commits: `2538add6` (fixes), `9cf0d833` (merge), `677b2da0` (test split
and docs).

# Validation

- Regression tests run against the previously pushed code (extracted
  from `HEAD` with `git archive`): 6 failures and 4 errors, each on a test
  for one of the fixed bugs; all pass on the fixed code.
- `scripts/format --check --diff`: 352 files unchanged.
- `scripts/lint`: exit 0 (after fixing one E501 in the new unit tests).
- `PYTHONPATH=src scripts/test` on the merged tree: Ran 3129 tests, OK.
  After that run I changed one test line and the reference doc, and
  re-ran `tests.branch_hygiene_test` and `tests.cli_tests.branches_test`:
  44 tests, OK.
- `tests/smoke/branch_hygiene_smoke.py` (run as `scripts/smoke` does, with
  `GIT_*` unset): 11 tests, OK.
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`OWNER_NOT_IN_CONTRIBUTORS` in
  `WI-LRH-DURABLE-MANUAL-RUN-STATE.md`, not touched here).

# Follow-up

The chain-authorization gate was last confirmed on 2026-09-22 and the
gate definitions and stored stop-work condition have changed on `main`
since, so it must be re-presented before confirm-fixes and the merge ask.
Confirm-fixes, CI on the pushed head, and closeout are still to do.
`session_transcript` is the Claude.app host-session pointer; resolve it
again at closeout.

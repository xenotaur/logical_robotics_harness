---
execution_id: 2026_12_11_05_55_51_WI_LRH_CLOSEOUT_STEP2_SEARCH_HARDENING
prompt_id: PROMPT(WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING:WI_LRH_CLOSEOUT_STEP2_SEARCH_HARDENING)[2026-12-11T05:22:16+00:00]
work_item: WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/897
commit: ce02075583877822c7385b85c9ca2df2037adb0d
created_at: 2026-12-11T05:55:51+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING.md
session_transcript: claude-app:9b124995-6973-4902-a226-087b7086037c
---

# Summary

Implemented `WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING` in PR #897: the three
`/lrh-closeout` follow-ups from PR #873's PR-mode self-review.

# Result

Edited `src/lrh/skills/lrh-closeout/SKILL.md` (Steps 1, 2, 5) and
`references/closeout-workflow.md`, and regenerated the `.claude/`,
`.agents/`, `.gemini/` and `plugins/lrh/` copies.

1. Slug-check exit-1 matches are now handled in a stated order: planned,
   unrecognized or unresolved-recency first (stop and reconcile); then
   `landed`/`in_progress` matches tagged `source=PR#<N>`; then
   `source=local` matches (ask whether it is this PR's record).
   For a `source=PR#<N>` match the skill first confirms the checkout
   contains the merge (`git merge-base --is-ancestor`), then reads the
   remote record's `pr:` via `git fetch origin refs/pull/<N>/head` and
   `git show FETCH_HEAD:<path>`. If it names this PR, the run stops: PR #N
   is most likely a pending closeout PR. Otherwise it goes straight to a
   distinct slug without asking.
2. Step 2 now says Step 5 always re-runs the slug check.
3. Step 1 auto-detect and Step 2's `pr:` search use
   `git grep --untracked ... -- 'project/executions/*.md'`.

Deviation from the work item, from the diff-mode self-review: the item's
premise that a `source=PR#<N>` match "cannot be this PR's record" is too
broad. Closeout PRs (e.g. #675, "land execution records for PR #670")
carry another PR's records, and the plain distinct-slug rule would have
created a duplicate on a re-run closeout. The `pr:` check above handles
that case. The four work-item nits recorded at PR #894's closeout that
affect the build were also addressed (acceptance gap in
`closeout-workflow.md`, a validation check with an expected result, all
generated copies regenerated, the stacked-PR precondition).

# Validation

- `scripts/version tools`: Python 3.11.8, conda 24.1.2, pip 23.2.1
- `scripts/format --check --diff`: 314 files unchanged
- `scripts/lint`: pass
- `scripts/test`: 2532 tests, OK
- `lrh validate`: 0 errors, 1 warning that predates this PR
- `diff -r` src vs `.claude/skills` and vs `plugins/lrh/skills`: identical
- `git grep -nE '^\s*grep -r' -- src/lrh/skills/lrh-closeout`: no hits
- Uncommitted-backfill probe: an untracked record with a quoted
  `pr: ".../pull/99999"` was found by the new `pr:` command and by
  auto-detect, missed by tracked-only `git grep`, and not matched for
  `/pull/9999`. Removed afterwards.
- Remote `pr:` read and `--is-ancestor` checked against PR #894.

# Follow-up

- `/lrh-land` Step 1 and `/lrh-work-remains` still use `grep -rl "pr: ..."`
  (out of scope for this work item).

---
execution_id: 2026_12_14_20_19_59_WI_LRH_CLOSEOUT_SLUG_MATCH_GAPS
prompt_id: PROMPT(WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS:WI_LRH_CLOSEOUT_SLUG_MATCH_GAPS)[2026-12-14T19:56:03+00:00]
work_item: WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/926
commit: 0dfe965a4221d6ef4261b99c9835aede28db437d
created_at: 2026-12-14T20:19:59+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS.md
session_transcript: claude-app:9b124995-6973-4902-a226-087b7086037c
---

# Summary

Implemented `WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS` via `/lrh-execute`, which
inlined `/lrh-implement`. The change is skill text only: `/lrh-closeout`
Step 2's "Prior run under this slug", Step 5's slug-check bullet, and
`references/closeout-workflow.md`.

# Result

- **Every match classified on both exit codes.** `SKILL.md` Step 2 now
  classifies every listed match on exit `0` as well as exit `1`. Apart
  from unresolved recency, `check-execution`'s exit code reflects only the
  newest match(es) (`SlugCheckResult.blocking` in
  `src/lrh/prompt_workflow_slug.py`), while `format_text_result` lists
  every match. Exit `0` can therefore still list an older
  `landed`/`in_progress` record that is this PR's own.
- **Item 1 stops on any unresolved status.** A `planned`/unrecognized
  match anywhere in the list stops the run on either exit code. This is
  stated as deliberately stricter than the tool.
- **Item 2 covers a blank remote `pr:`.** A `source=PR#<N>` match whose
  `pr:` is blank, `null`, or missing is put to the user: if yes, stop as a
  pending closeout PR; if no, treat it as other work; if unsure, stop.
- **Item 2 names the checkout commands:** `git fetch origin`, then
  `git checkout --detach origin/main` (or `git pull --ff-only` on `main`).
  If either refuses, stop; never stash, reset, or force.
- **Item 4 splits by exit code.** On exit `1`, pick a distinct slug. On
  exit `0`, keep the slug, with `rerun_of` set to the match the tool names
  in its "Non-blocking: most recent match (...)" line.
- **Mirrors updated:** Step 5's bullet and `closeout-workflow.md` (the
  fields-table row and the Commands list).
- **Copies regenerated:**
  - `lrh skills install --local --target all --source current-repo --force`;
  - the `claude-plugin` export, run from repo source.
- **Review:** a diff-mode self-review ran before the first push; see the
  `_IMPL_SELFREVIEW` record. Its findings were fixed before pushing.
- **PR:** #926 (commit `63566a33`).

# Validation

- `scripts/version tools`: Python 3.11.8, pip 23.2.1.
- `scripts/test`: 2858 tests OK, run before and again after the review
  fixes.
- `scripts/lint`: exit 0.
- `scripts/format --check --diff`: 337 files unchanged.
- `lrh validate`: 0 errors, plus 1 old warning on another work item.
- **Copies:**
  - `diff -r` of src against `.claude/skills/lrh-closeout` and
    `plugins/lrh/skills/lrh-closeout`: identical.
  - `diff -r -x SKILL.md` of src against the `.agents` and `.gemini`
    copies: identical.
  - Their `SKILL.md` bodies below the frontmatter are identical to src.
- `git grep -nE '^\s*grep -r' -- src/lrh/skills/lrh-closeout`: no output.
- **Gate regions:** the `git diff -U0` hunks fall outside both
  GATE-DEFINITION regions (`SKILL.md:501-547`,
  `closeout-workflow.md:279-286`).

# Follow-up

- Step 8's "Committed to `main`" wording does not mention a detached
  `origin/main` checkout. That is left to the closeout-placement work in
  PR #898 (`WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`).

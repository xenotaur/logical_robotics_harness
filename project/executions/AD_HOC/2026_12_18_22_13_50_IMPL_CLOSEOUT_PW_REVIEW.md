---
execution_id: 2026_12_18_22_13_50_IMPL_CLOSEOUT_PW_REVIEW
prompt_id: PROMPT(AD_HOC:IMPL_CLOSEOUT_PW_REVIEW)[2026-12-17T19:07:37+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_18_59_33_CLOSEOUT_PRIVATE_WORKTREE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/965
commit: 891786836de7fe6b2045bf4ee6501fb56c19f593
created_at: 2026-12-18T22:13:50+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/965
session_transcript: claude-app:ea575c0f-4b51-4e2b-9216-499cfdb514bf
---

# Summary

Answered five open review threads on PR #965: one from
`chatgpt-codex-connector` and four from `copilot-pull-request-reviewer`.
Copilot's review landed after the first confirm question, so its comments were
put to the human separately.

# Result

- **Hard-coded `--merge` on the PR route** (Codex, and Copilot's duplicate):
  fixed; the route now uses the project-standard merge mode, as `/lrh-land`
  Step 6 does.
- **Changed gate text could be re-stamped unseen**: fixed; Step B and
  `/lrh-land` Step 7 also run `check-staleness` from the preview's commit.
- **New reference's approval rules were unwatched**: fixed; three passages are
  marked and the file is in `DEFAULT_WATCHED_FILES` and both doc lists. A
  re-stamp now refuses until installed skills include the file.
- **Profile writes left in the session checkout**: fixed; a run that ends in a
  closeout writes the profile in the private worktree.
- `origin/main` (`4562bb40`) merged. `lrh-land/SKILL.md` conflicted with
  `WI-GATE-CONFIRM-RENDERING`; both added blocks are kept unchanged.

Human approvals: the merge-mode fix, then "Fix all three" for the other three.

# Validation

- `scripts/format --check --diff`: exit 0
- `scripts/lint`: exit 0
- `lrh validate --project-dir project`: 0 errors, 1 unrelated warning
- `scripts/test --log`: 3056 tests, OK
- Mirrors of `closeout-private-worktree.md` match source in all four trees.

# Follow-up

- `lrh-config-gates` and `lrh-config-skills` still describe a `tmp-<slug>`
  push flow.
- Their `SKILL.md` files carry gate markers but are not in
  `DEFAULT_WATCHED_FILES`; this predates PR #965.

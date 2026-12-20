---
execution_id: 2026_12_17_18_59_33_CLOSEOUT_PRIVATE_WORKTREE
prompt_id: PROMPT(WI-LRH-CLOSEOUT-PRIVATE-WORKTREE:CLOSEOUT_PRIVATE_WORKTREE)[2026-12-17T09:20:12+00:00]
work_item: WI-LRH-CLOSEOUT-PRIVATE-WORKTREE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/965
commit: 891786836de7fe6b2045bf4ee6501fb56c19f593
created_at: 2026-12-17T18:59:33+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-CLOSEOUT-PRIVATE-WORKTREE.md
session_transcript: claude-app:ea575c0f-4b51-4e2b-9216-499cfdb514bf
---

# Summary

Implements `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` (PR #965): `/lrh-land` Step 7 and
`/lrh-closeout` now commit closeouts in a private detached worktree from a freshly
fetched `origin/<base>` and push an explicit SHA, direct to the base branch unless
it requires a pull request (rulesets and classic protection both read first). The
shared procedure is the new `lrh-closeout/references/closeout-private-worktree.md`;
`/lrh-land` Step 7, `land-workflow.md`, `/lrh-closeout` Step 8, a dated
`PROP-LRH-LAND-EXECUTE` amendment, the permissions how-to, and the mirrors were
updated, and the carried-over wording fixes (premature merge reply, `mergeable`
check, re-stamp placement) were added.

# Result

Branch `xenotaur/feat/closeout-private-worktree`, merged with `origin/main` before
the push. The work was done from the approved `/lrh-execute` run plan with no
material divergence. One design change came out of review: the Step 2 re-stamp
preview digest cannot be reused for a post-merge stamp, so Step 7 runs a fresh dry
run in the worktree. A diff-mode self-review ran before the first push (see the
`_SELFREVIEW` record); its two P2 and cheap P3 findings were fixed.

# Validation

- `scripts/format --check --diff`: exit 0.
- `scripts/lint`: exit 0.
- `scripts/test`: 3044 tests OK (an earlier run failed 9 failures and 5 errors:
  mirror files that were mid-sync while the suite ran, and a test that looks up the
  `### Step 8 — Report and commit` heading, which I had renamed and then restored).
- `lrh validate --project-dir project`: 0 errors, 1 unrelated pre-existing warning
  (OWNER_NOT_IN_CONTRIBUTORS on WI-LRH-DURABLE-MANUAL-RUN-STATE).
- Mirrors: `.claude/skills` and `plugins/lrh/skills` byte-identical to
  `src/lrh/skills` for land, closeout and confirm-fixes; installer dry-run shows
  nothing out of date; the only `diff -r` difference is the pre-existing `agents/`
  directory that exists only in `src` and the plugin export.
- `lrh chain-defaults check-staleness`: reported after the commit; stale because
  gate-definition regions changed (expected, one re-grant).
- Throwaway-repo runs of the procedure: switched checkout between commit and push,
  non-fast-forward then rebase, rebase conflict then `git rebase --abort`, `mv` of an
  untracked record, worktree creation and removal, in a consumer-style repo with a
  bare remote. Protection read against this repo (direct), `psf/requests` and
  `python/cpython` (stop). Not exercised: the PR route against a real protected
  repository, and consumer permission prompts.

# Follow-up

- `lrh-config-gates` and `lrh-config-skills` still describe a `tmp-<slug>` flow.
- After merge, this PR's own closeout is the first real use of the new procedure.
- `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE` depends on this work item.

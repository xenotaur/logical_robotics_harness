---
resolution: completed
blocked_reason: null
blocked: false
id: WI-LRH-CLOSEOUT-PRIVATE-WORKTREE
title: Land closeout commits from a private worktree by SHA, direct to main unless the base requires a PR
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/lrh-land-execute/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - weaken_human_gate
acceptance:
  - /lrh-closeout and /lrh-land Step 7 make the closeout commit in a private detached worktree created from a freshly fetched origin/main (git fetch, then git worktree add --detach <path> origin/main), never in the session's own checkout, whether or not another worktree holds main
  - The post-merge closeout assessment (Steps 1-3 of /lrh-closeout) and every closeout edit, including a backfill execution record, run inside the private worktree, so records and work item state are read from main and never from the PR branch checkout
  - Before using the private worktree, the procedure looks in the session checkout for uncommitted closeout state; untracked execution records for the PR are moved (mv, so no copy remains) into the private worktree; a pending chain-defaults re-stamp is re-run against the private worktree as part of the Step 2 gate and never made in the session checkout; any other uncommitted tracked change stops the run and reports, because clearing it would need git restore or git checkout --, which this repo's permissions.deny blocks
  - The /lrh-land Step 2 text says where a chain-defaults re-stamp is committed (with the closeout commit, never on the PR branch)
  - Before pushing, the procedure records the closeout commit's SHA and checks that origin/main..<sha> contains only closeout commits and that they touch only the closeout paths, which are project/executions/**, project/work_items/**, project/workstreams/**, project/design/proposals/**, project/sessions/index.jsonl, and project/config/chain-defaults.yaml limited to a re-stamp or a condition change the human accepted in this run, plus the link repoints closeout makes when it moves a file (project/design/backlog.md, project/evidence/**, docs/**, limited to edited links)
  - A path outside that set stops the run and asks the human, who can approve it for this run and continue; the approval is not remembered for later runs
  - The default route is `git push origin <sha>:refs/heads/main`, a push of an explicit SHA and never of HEAD, so a checkout that moved between commit and push cannot change what is pushed
  - Before the default push, both kinds of base-branch protection are read, rulesets (rules/branches/<base>, which does not report classic protection) and classic protection (branches/<base> protection.enabled, then branches/<base>/protection for required_pull_request_reviews); when either requires a pull request, the closeout goes by the PR route instead of a direct push, so a bypass permission cannot silently skip the requirement
  - When protection cannot be determined (the rules cannot be read, or classic protection is enabled and its details cannot be read), the run stops and reports, with the PR route offered and no direct push
  - The PR route pushes the SHA to refs/heads/closeout-<slug>, opens a PR, and asks the human for a merge reply before running the SHA-locked `lrh vcs merge`; it does not add a verifier, a pre-authorization decision, or any new merge-gate semantics, and a records-only closeout PR gets no execution records of its own
  - The PR route checks the closeout PR's required checks and review threads and reports a failure or open finding instead of merging; a queued merge (exit 1) is waited on until MERGED; a declined or ambiguous reply leaves the PR open and the worktree in place and reports both; an existing closeout-<slug> branch is never rebased onto or overwritten, the run stops and reports
  - A server rejection for protection (GH006 or GH013) takes the PR route; a harness or classifier denial stops the run and reports to the human with the PR route offered, with no retry under another spelling; a plain non-fast-forward rejection of the direct push to main is handled by fetching, rebasing the commit in the private worktree and re-running the check, not by a PR, keeping the existing safeguards in land-workflow.md (check ancestry against the branch point captured when the worktree was created, and on a rebase conflict run git rebase --abort and stop)
  - The private worktree is removed (without --force) only after the push is confirmed; if the push never succeeds it is left in place and its path is reported
  - No local branch is created or deleted, so nothing in the procedure touches the project's permissions.deny list (git branch -D, -d, force push)
  - The Step 7 anti-pattern paragraph and the Main-worktree-lock rows in land-workflow.md are updated to match, and PROP-LRH-LAND-EXECUTE gets a dated amendment note rather than a rewrite, covering both places that still describe the tmp-branch flow (the numbered list in its Context and the Decision 3 table)
  - Every lrh-closeout statement that closeout commits are made on or pushed to main directly (the Step 8 commit instruction and reported SHA, the quality-checklist item about committing to main, and the line saying it opens no branch or PR) is amended to describe the two routes, and the skill gains the push step it does not have today
  - A premature merge reply (one that arrives before the Step 6 summary is presented) is non-authorizing, and the mergeable/mergeStateStatus check precedes any reading of "no checks reported" as CI silence in confirm-fixes-workflow.md and land Steps 5 and 6, with a CONFLICTING PR as stop-and-report (carried over from the abandoned WI-LRH-LAND-WORDING-AND-CLOSEOUT-PR; verify each is still absent from origin/main before editing)
  - The location chosen for the private worktree is tested for permission prompts and stray untracked files in this repo and in a consumer-style repo, and the choice is recorded in the skill text
  - .claude/skills mirrors are byte-identical to src/lrh/skills; .agents/skills and .gemini/plugins/lrh/skills are regenerated via lrh skills install without --force clobbering other locally modified skills (check with --dry-run first); the committed plugins/lrh/skills tree is regenerated with `lrh skills export --target claude-plugin --source current-repo --out .`, which tests/packaging_tests/skills_claude_plugin_sync_test.py requires
  - docs/how-to/project-setup/claude-code-permissions.md notes that the deny rules live in this repo's .claude/settings.json and are not installed into consumer repos, and its paragraph describing the detached-HEAD closeout (git checkout --detach, git push origin HEAD:main, git checkout of the PR branch) is rewritten for the private worktree procedure
  - lrh chain-defaults check-staleness output is reported, and scripts/test, scripts/lint, scripts/format --check --diff and lrh validate are all clean
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/skills/lrh-land/SKILL.md
  - src/lrh/skills/lrh-land/references/land-workflow.md
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/lrh-confirm-fixes/references/confirm-fixes-workflow.md
  - project/design/proposals/adopted/lrh-land-execute/00_proposal.md
  - docs/how-to/project-setup/claude-code-permissions.md
  - .claude/skills/lrh-land/
  - .claude/skills/lrh-closeout/
  - .claude/skills/lrh-confirm-fixes/
  - .agents/skills/
  - .gemini/plugins/lrh/skills/
  - plugins/lrh/skills/
---

## Summary

Replace the `/lrh-land` Step 7 main-worktree-lock workaround (detach, commit,
`git push origin HEAD:main`, check out the PR branch) with a procedure that
commits in a private worktree and pushes an explicit SHA. Direct push to `main`
stays the default; a closeout PR is the route only where the base branch
requires one. This supersedes the closeout-PR-by-default plan.

## Problem / Context

Three questions were designed together in a `/lrh-design` pass on 2026-12-11,
from origin/main at that date.

**The shipped detached-HEAD push can push the wrong commits.** `git push origin
HEAD:main` pushes whatever is checked out at push time. In a throwaway
repository, a checkout switched after the closeout commit made the push send
an unrelated, unreviewed commit to `main` and leave the closeout behind. That
happens only when the branch switched to descends from current `main`
(otherwise the push is rejected as non-fast-forward). No real incident is
recorded, but a downstream repo (LCATS) did report a worktree's branch
changing between turns. The earlier draft that returned to
`git push origin tmp-<slug>:main` avoids that, but still loses the closeout
(silently "up to date") if the checkout switches before the commit lands, and
it needs `git branch -D`, which this repo's `permissions.deny` blocks. Both
hazards disappear if the commit is made in a worktree the session never
switches, and pushed by SHA.

**The case for closeout-PR-by-default has weakened.** Closeout PRs appear from
2026-09-20 (#675, #679) through 2026-10-08 (#789), because some sessions had
direct pushes to `main` denied. The denials were intermittent, not total: 66
closeout commits still went direct between the merges of #699 and #789, and
about 100 have gone direct since. A denial can still happen, which is why one
stops the run with the PR route offered. Claude Code's current permission documentation lists
pushing to any branch of the working repository, the default branch included,
as allowed in auto mode, while `permissions.deny` and the remote's own
protection still apply
(https://code.claude.com/docs/en/permission-modes). `main` on this repository
and on LCATS has `deletion`, `non_fast_forward` and `copilot_code_review`
rules and no `pull_request` rule; classic branch protection is off on both.
Closeout PRs also drew bot review threads and follow-on records (#706, #729,
#740).

**Protected repos still need an answer.** With a pull-request requirement,
whether a `pull_request` ruleset rule or classic branch protection, a direct
push either fails or, for a bypass actor, silently skips it. The ruleset
endpoint does not report classic protection (on 2026-12-12 `python/cpython` and
`psf/requests` had classic protection enabled and returned no rules). So the
procedure reads both first and routes to a PR, and stops when protection cannot
be determined, because a bypass push would succeed without any server
rejection to react to. Because the PR route is the exception, it keeps the existing per-PR human merge reply and needs no
verifier and no new decision. If a repo with a PR rule and zero required
approvals makes the extra reply costly, the abandoned verifier work
(`WI-LRH-CLOSEOUT-PR-VERIFIER`, PR #710) can be revisited.

Sources checked for the design: git-checkout's detached-HEAD section (commits
made on a detached HEAD are eventually garbage collected unless a reference is
created), git-gc (`gc.reflogExpireUnreachable` defaults to 30 days),
git-worktree (a branch checked out in one worktree cannot be checked out in
another by default), GitHub's ruleset documentation (bypass actors can skip
the rules).

Prior art check:

- **Duplication:** none. Nearest are `lrh vcs merge` (merges only) and the
  unmerged `lrh branches survey` (PR #700, report-only local branch survey),
  which is not needed here because no local branch is created.
- **Demand:** `WI-LRH-LAND-WORDING-AND-CLOSEOUT-PR`, `WI-LRH-CLOSEOUT-PR-VERIFIER`
  and `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE` partly covered this; the
  first two are abandoned in favor of this item and the third is narrowed.

## Scope

- Step 7 of `/lrh-land`, the Main-worktree-lock rows of `land-workflow.md`,
  and the matching text in `/lrh-closeout`.
- The base-protection read that picks the route.
- The two carried-over wording fixes and the re-stamp placement note.
- A dated amendment note on `PROP-LRH-LAND-EXECUTE` Decision 3.
- Mirror sync and installer regeneration.

## Required Changes

- Rewrite the Step 7 procedure and the Main-worktree-lock rule as the
  sequence the acceptance criteria describe (fetch and create the worktree,
  make the closeout there, check the commit, read protection and choose the
  route, push, remove the worktree), placing the shared procedure in one skill reference and pointing to it from the other skill.
- Mark every touch of a `GATE-DEFINITION` region and treat it as a
  gate-semantics change; the Step 7 anti-pattern paragraph is inside one.
  Editing marked regions invalidates stored skip-consent (one re-grant).
- Add the amendment note to `PROP-LRH-LAND-EXECUTE` Decision 3.
- Re-read origin/main before editing; this repo moves quickly.

## Non-Goals

- No verifier, no `DEC-DERIVATIVE-PR-MERGE-PREAUTHORIZATION`, no change to
  `DEC-AGENT-EXECUTED-MERGE-GATE` or to per-PR merge authorization.
- No `tmp-branch` create, search or destroy commands.
- No new `lrh` subcommand for the push, so users' own `git push` permission
  rules keep applying.
- No change to the `permissions.deny` list.
- No new chain-defaults or agent-config field.

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- scripts/test
- scripts/lint
- scripts/format --check --diff
- lrh validate
- lrh chain-defaults check-staleness --confirmed-commit <confirmed_commit> --project-root .
- diff -r src/lrh/skills/lrh-land .claude/skills/lrh-land
- diff -r src/lrh/skills/lrh-closeout .claude/skills/lrh-closeout
- diff -r src/lrh/skills/lrh-confirm-fixes .claude/skills/lrh-confirm-fixes
- Exercise the procedure against throwaway local repositories: a switched
  checkout between commit and push, a rejected non-fast-forward, and a
  remote with a `pull_request` rule where possible.

## Risk Notes

- Editing marked regions invalidates stored `skip_if_opted_in` consent (one
  re-grant per user).
- The private worktree's location may trigger permission prompts or leave
  untracked files; Claude Code lists its own worktrees under `.claude/worktrees/`
  as exempt from protected-path checks, but a worktree created by hand there is
  untested, and `.claude/worktrees/` is not in this repository's `.gitignore`.
- `git worktree remove` before a successful push would strand the commit
  outside any reflog; the procedure removes only after the push is confirmed.
- A harness denial can still occur on any push; the procedure must report it
  rather than work around it.
- `.agents/` and `.gemini/` copies differ from the source in frontmatter;
  regenerate with the installer, using `--dry-run` first because `--force`
  overwrites every locally modified skill for the target.

# Closeout from a Private Worktree

How `/lrh-closeout` and `/lrh-land` Step 7 get closeout commits onto the base
branch. This is the one copy of the procedure: `/lrh-closeout` Steps 5-8 and
`/lrh-land` Step 7 both point here, and `/lrh-land/references/land-workflow.md`
keeps only a summary row.

Source: `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` (design pass of 2026-12-11,
amending `PROP-LRH-LAND-EXECUTE` Decision 3). It replaces the earlier
"detach, commit, `git push origin HEAD:main`, check out the PR branch" flow.

## Why a private worktree and an explicit SHA

`git push origin HEAD:main` pushes whatever is checked out at push time. In a
throwaway repository, a checkout that moved between the closeout commit and the
push (to a branch descending from current `main`) pushed an unrelated,
unreviewed commit to `main` and left the closeout behind. Making the commit in
a worktree the session never switches, and pushing its SHA, removes both
failure modes. It also needs no local branch, so nothing in the procedure
touches the project's `permissions.deny` list (`git branch -D`/`-d`, force push,
`git reset --hard`, `git checkout --`, `git restore`).

## Summary

1. Fetch, then create a private detached worktree at `origin/main`.
2. Move uncommitted closeout state into it.
3. Run the closeout assessment and every edit inside it.
4. Commit there, record the SHA, check the range and the paths.
5. Read base-branch protection and pick the route.
6. Direct route: `git push origin <sha>:refs/heads/<base>`. PR route: push the
   SHA to `refs/heads/closeout-<tag>`, open a PR, merge it on a human reply.
7. Remove the worktree only after the push is confirmed.

`<base>` is the PR's base branch (`gh pr view <pr-url> --json baseRefName`), or
the default branch when closeout runs with no PR. `<tag>` is `pr-<N>` for a PR
and the lowercased target ID for a WI or WS target. Only the working directory
carries from one Bash call to the next, never a shell variable, so write the
worktree's absolute path out literally. After creating it, `cd <path>` as its own
call and run the plain `git ...` commands below from inside it (a `git -C <path>`
form would not match this project's `git fetch *` / `git push *` allow rules);
`cd` back to the session checkout for Step H. If the harness resets the working
directory between calls (a worktree outside the session's folders, or a
subagent), fall back to `git -C <path> ...` and expect a permission prompt.

## Step A: create the worktree

```bash
git fetch origin <base>
git worktree add --detach "$(git rev-parse --show-toplevel)-closeout-<tag>" origin/<base>
```

Run it from the session checkout (`git worktree add` and `git worktree remove` are
not in this project's allow list, so default permission mode may prompt; approve
them). Do this whether or not another worktree
holds `<base>`: the session checkout is never switched, so there is no
checkout-away step and no case where the push depends on what is checked out.
Then, from inside the new worktree, capture the branch point to its own git
directory (resolved with `git rev-parse --git-dir`, because `.git` is a pointer
file in a worktree and not a directory; the file goes away with the worktree):

```bash
git rev-parse origin/<base> > "$(git rev-parse --git-dir)/lrh-closeout-base-<tag>"
```

<!-- GATE-DEFINITION -->
If `git worktree add` fails because the path exists, stop and report: it is
either a previous run's worktree (check `git worktree list`, and whether its
commit was pushed, before anything is removed) or an unrelated directory.
<!-- /GATE-DEFINITION -->

**Location.** The path is a sibling of the session checkout. For a Claude
desktop session the checkout is `<repo>/.claude/worktrees/<name>`, so the
worktree lands in the app's own ignored `.claude/worktrees/` folder; for a
normal checkout it lands in the parent directory, outside the repository. Tested
in this repository (a desktop worktree) and in a throwaway consumer-style
repository (bare remote, no `.claude/` ignore entry): creation and removal
raised no prompt here (observed under auto mode) and left the session checkout's `git status` clean in
both. Rejected: `<toplevel>/.claude/worktrees/closeout-<tag>`. In a repository
without an exclude entry for it, the session checkout shows `?? .claude/` while
the worktree exists, and a `git add -A` in that checkout embedded the worktree
as a gitlink in a commit. Not tested: a consumer repository's own permission
rules in default mode; if creating the worktree prompts there, approve it.

## Step B: move uncommitted closeout state

Before using the worktree, look in the session checkout (`git status --short`):

- **Untracked execution records for this PR** (`project/executions/**`): move
  them with `mv` into the same relative path in the private worktree, so no
  copy remains.
  <!-- GATE-DEFINITION -->
- **An accepted profile write** (`project/config/chain-defaults.yaml`: a
  first-encounter profile, or a condition change the human accepted in this
  run): write it in the private worktree, before any re-stamp, never in the
  session checkout. If the session checkout already holds a new, untracked
  profile, move it across with `mv` like the records above. A first-encounter
  profile has no earlier preview (there was no file to plan against): after
  writing it, run `lrh chain-defaults restamp --project-root <path> --dry-run`,
  show the output, and ask before stamping with that run's digest.
- **A pending chain-defaults re-stamp**: never stamp in the session checkout.
  A gate showed a preview before the merge (`restamp --dry-run --format json`
  at `/lrh-land` Step 2, or with the Step 6 summary when a profile update was
  offered there). It is informational only: the plan digest covers the new
  stamp commit (HEAD), and the worktree's HEAD is the post-merge
  `origin/<base>`, so its digest can never be reused. At closeout, in the
  private worktree:
  1. Run a fresh
     `lrh chain-defaults restamp --project-root <path> --dry-run --format json`
     and compare it with the latest preview: the same `stale_files` (path and
     category) and the same fingerprint `entries` (`name`, `comparison` **and
     the `fingerprint` hash**; the text output prints no hashes, so it cannot
     show a second change to the same installed skill). A different commit,
     time and digest are expected.
  2. Run `lrh chain-defaults check-staleness --confirmed-commit <the preview's
     new_confirmed_commit> --project-root <path> --format json`, which compares
     gate regions between the preview's commit and the worktree's HEAD. Exit
     `0` or `1` is a result; only exit `2` is a failure. A file with category
     `gate_definition_changed` or `unverifiable` changed, or cannot be checked,
     since the preview. Other categories belong to installed copies outside the
     repository, which the fingerprint hashes above cover.
  3. With no such file and no other difference, proceed with `--expect-digest
     <the fresh run's plan_digest>` and commit the re-stamp with the closeout
     commit. Otherwise it is a material divergence: show it and ask. If
     `restamp` fails or `check-staleness` exits `2`, stop and report.

  A re-stamp already written into the session checkout is an uncommitted
  tracked change, covered by the next bullet.
  <!-- /GATE-DEFINITION -->
  <!-- GATE-DEFINITION -->
- **Any other uncommitted tracked change** (modified, deleted or staged): stop
  and report. Clearing it would need `git restore` or `git checkout --`, which
  this repository's `permissions.deny` blocks.
- **Unrelated untracked files** (a skill directory, a scratch file) are not
  closeout state. Leave them; they cannot block anything because the session
  checkout is never switched.
<!-- /GATE-DEFINITION -->

## Step C: assess and edit inside the worktree

The closeout assessment (`/lrh-closeout` Steps 1-3), every edit, `lrh prompt`
commands, `lrh sessions closeout-sync`, `lrh validate`, and any backfill record
run with the private worktree as the project root (`--project-root <path>`).
Records and work item state are therefore read from the base branch, never from
the PR branch checkout.

## Step D: commit, record the SHA, check the range

<!-- GATE-DEFINITION -->
Stage by explicit path (never `git add -A` or `git add .`), commit, and record
the SHA. Then fetch again and check, before any push:

```bash
git fetch origin <base>
git rev-parse HEAD
git log --format='%h %s' origin/<base>..<sha>
git diff --name-only --no-renames origin/<base>...<sha>
```
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
- The log must list only this run's closeout commit(s).
- Every path must be in the **closeout set**: `project/executions/**`,
  `project/work_items/**`, `project/workstreams/**`,
  `project/design/proposals/**`, `project/sessions/index.jsonl`, and
  `project/config/chain-defaults.yaml` limited to a re-stamp or to a condition
  change the human accepted in this run; plus the link repoints closeout makes
  when it moves a file (`project/design/backlog.md`, `project/evidence/**`,
  `docs/**`, limited to edited links).
- A path outside that set stops the run and asks the human. The human can
  approve it for this run and continue; the approval is not remembered.
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
Re-run this check after any rebase.
<!-- /GATE-DEFINITION -->

## Step E: read base-branch protection and pick the route

<!-- GATE-DEFINITION -->
Read both kinds. The ruleset endpoint does not report classic protection (on
2026-12-12 `python/cpython` and `psf/requests` had classic protection enabled and
returned no rules).

```bash
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
gh api "repos/$repo/rules/branches/<base>" --jq '[.[].type] | join(",")'
gh api "repos/$repo/branches/<base>" --jq '.protection.enabled'
gh api "repos/$repo/branches/<base>/protection" --jq '.required_pull_request_reviews != null'
```

The third call is needed only when the second prints `true`.

| Reading | Route |
|---|---|
| Rules list contains `pull_request` | PR route |
| Classic protection enabled and the third call prints `true` | PR route |
| Rules list has no `pull_request`, and classic protection is not enabled (`false`) | direct route |
| Classic protection enabled and the third call prints `false` | direct route |
| A read fails (the rules call, the branch call), or classic protection is enabled and its details cannot be read | **stop and report**, offer the PR route, no direct push |

A required-status-checks rule with no pull-request requirement also takes the
direct route here: a non-bypass push is then rejected by the server (`GH006` or
`GH013`, handled in Step F), but a bypass actor's push skips those checks without
any rejection, so this reading cannot protect against that case.

Unreadable classic details are the usual case for a non-admin on a protected
repository. Stop there rather than guess: a bypass-permitted push would succeed
without any server rejection to react to, skipping the requirement silently.

## Step F: direct route

```bash
git push origin <sha>:refs/heads/<base>
```

Push the explicit SHA, never `HEAD`. Do not ask the human again: Step 6 of
`/lrh-land` (or Step 4 of `/lrh-closeout`) already approved the closeout, and
the range and path checks above are the guard. Confirm with
`git fetch origin <base>` and `git merge-base --is-ancestor <sha> origin/<base>`.

| Outcome | Action |
|---|---|
| Rejected as non-fast-forward | An unrelated commit landed on `<base>` concurrently. `git fetch origin <base>`, then `git merge-base --is-ancestor "$(cat "$(git rev-parse --git-dir)/lrh-closeout-base-<tag>")" origin/<base>` as two separate commands. If it reports an ancestor, `git rebase origin/<base>`, recompute the SHA, re-run Step D, and push again. If the rebase stops on a conflict, run `git rebase --abort`, leave the worktree in place, and stop and report the conflicting files. If the ancestry check reports false, stop and report instead of rebasing against unrelated history. This is not a PR case and not a policy block. |
| Server rejection naming protection (`GH006` or `GH013`) | Take the PR route with the same SHA. |
| Harness or classifier denial (the call was refused before it launched) | Stop and report to the human, with the PR route offered. Do not retry under another spelling, split or chained. First check whether any command in the call matches `permissions.deny`; if so it is a real block. |
| Any other failure | Stop and report; leave the worktree in place. |

<!-- /GATE-DEFINITION -->

## Step G: PR route

<!-- GATE-DEFINITION -->
```bash
git ls-remote --exit-code --heads origin closeout-<tag>
```

If that exits `0`, a `closeout-<tag>` branch already exists: never rebase onto
it or overwrite it; stop and report. If it exits anything other than `0` or `2`
(for example `128`, a network or access failure), stop and report too. Only exit
`2` (no such branch) continues:

```bash
git push origin <sha>:refs/heads/closeout-<tag>
gh pr create --base <base> --head closeout-<tag> --title "chore(closeout): <summary> (PR #<N>)" --body-file <file>
```
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
- Check the closeout PR's required checks and review threads
  (`/lrh-confirm-fixes/references/confirm-fixes-workflow.md`, bounded
  background-poll wait). A failing check or an open finding is reported, not
  merged over.
- Present the exact
  `lrh vcs merge <closeout-pr-url> <project-standard-merge-mode-flag> --match-head-commit <sha>`
  command, choosing the mode flag (`--merge`, `--squash` or `--rebase`) this
  project treats as standard, as `/lrh-land` Step 6 does (a repository may allow
  only some of them), and ask the human for a merge reply. Authorization is per PR: the
  reply that merged the PR being landed does not cover this one. Classify the
  reply as `/lrh-land` Step 6 does (execute, wait, ambiguous).
  <!-- /GATE-DEFINITION -->
  <!-- GATE-DEFINITION -->
- Exit `1` (queued) is waited on until the PR reads `MERGED`.
- A declined or ambiguous reply leaves the PR open and the worktree in place;
  report both the PR URL and the worktree path.
- This route adds no verifier, no pre-authorization decision and no new merge
  semantics. A records-only closeout PR gets no execution records of its own.

## Step H: remove the worktree

Only after the push is confirmed (Step F's ancestry check, or the closeout PR
reading `MERGED`), and from the session checkout, not from inside the worktree:

```bash
git worktree remove <path>
```

Never pass `--force`. If it refuses, report why. Removing a worktree whose
commit was never pushed leaves that commit unreferenced and eventually
garbage-collected, so if the push never succeeds the worktree stays and its
path is reported. No local branch is created or deleted at any point.
<!-- /GATE-DEFINITION -->

# Branch protection for repositories that use the LRH skills

This page is for a maintainer who wants GitHub itself to enforce review and CI
on the base branch, and who wants to know how `/lrh-land` and `/lrh-closeout`
behave when it does.

**Protection is a recommendation, not a requirement.** Most repositories that
run `lrh skills install` have no protection on their default branch, and the
skills work there unchanged. Nothing below needs to be done for them to work.
The skills never create, change or remove a repository setting; you apply
protection yourself, in GitHub.

## What the skills do on their own

The skills ship to every repository, so they cannot assume a setting exists.
Two things stay the same either way:

- **Merging a pull request always needs a live reply from you.** `/lrh-land`
  Step 6 presents a SHA-locked `lrh vcs merge ... --match-head-commit <sha>`
  command and runs it only after an in-session reply. Branch protection does
  not replace that reply, and the reply does not replace protection.
- **Closeout reads the base branch's protection before it writes to it.** It
  never assumes either answer.

## How closeout reaches the base branch

After the PR merges, `/lrh-closeout` (and `/lrh-land` Step 7) commit the
execution records, the work-item resolution and the chain-defaults re-stamp.
They do this in a private detached worktree, then read protection and choose a
route. The full procedure is
`src/lrh/skills/lrh-closeout/references/closeout-private-worktree.md` (Step E
onward); this page only explains what you will see.

The skill reads both kinds of protection, because they are reported by
different endpoints. The rules endpoint does not report classic protection (on
2026-12-12 two large public repositories with classic protection returned no
rules from it), so the skill makes the classic calls as well:

```bash
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
gh api "repos/$repo/rules/branches/<base>" --jq '[.[].type] | join(",")'
gh api "repos/$repo/branches/<base>" --jq '.protection.enabled'
gh api "repos/$repo/branches/<base>/protection" --jq '.required_pull_request_reviews != null'
```

The third call runs only when the second prints `true`. You can run the same
commands to see what your repository would produce.

| What the skill reads | Route |
|---|---|
| A ruleset rule of type `pull_request` | **Closeout PR**, merged after your reply |
| Classic protection that requires pull request reviews | **Closeout PR**, merged after your reply |
| No `pull_request` rule and no classic protection | **Direct push** of the closeout commit, by explicit SHA |
| Classic protection without a pull-request requirement | **Direct push** |
| A read fails, or classic protection exists but its details cannot be read | **Stop and report**; the closeout PR is offered and nothing is pushed |

The last row is the usual result for a non-admin on a protected repository:
classic protection details need elevated permissions to read.

**Direct route.** The skill pushes the exact commit
(`git push origin <sha>:refs/heads/<base>`), never `HEAD`, and confirms it
landed. If another closeout landed first, the push is rejected as
non-fast-forward; the skill fetches, checks that its starting point is still an
ancestor of the base, rebases, re-checks the changed paths and pushes again (on a
rebase conflict it stops and reports). If the server
rejects the push for protection (`GH006` or `GH013`), the skill switches to the
closeout PR with the same commit. If the harness or permission system refuses the
push before it launches (a host-level denial the skill cannot see into), the
skill stops and reports to you, offers the closeout PR, and does not retry the
push in another form.

**Closeout-PR route.** The skill pushes the commit to a `closeout-<tag>`
branch, opens a PR, waits for its required checks, and presents the merge
command for a separate reply. Authorization is per PR: your reply that merged
the PR being landed does not cover the closeout PR. A required check that fails
is reported, not merged over.

### Why a bypass permission does not make a direct push appropriate

A ruleset can list users, roles, teams or GitHub Apps that may bypass it. If
you are on that list, a direct push to a branch that requires pull requests
would succeed, with no server rejection at all. That is the problem: a
bypass-permitted push skips the requirement silently, and the skill has nothing
to react to. The skill therefore decides from the rules, not from whether you
could get past them. A repository that requires pull requests gets a closeout
PR even when you could bypass it. Listing yourself as a bypass actor is fine
for emergencies; it is not how routine closeouts should reach the branch.

The same limit applies in the other direction. A `required_status_checks` rule
with no `pull_request` rule takes the direct route, because the skill reads no
pull-request requirement. A non-bypass push is then rejected by the server and
handled as above, but a bypass actor's push goes through unchecked. If you want
every closeout to pass CI, require pull requests too.

## Recommended setup, if you want it

A ruleset on the default branch that requires pull requests and passing checks
gives you the platform-side enforcement. The steps below are a sketch; check
GitHub's current screens against the pages cited at the end.

1. **Check your plan.** Rulesets are available in public repositories on every
   plan, and in private repositories only on GitHub Pro, Team or Enterprise
   Cloud. On a free private repository you cannot use them. Classic branch
   protection is split the same way. If your plan does not allow either, skip
   the setup: the skills' own gates still apply.
2. **Create a branch ruleset** (repository Settings, then Rules, then
   Rulesets) that targets the default branch.
3. **Require a pull request before merging.** The pull request must be opened;
   it does not have to be approved. Set the required approvals to zero if you
   work alone: GitHub then keeps the pull-request record without gating on a
   reviewer. Add approvals when you have someone to give them.
4. **Require status checks to pass.** Add the checks that matter (see the next
   section). Choosing "up to date before merging" (strict) requires the branch
   to be up to date with the base branch before it merges, which can mean more
   CI runs; leaving it off (loose) needs fewer runs, but checks can fail after
   the merge if the change is incompatible with the newer base.
5. **Block deletion and non-fast-forward pushes** of the branch. This repository
   does the same, plus a Copilot code review rule.
6. **Decide on a bypass list.** A solo maintainer who wants to keep an escape
   hatch can list their own role as a bypass actor. Prefer none, or a
   narrow list, and prefer leaving routine work on the PR route. GitHub lets you
   restrict a bypass actor to "For pull requests only": that actor must then
   open a pull request, which leaves a trail in the pull request and the audit
   log, and can still choose to bypass protections when merging it. This keeps
   the escape hatch without allowing silent direct pushes.

This repository's own `main` has rulesets for deletion, non-fast-forward and
Copilot review only. It has no `pull_request` rule and no required status
checks, so its closeouts take the direct route.

### Required status checks

Pick the checks that already run on pull requests and fail for real reasons.
In this repository those are `Check workflow files`, `coverage`,
`installed-wheel-smoke`, `lint` and `tests`.

Three behaviors from GitHub's documentation catch people out:

- A required check must have completed successfully in the repository during
  the past seven days.
- A workflow that is skipped by path filtering, branch filtering or a commit
  message leaves its checks in a pending state, which blocks merging. Do not
  require a workflow that can be skipped.
- Renaming a check is a risk you should plan for. GitHub's pages do not
  describe renames, so this is our inference from the two points above, not a
  documented statement: a ruleset that still requires the old name can be left
  waiting on a check that nothing reports any more, and every PR then waits.
  Update the ruleset in the same change as the rename, and confirm on a test PR
  that the new name appears as required.

## Auto-merge is an opt-in you make outside the skills

GitHub can merge a pull request on its own once all required reviews and checks
pass. It takes two steps. First, auto-merge must be enabled for the repository;
that only makes the option available. Then someone with write access enables it
on each pull request, in the web page or with the GitHub CLI's
`gh pr merge --auto`, which merges the PR only after the necessary requirements
are met. The option appears only on pull requests that cannot yet be merged,
for example while required checks are still running. Auto-merge is available on
public repositories on every plan and on private repositories on Pro, Team and
Enterprise.

The LRH skills never enable it, either for the repository or for a pull request,
and never pass `--auto`. If you or an agent turns it on for a PR, that PR can
merge as soon as its requirements are met, without the live in-session reply
that `/lrh-land` otherwise waits for. That is a real trade-off, and only you can
make it: it speeds up routine changes and removes the human checkpoint on them.
Leave it off for repositories where that checkpoint matters.

## Sources

Checked on 2026-12-21. Every claim above that is not about LRH's own behavior
comes from these pages:

- [About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets):
  plan availability, bypass actors, how rulesets layer with classic protection.
- [Creating rulesets for a repository](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository):
  the bypass list and its "For pull requests only" option.
- [Available rules for rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets):
  pull request rule, required approvals (including zero), required status
  checks, strict and loose.
- [Troubleshooting required status checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks):
  the seven-day rule, skipped workflows, and plan availability of classic
  protected branches.
- [Automatically merging a pull request](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/automatically-merging-a-pull-request):
  what auto-merge does, plan availability, where the option appears.
- [`gh pr merge`](https://cli.github.com/manual/gh_pr_merge): the `--auto` flag.

GitHub's plans and screens change. If a statement here no longer matches the
documentation, trust the documentation and update this page.

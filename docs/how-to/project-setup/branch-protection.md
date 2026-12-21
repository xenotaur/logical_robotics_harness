# Branch protection for repositories that use the LRH skills

Use this page to decide whether to add branch protection to a repository that
runs the LRH skills, to set it up, and to know what `/lrh-land` and
`/lrh-closeout` do on a protected or an unprotected base branch.

Protection is a recommendation, not a requirement. **Do not assume your
repository is protected: many are not, and the skills are built to work there.**
This repository's own `main` has no pull-request rule and no required-checks
rule (see [this repository](#this-repository)).

## Short version

- With no pull-request requirement on the base branch, closeout commits go
  straight to it by explicit SHA, with no extra question to you.
- With one, closeout goes through a small closeout PR, and the skill asks you
  for a merge reply on that PR. Each PR needs its own reply.
- If the skill cannot read the protection settings, it stops and reports. It
  never guesses and never pushes directly in that case. It also stops and
  reports in a few other cases, listed under the direct and PR routes below.
- The skills never change repository settings. You apply any protection
  yourself.

## 1. What the skills do on each kind of base branch

`/lrh-closeout` (and `/lrh-land` Step 7, which uses the same procedure) commits
the closeout in a private worktree and pushes an explicit SHA, never `HEAD`.
Before it pushes, it reads the base branch's protection in two places, because
GitHub reports them separately: rulesets, and classic branch protection. The
ruleset endpoint does not report classic protection.

```bash
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
gh api "repos/$repo/rules/branches/<base>" --jq '[.[].type] | join(",")'
gh api "repos/$repo/branches/<base>" --jq '.protection.enabled'
gh api "repos/$repo/branches/<base>/protection" --jq '.required_pull_request_reviews != null'
```

The third call only matters when the second prints `true`. You can run these
yourself to see what the skills will see. `<base>` is the PR's base branch (or
the default branch when closeout runs with no PR), and `<tag>` below is `pr-<N>`
for a PR, or the lowercased work item or workstream ID for those targets. The
route is then:

| What the skill reads | Route |
|---|---|
| The rules list contains `pull_request` | PR route |
| Classic protection is enabled and requires pull-request reviews | PR route |
| No `pull_request` rule, and classic protection is off | Direct route |
| Classic protection is on but does not require pull-request reviews | Direct route |
| A read fails, or classic protection is on and its details cannot be read | Stop and report; the PR route is offered; no direct push |

Unreadable classic details are the usual case for a non-admin on a protected
repository. The skill stops there on purpose: a push that your account is
allowed to bypass would succeed with no server rejection to react to, silently
skipping the requirement.

**Direct route.** `git push origin <sha>:refs/heads/<base>`. The closeout was
already approved in the `/lrh-land` Step 6 reply (or `/lrh-closeout` Step 4), so
it does not ask again. A plain non-fast-forward rejection (someone else pushed)
is handled by rebasing the closeout commit and pushing again. A server rejection
that names protection (`GH006` or `GH013`) switches to the PR route with the
same SHA. If the harness or permission classifier refuses the push before it
launches, the skill stops and reports to you, offers the PR route, and does not
retry the push under another spelling. It also stops, and asks you, if the
closeout touches a path outside the set of paths closeout is allowed to change
(execution records, work items, workstreams, design proposals, the session
index, and a chain-defaults re-stamp).

**PR route.** First the skill checks whether a `closeout-<tag>` branch already
exists on the remote; if one does, or the check itself fails, it stops and
reports rather than rebasing onto or overwriting it. Otherwise it pushes the SHA
to `closeout-<tag>`, opens a PR, checks
its required checks and review threads, and reports any failure or open finding
instead of merging over it. It then shows the exact `lrh vcs merge` command,
locked to the head SHA, and asks you for a merge reply. Authorization is per PR:
your reply that merged the PR being landed does not cover the closeout PR.
`lrh vcs merge` merges once after your reply and has no auto-merge option.

## 2. Why a bypass permission does not make a direct push appropriate

A bypass permission lets your account push past a rule. It does not remove the
rule's purpose, and the skills are written with that in mind:

- The route table above has no input for "I could bypass this". A `pull_request`
  rule sends closeout down the PR route whether or not you personally could skip
  it.
- For a rule that requires only status checks (no pull request), the direct
  route is chosen. A non-bypass push is then rejected by the server and falls
  back to the PR route. A bypass actor's push is **not** rejected, so it skips
  those checks silently, and the skill's read cannot protect against that case.
- GitHub's ruleset bypass list lets you choose who may bypass: repository
  admins, organization owners and enterprise owners, the maintain or write role,
  teams, GitHub Apps and Dependabot. A bypass actor can also be restricted so
  they must open a pull request, which keeps a trail in the pull request and
  the audit log. If you want the platform to hold everyone to the same flow,
  use that option instead of a plain bypass.

## 3. A reasonable setup

Skip all of this if you only want the skills to work; they already do. Add the
following if you also want GitHub to enforce review and CI.

**Use a ruleset, or classic branch protection, but know both apply.** GitHub
says the two work alongside each other, that all applicable rules are enforced,
and that where the same rule differs the most restrictive version applies.
Multiple rulesets can apply to one branch at once; only one classic rule does.

**Pull-request rule.** The ruleset rule is named "Require a pull request before
merging". Its options include dismissing stale approvals on new commits,
requiring review from code owners, and requiring all conversations to be
resolved.

**Required status checks.** The ruleset rule is named "Require status checks to
pass before merging". Details GitHub documents:

- A required check must have completed successfully in the chosen repository
  during the past seven days before it can be selected.
- If a check and a commit status share a name, both must pass.
- A required check whose workflow is skipped by path, branch or commit-message
  filtering stays pending and blocks merging.
- Required checks must pass on the latest commit SHA. A check that reports a
  skipped or neutral result counts as passing. As read, this is a different
  case from the previous bullet: there the workflow never starts, so no result
  is reported at all.
- Only some events satisfy a required check (push, pull_request and a few
  others), so the workflow has to run for pull requests.
- "Require branches to be up to date before merging" is a separate option
  ("strict" mode).

GitHub's pages do not discuss renaming a required check. By the pending
behaviour above, a required check that stops reporting under its old name would
sit pending and block merging. That is an inference, not a documented
statement, so test it on a throwaway PR before relying on it.

## 4. Solo-maintainer settings

If you are the only maintainer, an approval requirement you cannot satisfy
blocks you. Two ways around it, with different trade-offs:

- **Require the pull request but no approvals.** GitHub describes the rule as
  requiring that a pull request be opened, not necessarily approved, and refers
  to rulesets that require zero approvals. The pages cited below never state a
  minimum value outright, so check the setting in your repository.
- **Put yourself on the bypass list, restricted to pull requests.** You still
  open a pull request, and the trail stays.

Either way, a pull-request rule sends every `/lrh-land` closeout down the PR
route, which costs one extra merge reply per landed PR. That is the price of the
protection, and the main reason to leave the rule off if you are working alone.

## 5. Auto-merge (opt-in)

Auto-merge merges a pull request after its required reviews and status checks
pass. As GitHub documents it:

- It must be enabled for the repository before it can be used.
- People with write permission can enable it on a pull request.
- The "Enable auto-merge" option appears only on pull requests that cannot be
  merged immediately, for example because required checks have not passed yet.
- It is disabled if someone without write permission pushes to the head branch.
- `gh pr merge --auto` is described as merging "only after necessary
  requirements are met".

What GitHub's pages do not say, and this page does not claim: what happens when
you try to enable auto-merge on a branch with no required checks or reviews.

**The LRH skills never enable auto-merge.** The PR route above waits for your
reply and then runs `lrh vcs merge`. If you turn auto-merge on for a closeout PR
yourself, the PR can merge before you reply, so the reply no longer authorizes
anything. Leave it off for PRs you land through `/lrh-land`.

## This repository

Read on 2026-12-21:

- `main` has these ruleset rules: `copilot_code_review`, `deletion` and
  `non_fast_forward`. There is no `pull_request` rule and no
  `required_status_checks` rule.
- Classic branch protection is not enabled on `main`.
- Auto-merge is disabled for the repository, and the repository is public.

So closeout here takes the direct route. A repository with a pull-request rule
gets the PR route instead.

## Plans and what could not be verified

The GitHub pages cited below do not say which plans can use repository rulesets
on public or private repositories:

- The rulesets overview ties rulesets to "GitHub Team and GitHub Enterprise"
  plans, without separating public from private repositories.
- The creating-rulesets page ties organization-level rulesets to Team and
  Enterprise, and push rulesets to private or internal repositories.
- The plans page lists "Protected branches" among the tools for private
  repositories on Pro and Team, and says nothing about rulesets by plan for
  Free.

Check your own plan on GitHub's plans page before assuming either feature is
available to you.

## Sources

GitHub documentation, read 2026-12-21. These pages change, so re-check anything
you depend on.

- About rulesets:
  <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets>
- Available rules for rulesets:
  <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>
- Creating rulesets for a repository:
  <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository>
- About protected branches:
  <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches>
- Troubleshooting required status checks:
  <https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks>
- Automatically merging a pull request:
  <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/automatically-merging-a-pull-request>
- `gh pr merge` manual: <https://cli.github.com/manual/gh_pr_merge>
- GitHub's plans:
  <https://docs.github.com/en/get-started/learning-about-github/githubs-plans>

The closeout behaviour above is described from
`src/lrh/skills/lrh-closeout/references/closeout-private-worktree.md` (Steps E
to G) and `src/lrh/skills/lrh-land/SKILL.md` Step 7, as shipped by
`WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`.

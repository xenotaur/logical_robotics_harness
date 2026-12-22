---
resolution: null
blocked_reason: null
blocked: false
id: WI-LRH-CONFIG-SKILLS-PRIVATE-WORKTREE-PUSH
title: "Replace the tmp-branch push in /lrh-config-gates and /lrh-config-skills with a private-worktree push by SHA"
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - modify_repo_settings
  - weaken_human_gate
acceptance:
  - "Neither skill creates a tmp- branch, switches the session checkout, or pushes a branch name to the default branch; a search of src/lrh/skills and its generated copies finds no tmp-config- text"
  - "On the default-branch path, both skills write and commit in a private detached worktree at the freshly fetched default branch and push an explicit SHA; /lrh-config-skills still derives the remote and default branch"
  - "Before pushing, both read ruleset and classic protection, take a pull-request route when a pull request is required, and stop and report when protection cannot be read, including on a non-GitHub remote"
  - "The explicit confirmation before a push is kept"
  - "A skip-consent grant in /lrh-config-gates hashes the file content that is actually written and pushed"
  - "Generated skill copies are regenerated; scripts/test, scripts/lint, scripts/format --check --diff and lrh validate are clean"
required_evidence:
  - manual_review
  - test_output
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - src/lrh/skills/lrh-config-skills/SKILL.md
---

## Summary

Move the two config skills off the older tmp-branch push and onto the route
closeout has used since PR #965: a private detached worktree, a push by
explicit SHA, and a protection read that picks direct push or pull request.

## Problem / Context

`/lrh-config-gates` Step 5 and `/lrh-config-skills` Step 4 run
`git checkout -b tmp-config-...`, push `tmp-...:<default branch>`, then check
the original branch out again. That switches the session checkout, leaves the
tmp branch behind, and pushes without reading protection, so a user who can
bypass a pull-request rule skips it without any rejection. Both texts also say
this is the workaround "this codebase's other skills use", which stopped
being true with PR #965.

Prior art check:

- **Duplication:** none. No work item or open PR covers these two skills' push.
- **Demand:** noted as a follow-up in the closeout records of PR #965 and PR #989.

## Scope

- The commit-and-push step of the two skills, and the edit steps that feed it
  on the default-branch path.

## Required Changes

- Rewrite the default-branch path in both skills to reuse
  `lrh-closeout/references/closeout-private-worktree.md` (Steps A and D to H),
  stating only what differs: the paths allowed in the commit, and the derived
  remote and default branch.
- Write the config change inside the private worktree. The shared procedure
  stops on uncommitted tracked changes in the session checkout.
- Order `/lrh-config-gates` Steps 3, 3b and 4 so the re-stamp and the consent
  grant act on the written content.
- Regenerate the installed skill copies.

## Non-Goals

- Not adding the config skills to `DEFAULT_WATCHED_FILES`: that list is scoped
  to the files `/lrh-land` inlines. Revisit separately if their gates should
  invalidate skip consent.
- No change to the feature-branch path (committing to an open PR's branch).
- No change to the closeout procedure or to gate wording.

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- scripts/test
- scripts/lint
- scripts/format --check --diff
- lrh validate

## Risk Notes

- Consent is a hash of the profile file. Moving the edit into a worktree can
  hash the stale copy in the session checkout.
- `/lrh-config-skills` runs in client repos, where the remote may not be named
  origin, the default branch may not be main, and `gh` may not apply.
- Editing gate-marked regions in these files is not expected; if it becomes
  necessary, say so in the pull request.

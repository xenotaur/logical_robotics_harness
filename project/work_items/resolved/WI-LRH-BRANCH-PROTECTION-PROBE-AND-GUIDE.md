---
resolution: 'Completed in PR #989: the how-to docs/how-to/project-setup/branch-protection.md and its README link. Acceptance criterion 3 is met except for the required-check renaming point, which GitHub documentation does not cover; the page states it as inference.'
blocked_reason: null
blocked: false
id: WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE
title: Document recommended branch protection for repos that use the LRH skills
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on:
  - WI-LRH-CLOSEOUT-PRIVATE-WORKTREE
blocked_by: []
expected_actions:
  - edit_file
  - create_file
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - modify_repo_settings
  - weaken_human_gate
acceptance:
  - A new how-to at docs/how-to/project-setup/branch-protection.md covers ruleset setup, required status checks, solo-maintainer settings (zero required approvals or a bypass list), and the auto-merge opt-in
  - The how-to explains how /lrh-land closeout behaves with and without a pull-request requirement on the base branch (a ruleset rule or classic protection), as implemented by WI-LRH-CLOSEOUT-PRIVATE-WORKTREE (direct push by SHA without one; a closeout PR and a human merge reply with one), and why a bypass permission does not make a direct push appropriate
  - Every external claim in the how-to (GitHub plan limits for private repos, gh pr merge --auto behavior, required-check renaming gotcha) is verified against GitHub's documentation and cited before it is written
  - The how-to states plainly that most client repos are unprotected and that the skills work there; protection is a recommendation, not a requirement
  - docs/how-to/project-setup/README.md links the new page
  - scripts/lint, scripts/format --check --diff and lrh validate are clean
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - docs/how-to/project-setup/branch-protection.md
  - docs/how-to/project-setup/README.md
---

## Summary

Document the recommended branch protection setup for users who want the
platform to enforce review and CI as well, and how `/lrh-land` closeout
behaves on protected and unprotected base branches.

## Problem / Context

Branch protection is a per-repo GitHub setting, but the skill text ships to
every repo that runs `lrh skills install`, so the skills cannot assume it.
This repo's `main` has rulesets for `deletion`, `non_fast_forward` and
`copilot_code_review` only: no `pull_request` rule and no
`required_status_checks` rule. The downstream LCATS repo has the same rules.

**Narrowed on 2026-12-11.** This item originally also added a rules probe to
`/lrh-land` Steps 2 and 6 and an advisory that the closeout-PR merge was gated
only by `WI-LRH-CLOSEOUT-PR-VERIFIER`. The verifier and the closeout-PR-by-
default design are abandoned. The base-rules read that picks the closeout
route now belongs to `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`, which this item
depends on so the how-to describes shipped behavior. The `rules/branches/<base>`
probe it uses is already documented in
`lrh-confirm-fixes/references/confirm-fixes-workflow.md`.

Prior art check:

- **Duplication:** none for the how-to.
- **Demand:** no other work item requests it.

## Scope

- One how-to page and its index entry.

## Required Changes

- Write `docs/how-to/project-setup/branch-protection.md` and link it from the
  project-setup README.
- Verify and cite the external GitHub claims before stating them.

## Non-Goals

- No skill text changes and no probe; those moved to the new work item.
- The skills never change repo settings; users apply protection themselves.
- No requirement that a repo be protected for the skills to work.

## Acceptance Criteria

See the `acceptance` list in the frontmatter.

## Validation

- scripts/lint
- scripts/format --check --diff
- lrh validate

## Risk Notes

- GitHub plan limits vary; the how-to must not overpromise for private repos.
- The how-to must match the closeout behavior actually shipped by
  `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`, so it should not be written first.

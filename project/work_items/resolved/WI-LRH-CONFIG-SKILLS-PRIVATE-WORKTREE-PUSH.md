---
resolution: 'Implemented and merged in PR #1013: both config skills now push default-branch changes from a private worktree by SHA.'
blocked_reason: null
blocked: false
id: WI-LRH-CONFIG-SKILLS-PRIVATE-WORKTREE-PUSH
title: "Replace the tmp-branch push in /lrh-config-gates and /lrh-config-skills with a private-worktree push by SHA"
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
  - "The explicit confirmation before a push is kept in both skills"
  - "A skip-consent grant in /lrh-config-gates keeps its own confirmation and hashes the file content that is actually written and pushed"
  - "A declined or failed push does not block a later config run, and the run reports the kept worktree path and commit SHA"
  - "The status read, the shown diff and the post-write checks use the same copy of the file that is committed; keys already in an untracked config file are preserved"
  - "Generated skill copies are regenerated; scripts/test, scripts/lint, scripts/format --check --diff and lrh validate are clean"
required_evidence:
  - manual_review
  - test_output
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - src/lrh/skills/lrh-config-skills/SKILL.md
  - .claude/skills/lrh-config-gates/SKILL.md
  - .claude/skills/lrh-config-skills/SKILL.md
  - .agents/skills/lrh-config-gates/SKILL.md
  - .agents/skills/lrh-config-skills/SKILL.md
  - .gemini/plugins/lrh/skills/lrh-config-gates/SKILL.md
  - .gemini/plugins/lrh/skills/lrh-config-skills/SKILL.md
  - plugins/lrh/skills/lrh-config-gates/SKILL.md
  - plugins/lrh/skills/lrh-config-skills/SKILL.md
---

## Summary

Move the two config skills off the older tmp-branch push and onto the route
closeout has used since PR #965: a private detached worktree, a push by
explicit SHA, and a protection read that picks direct push or pull request.

## Problem / Context

`/lrh-config-gates` Steps 3b and 5 and `/lrh-config-skills` Step 4 create a
`tmp-config-...` branch, push `tmp-...:<default branch>`, then check the
original branch out again. That switches the session checkout, leaves the
tmp branch behind, and pushes without reading protection, so a user who can
bypass a pull-request rule skips it without any rejection. Both texts also say
this is the workaround "this codebase's other skills use", which stopped
being true with PR #965.

Prior art check:

- **Duplication:** none. No work item or open PR covers these two skills' push.
- **Demand:** noted as a follow-up in the closeout records of PR #965 and PR #989.

## Scope

- The commit-and-push step of the two skills, and the read, edit, re-stamp and
  consent steps that feed it on the default-branch path.

## Required Changes

- Rewrite the default-branch path in both skills to reuse
  `lrh-closeout/references/closeout-private-worktree.md` (Steps A, B and D to
  H), stating what differs for a config run:
  - the paths allowed in the commit;
  - the remote and default branch, which `/lrh-config-skills` derives;
  - the repository whose protection Step E reads: the one behind the remote
    being pushed to, not `gh`'s default repository;
  - the push confirmation: Step F says not to ask the human again, which does
    not apply here;
  - the worktree name, unique per run, so that a worktree kept after a declined
    or failed push does not stop the next run at Step A. Report its path and
    commit SHA.
- On the default-branch path, read status, show the diff, write the change and
  run the post-write checks in the private worktree. Carry an untracked config file into it as Step B does,
  and move it back if nothing is pushed. The shared procedure stops on
  uncommitted tracked changes in the session checkout.
- `/lrh-config-gates` Step 3b (always the default-branch path): run the
  re-stamp dry run and the real run against the private worktree, and replace
  its tmp-branch text.
- `/lrh-config-gates` Step 4: when this run pushed a profile change, grant
  after the push is confirmed, or the pull request is opened, and before the
  worktree is removed, hashing the file in the worktree, as
  `_shared/chain-defaults.md` already describes for closeout. Change the Step 4
  consent gate's command and its sentence about an edit from the same run to
  match, and update Step 3b's rule for when the grant is offered. When nothing
  was pushed, grant in `<project-root>` as today and show that copy's values.
- If step headings or numbers change, update `_shared/gate-presentation.md` and
  `tests/packaging_tests/skills_gate_presentation_test.py` to match.
- Regenerate the skill copies: `lrh skills install` for `.claude`, `.agents`
  and `.gemini`, and `lrh skills export` for `plugins/lrh`.

## Non-Goals

- Not adding the config skills to `DEFAULT_WATCHED_FILES`: that list covers
  the gate text of the chain-running skills. Revisit separately if these two
  skills' gates should invalidate skip consent.
- No change to the feature-branch path (committing to an open PR's branch).
- No change to the closeout procedure.
- No change to gate wording beyond the `/lrh-config-gates` Step 4 consent gate
  change named above. Every confirmation a human gives today stays.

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
- The Step 4 consent gate is gate-marked text. Show its before and after
  wording in the pull request.

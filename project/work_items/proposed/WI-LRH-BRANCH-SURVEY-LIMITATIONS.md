---
id: WI-LRH-BRANCH-SURVEY-LIMITATIONS
title: "Fix the known limitations of lrh branches survey"
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/backlog.md
depends_on: []
blocked_by: []
expected_actions: [edit_file, run_tests, write_docs, create_pr]
forbidden_actions: [delete_branch, force_push, run_lrh_agentic]
acceptance:
  - "A branch held by a rebase or bisect in any worktree, including one listed in rebase-merge/update-refs, is classed in_worktree."
  - "A worktree whose directory cannot be read does not make the whole survey fail."
  - "The command reference and the generated file's header say that git branch -d can refuse a listed branch, and why."
  - "--write-delete-commands leaves an existing path unchanged and exits 1 unless --force is given."
  - "A failure to write the output path prints one error to stderr and exits 1, with no traceback."
  - "The command still never deletes or modifies any branch or ref."
required_evidence: [test_output, lrh_validate]
artifacts_expected:
  - src/lrh/branch_hygiene.py
  - src/lrh/cli/branches.py
  - docs/reference/cli/branches.md
  - tests/branch_hygiene_test.py
  - tests/cli_tests/branches_test.py
  - tests/smoke/branch_hygiene_smoke.py
---

## Summary

Fix the three limitations of `lrh branches survey` recorded when
`WI-LRH-BRANCH-HYGIENE-SURVEY` was resolved.

## Problem / Context

1. A worktree in the middle of a rebase reports `detached` in
   `git worktree list --porcelain`, so its branch is not classed `in_worktree`
   and can be listed as safe to delete. Bisect is expected to behave the same
   way; confirm it during implementation. A rebase with `--update-refs` also
   holds the branches listed in `rebase-merge/update-refs`.
2. `git branch -d` checks the branch's upstream, or `HEAD` if it has none,
   while the survey checks `origin/<default>`. Git can refuse a generated line.
3. `--write-delete-commands` overwrites an existing file without warning, and
   write errors are not caught.

### Duplication search
- In-repo: No existing fix or work item found.
- Sibling repos: None identified.
- External libraries: None identified.
- Recommendation: Proceed.

### Demand search
- Work items: Only the resolved `WI-LRH-BRANCH-HYGIENE-SURVEY` note of these
  limitations.
- Proposals: None found for these fixes.
- Backlog: No matching entries.
- Recommendation: No action.

## Scope

- Detect branches held by an in-progress rebase or bisect.
- Document when `git branch -d` can refuse.
- Make writing the output file safe.

## Required Changes

1. In `src/lrh/branch_hygiene.py`, read each worktree's rebase and bisect state
   and treat every branch it holds as `in_worktree`: the branch being rebased or
   bisected, and each branch listed in `rebase-merge/update-refs`. A worktree
   whose directory cannot be read (for example, a deleted one) must not make the
   whole survey fail.
2. Add the `git branch -d` explanation to the generated file's header and to
   `docs/reference/cli/branches.md`.
3. In `src/lrh/cli/branches.py`, refuse an existing output path without
   `--force`, and report write errors cleanly.
4. Add unit tests with fake runners, and real-Git coverage in
   `tests/smoke/branch_hygiene_smoke.py`.

## Non-Goals

- Do not turn `-d` lines into `-D` lines.
- Do not add any deletion by the command itself.
- Do not survey or clean up remote branches.

## Acceptance Criteria

- A branch held by a rebase or bisect in any worktree, including one listed in
  `rebase-merge/update-refs`, is classed `in_worktree`.
- A worktree whose directory cannot be read does not make the whole survey
  fail.
- The command reference and the generated file's header say that
  `git branch -d` can refuse a listed branch, and why.
- `--write-delete-commands` leaves an existing path unchanged and exits `1`
  unless `--force` is given.
- A failure to write the output path prints one error to stderr and exits `1`,
  with no traceback.
- The command still never deletes or modifies any branch or ref.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `scripts/smoke`
- `lrh validate`

## Risk Notes

- Refusing to overwrite changes current behavior: rerunning with the same path
  will need `--force`.
- Unit tests must not use Git remotes, and no test may delete a branch.

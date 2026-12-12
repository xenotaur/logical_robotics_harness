---
id: WI-LRH-STEWARD-EVIDENCE
title: "lrh steward evidence: mechanical per-session evidence (repository, PR, merge state, records, worktree, branch on main)"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented in PR #901: `lrh steward evidence` reports per-session repository, branch-matched PR within that repository, merge state, execution records on the default branch, worktree dirt, and branch content on main, with merged-PR coverage and a merge-commit check, read-only apart from the optional origin-only fetch.'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SESSION-STEWARD
related_design:
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
depends_on:
  - WI-LRH-STEWARD-STORE-AND-RUNS
blocked_by: []
expected_actions:
  - add_cli_command
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "modify any inspected session's worktree, branches, index or files (read-only git plumbing only; the one allowed side effect is updating remote-tracking refs via git fetch, which --no-fetch disables)"
  - "write to the steward store or any file outside this repository's own changes"
  - "implement lrh steward scan or any steward skill (WS-LRH-SESSION-STEWARD steps 3-7)"
  - "call Claude desktop app session tools from the CLI"
acceptance:
  - "lrh steward evidence --folder <path> --branch <name> resolves the repository from the folder's origin remote (owner/name), reports a missing folder or non-git folder as a distinct status rather than an error, and accepts --repository to override or supply it"
  - "the PR is matched by head branch within the resolved repository only (gh pr list --repo <owner/name> --head <branch> --state all); the report names the repository it searched, the matched PR's URL, state, merge commit and base, and flags zero or multiple matches instead of guessing; --pr <url> is accepted only when its repository matches"
  - "the report covers merge state, the PR's execution records on the default branch (path and status, found by pr: <url>; 'not an LRH project' when project/executions is absent), worktree dirt (modified/untracked counts), and branch content on the default branch (unique commits by patch id, plus covered_by_merged_pr only when the branch tip has no commits after the PR's merged head and the PR's merge commit is reachable from the default branch, with the reason when coverage is refused)"
  - "--input <json-file> evaluates a list of {session_id, folder, branch} entries and emits one JSON array; every subcommand path supports --format json, and a failure on one entry is reported in that entry without aborting the batch"
  - "Unit tests use temporary git repositories and a stubbed gh runner (no network), including the cross-repository case (same PR number in two repos must not match), a branch advanced after its PR was squash-merged (not covered), and a PR merged into a non-default branch (not covered); scripts/test passes, lrh validate reports 0 errors, and docs/reference/cli/steward.md documents evidence"
required_evidence:
  - test_output
  - lrh_validate
  - manual_review
artifacts_expected:
  - "src/lrh/steward_evidence.py (repository resolution, PR matching, records, worktree and branch checks)"
  - "src/lrh/cli/main.py (lrh steward evidence subparser and dispatch)"
  - "tests/steward_evidence_test.py and additions to tests/cli_tests/steward_test.py"
  - "docs/reference/cli/steward.md (evidence section)"
---

# WI-LRH-STEWARD-EVIDENCE

## Summary

Add `lrh steward evidence`: a read-only command that gathers the mechanical
facts a steward needs to triage one session, or a batch of sessions, and
emits them as JSON. Given a session's folder and branch, it resolves the
repository, matches the PR by head branch within that repository, and reports
merge state, the PR's execution records, worktree dirt and whether the
branch's content is on the default branch. Judgment stays in the skills.

## Problem / Context

`PROP-LRH-SESSION-STEWARD` Decision 1 moves every mechanical triage step into
the CLI; its rationale is the pilot's one evidence error, where LCATS #502 was
read as LRH #502 because a PR was looked up by number in the wrong
repository. Decision 7 says triage runs without waking sessions, using
`lrh steward evidence` to "resolve the repository from the session's folder
and branch, match the PR to its head branch, and check merge state, execution
records, worktree dirt and branch content on main". `WS-LRH-SESSION-STEWARD`
step 2 is this command; step 1 (`WI-LRH-STEWARD-STORE-AND-RUNS`, PR #892)
built the `lrh steward` group it joins.

The session list itself (folder, branch, PR number) comes from the desktop
app's session tools, which only skills can call; the skill passes those
values in, which is why the CLI takes them as arguments or an `--input` file.

### Prior art check

- **Duplication search:** no command gathers this per-session evidence.
  Related pieces to reuse, not duplicate:
  `src/lrh/integrations/github/gh_client.py` (`run_gh_json`, failure
  classification) and `pr_ref.py` (PR URL parsing); `lrh pr-brief`'s gather
  step (`src/lrh/pr_brief/gather.py`) fetches PR facts for one known PR but
  does not resolve a repository from a folder or match by branch;
  `lrh prompt check-execution` finds records by slug, not by `pr:`. Verdict:
  proceed as a new module that reuses the GitHub client.
- **Demand search:** `WS-LRH-SESSION-STEWARD` step 2 (this item); no backlog
  entry. Verdict: link to the workstream; close nothing.

## Scope

- A new module (e.g. `src/lrh/steward_evidence.py`) and an `evidence`
  subcommand in the existing `lrh steward` group.
- Single-session mode (`--folder`, `--branch`, optional `--session-id`,
  `--repository`, `--pr`) and batch mode (`--input <json-file>`).
- `--fetch` (default) / `--no-fetch` controlling whether remote-tracking refs
  are refreshed before checking branch content on the default branch.
- `--format json` and a short text summary.

## Required Changes

1. **Repository resolution.** From `--folder`: report `folder_missing` if the
   path doesn't exist and `not_a_git_repo` if it isn't a work tree. Otherwise
   read `remote.origin.url` and normalize GitHub HTTPS/SSH URLs to
   `owner/name`. `--repository` overrides; a mismatch between the override and
   the folder's origin is reported, not silently resolved.
2. **PR matching.** `gh pr list --repo <owner/name> --head <branch> --state all
   --json number,url,state,mergedAt,mergeCommit,baseRefName,headRefName,headRefOid`.
   Exactly one match → that PR; zero → `no_pr`; several → `ambiguous_pr`
   with all candidates listed (e.g. a reopened branch). `--pr <url>` is
   checked against the resolved repository and refused on mismatch. Use the
   existing `gh_client` helpers and an injectable runner for tests.
3. **Execution records.** If the folder's repository has
   `project/executions/`, list records on `origin/<default-branch>` whose
   frontmatter `pr:` equals the matched PR URL, with path and `status`, read
   with `git grep`/`git show` against the ref (not the working tree). If the
   directory is absent, report `not_lrh_project`.
4. **Worktree dirt.** `git --no-optional-locks status --porcelain=v1`
   (plain `git status` can rewrite the session's index) counts of modified and
   untracked paths, and the current branch (to flag a session whose
   worktree is no longer on the branch the app reports).
5. **Branch content on the default branch.** Optional
   `git fetch --no-auto-maintenance` of origin (no gc or maintenance in the
   inspected repository);
   then commits on the branch not in `origin/<default>` by patch id
   (`git cherry`). Squash merges change patch ids, so a merged PR can
   override a non-empty patch-id result, but only for the revision it
   actually merged. Set `covered_by_merged_pr` only when all of these hold:
   - the PR is merged and its merge commit is reachable from
     `origin/<default>` (`git merge-base --is-ancestor`), which also rules
     out a PR merged into some other branch;
   - the PR's head as merged (`headRefOid`) is present locally, and the
     branch tip has no commits after it (`git rev-list <headRefOid>..<tip>`
     is empty).
   `git merge-base --is-ancestor` exiting 128 (merge commit not in the
   local object store, e.g. under `--no-fetch`) is not proof of another
   base branch. A PR match that is `no_pr` or `ambiguous_pr` never sets
   coverage. Otherwise the patch-id result stands and the report gives the
   reason (`commits_after_merged_head`, `merged_into_other_branch`,
   `merge_commit_missing_locally`, `merged_head_missing_locally`,
   `not_merged`, `no_unique_pr`).
6. **Batch mode and errors.** `--input` takes a JSON list of
   `{session_id, folder, branch}`; each entry gets its own result object and
   any per-entry failure (gh auth, network, git error) is recorded in that
   entry with a category, never aborting the rest. Exit `0` when every entry
   produced a result (even with negative findings), `2` for usage or input
   errors.
7. **Docs.** An `evidence` section in `docs/reference/cli/steward.md`,
   including the JSON fields.

## Non-Goals

- `lrh steward scan` (transcript hard stops and review flags; step 3).
- Any skill, or any verdict about whether a session is done or archivable;
  evidence reports facts only.
- Writing evidence into the steward store (`snapshots/`); the skill decides
  what to keep.
- Calling the desktop app's session tools, or non-GitHub hosts.

## Acceptance Criteria

- Repository resolution from the folder's origin, with distinct statuses for
  a missing folder and a non-git folder, and a `--repository` override.
- PR matched by head branch within the resolved repository only, with zero
  and multiple matches flagged; `--pr` refused when its repository differs.
- Merge state, execution records by `pr:` on the default branch (or
  `not_lrh_project`), worktree dirt, and branch content on the default
  branch are all reported.
- `--input` batch mode emits one JSON array, isolating per-entry failures;
  `--format json` throughout.
- A merged PR counts as covering the branch only when the branch has no
  commits after the PR's merged head and the merge commit is reachable from
  the default branch; otherwise the patch-id result stands, with a reason.
- Unit tests with temporary git repositories and a stubbed gh runner,
  including the cross-repository same-number case, a branch advanced after a
  squash merge, and a PR merged into a non-default branch; `scripts/test` passes;
  `lrh validate` reports 0 errors; `docs/reference/cli/steward.md` documents
  `evidence`.

## Validation

- scripts/format --check --diff
- scripts/lint
- scripts/test
- lrh validate
- lrh steward evidence --folder . --branch "$(git branch --show-current)" --format json

## Risk Notes

- **Wrong-repository matches:** the whole point is avoiding the LCATS/LRH
  mix-up; tests must include two repositories with the same PR number.
- **Fetch side effects:** `git fetch` updates remote-tracking refs in another
  session's checkout. It never touches the working tree or local branches,
  but `--no-fetch` must be available and the report should say whether a
  fetch happened. Use `--no-auto-maintenance`, and run status with
  `--no-optional-locks`, so evidence never writes the session's index or
  repacks its repository.
- **Squash merges:** patch-id comparison can't see squashed content, so a
  merged PR may override it, but only for the revision it merged. A branch
  that gained commits after the merge, or a PR merged into another branch,
  must not be reported as on the default branch. Hiding unmerged work is the
  failure this command exists to prevent. The docs must state the rule.
- **Network and auth:** gh failures are expected in a sweep (rate limits,
  expired auth); report them per entry with the existing failure categories.

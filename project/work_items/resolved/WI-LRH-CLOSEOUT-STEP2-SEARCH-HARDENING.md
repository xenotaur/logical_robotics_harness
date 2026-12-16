---
id: WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING
title: Tighten /lrh-closeout's record searches and slug-check handling
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #897 (commit ce02075583877822c7385b85c9ca2df2037adb0d)'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/lrh-closeout/00_proposal.md
depends_on:
  - WI-LRH-CLOSEOUT-NARROW-INPROGRESS-FALLBACK
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - weaken_human_gate
  - edit_gate_definition_region
acceptance:
  - "Step 2's Prior run under this slug sends a landed or in_progress slug-check match tagged source=PR#N straight to the distinct-slug path, without asking whether it is this PR's record; only a source=local match is offered as a possible match"
  - "Step 2 states that Step 5 always re-runs the slug check on the confirmed slug and work_item, matching Step 5's own text"
  - "Step 1's auto-detect search and Step 2's quote-tolerant pr: search use git grep --untracked limited to the project/executions/*.md pathspec (repository files plus not-yet-committed ones, never nested worktree checkouts), keep the quote-tolerant and end-anchored pr: pattern, and closeout-workflow.md's Locating execution records by PR section matches"
  - "The Step 2 pr: search still finds /lrh-land Step 7's backfill record, which is created but not yet committed when closeout's assessment re-runs; checked by creating an uncommitted record in a scratch checkout and running the documented command"
  - "No GATE-DEFINITION region is edited"
  - "The installed .claude/skills/lrh-closeout and plugins/lrh/skills/lrh-closeout copies match src/lrh/skills/lrh-closeout"
  - "scripts/test, scripts/lint, scripts/format --check --diff and lrh validate are all clean"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/lrh-closeout/references/closeout-workflow.md
  - .claude/skills/lrh-closeout/SKILL.md
  - .claude/skills/lrh-closeout/references/closeout-workflow.md
  - plugins/lrh/skills/lrh-closeout/SKILL.md
  - plugins/lrh/skills/lrh-closeout/references/closeout-workflow.md
---

## Summary

Fix the three non-blocking `/lrh-closeout` findings left by PR #873's
PR-mode self-review: a slug-check match from another open PR is offered as
if it could be this PR's record, Steps 2 and 5 describe the slug-check
re-run differently, and two record searches still use filesystem
`grep -r` instead of `git grep`.

## Problem / Context

PR #873 (`WI-LRH-CLOSEOUT-NARROW-INPROGRESS-FALLBACK`) narrowed Step 2's
`in_progress` fallback and added a pre-mint
`lrh prompt check-execution --slug` check to the new-record path. Its
PR-mode substitute review
(`project/executions/AD_HOC/2026_12_05_02_17_10_WI_LRH_CLOSEOUT_NARROW_INPROGRESS_FALLBACK_SELFREVIEW.md`)
recorded three non-blocking findings instead of starting another fix round:

1. **Remote slug matches.** The slug check also searches every open PR's
   head (`refs/pull/<N>/head`) and tags those matches `source=PR#<N>`
   (`src/lrh/prompt_workflow_slug.py`, `find_remote_matches`). Closeout
   runs on a merged PR, which is never in that set, so a remote match
   cannot be this PR's own record. Step 2's "Prior run under this slug"
   still asks the user whether a `landed` or `in_progress` match is this
   PR's record. A wrong "yes" leads Step 5's `lrh prompt update-execution`
   to look for a record that is not in the checkout, and the closeout
   aborts.
2. **Re-run wording.** Step 2 says "If the user changes `slug` or
   `work_item` at Step 4, Step 5 re-runs this check", which reads as
   conditional. Step 5 always re-runs it, which is the intended behavior.
3. **Filesystem searches.** Step 1's auto-detect
   (`grep -rl '^status: in_progress' project/executions/`) and Step 2's
   quote-tolerant `pr:` search (`grep -rlE ... project/executions/`) still
   use filesystem `grep -r`. `AGENTS.md` requires `git grep` for
   repository-wide searches that feed a decision, because `grep -r` also
   reads untracked scratch files and nested worktree checkouts. PR #873
   already switched the Step 2 fallback survey for the same reason (Codex
   review thread on that PR). These two searches differ from that survey
   in one way: they must also find records created but not yet committed
   in the same run (see Risk Notes).

Prior art check:

- **Duplication:** none. The open closeout work items
  (`WI-CLOSEOUT-EXPORT-SCOPE`, `WI-LRH-CLOSEOUT-PR-VERIFIER`,
  `WI-LRH-LAND-WORDING-AND-CLOSEOUT-PR`,
  `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY`) cover other topics, and no open PR
  touches these lines.
- **Demand:** the self-review record above names these as candidates for
  a small follow-up. No other work item or backlog entry requests them.

## Scope

- Skill text only: `src/lrh/skills/lrh-closeout/SKILL.md` Steps 1, 2 and 5,
  and `references/closeout-workflow.md`, plus their regenerated installed
  and plugin copies.

## Required Changes

- Step 2 "Prior run under this slug": route a `landed`/`in_progress` match
  with `source=PR#<N>` to the distinct-slug path; ask the "is this your
  record?" question only for `source=local` matches. Mirror the rule in
  Step 5 and `closeout-workflow.md`.
- Step 2: reword the re-run sentence to say Step 5 always re-runs the
  check on the confirmed values, and re-asks if the result changed.
- Step 1 auto-detect and Step 2 `pr:` search: switch to
  `git grep --untracked -l` (for example
  `git grep --untracked -lE "^pr: *[\"']?<pr-url>[\"']? *$" --
  'project/executions/*.md'`), keeping the quote tolerance and end anchor.
  `--untracked` matters: `/lrh-land` Step 7 creates its backfill record and
  invokes closeout before committing, so a tracked-only search would miss
  it. The `'project/executions/*.md'` pathspec keeps the search out of
  nested worktree checkouts under `.claude/worktrees/`, whatever the local
  excludes say. Update `closeout-workflow.md`'s "Locating execution records
  by PR".
- Regenerate copies: `lrh skills install --local --target all --source
  current-repo --force`, then the `claude-plugin` export (from repo source
  if the `lrh` on PATH lacks that target).

## Non-Goals

- No CLI change (for example, no flag to make `check-execution` skip
  remote PRs).
- No change to `/lrh-land`'s or `/lrh-work-remains`'s own
  `grep -rl "pr: ..."` searches; those skills are out of scope here.
- No change to the Step 4 gate (a `GATE-DEFINITION` region).
- No change to how non-URL `pr:` values such as `owner/repo#N` match.

## Acceptance Criteria

- All items in the `acceptance:` frontmatter list.

## Validation

- scripts/test
- scripts/lint
- scripts/format --check --diff
- lrh validate
- diff -r src/lrh/skills/lrh-closeout .claude/skills/lrh-closeout
- diff -r src/lrh/skills/lrh-closeout plugins/lrh/skills/lrh-closeout
- git grep -n "grep -r" -- src/lrh/skills/lrh-closeout

## Risk Notes

- A tracked-only `git grep` would miss `/lrh-land`'s uncommitted backfill
  record, and closeout would then report "no execution record" for a PR
  that has one. That is why the change uses `--untracked`, and why one
  acceptance item checks that case directly.
- `--untracked` does read untracked scratch Markdown under
  `project/executions/`, which is the case `AGENTS.md` warns about. That
  is accepted for these two lookups because a match must also carry this
  PR's exact `pr:` URL (Step 2) or a non-empty `pr:` the user then
  confirms (Step 1); the fallback survey, which counts records, stays
  tracked-only.

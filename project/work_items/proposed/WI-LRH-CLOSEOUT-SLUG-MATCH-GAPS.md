---
id: WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS
title: 'Classify every slug-check match in /lrh-closeout, including blank pr: records'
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
  - project/design/proposals/adopted/lrh-closeout/00_proposal.md
depends_on:
  - WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - weaken_human_gate
  - edit_gate_definition_region
acceptance:
  - "Step 2's Prior run under this slug classifies every landed or in_progress match the slug check lists on exit 0 as well as exit 1, not only the newest; an older source=local landed or in_progress match is shown to the user as a possible record for this PR, and the newest terminal match still becomes rerun_of"
  - "A landed or in_progress match with source=PR#N whose remote pr: is blank or missing is shown to the user with its PR number as possibly this PR's record (for example a pending closeout PR), and is never treated as other work or silently skipped"
  - "The instruction to update the checkout when git merge-base --is-ancestor fails names the commands to run (fetch, then move to the latest origin/main) in SKILL.md and closeout-workflow.md"
  - "Step 2 says whether stopping on any planned or unrecognized match, not only the newest, is intentionally stricter than check-execution's own blocking rule"
  - "SKILL.md Steps 2 and 5 and closeout-workflow.md's Commands list state the same rules"
  - "No GATE-DEFINITION region is edited"
  - "The installed .claude/skills, .agents/skills, .gemini/plugins/lrh/skills and plugins/lrh/skills copies of lrh-closeout match src/lrh/skills/lrh-closeout"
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

Close the gaps left in `/lrh-closeout` Step 2's "Prior run under this slug"
after PR #897. Matches the slug check lists on exit 0 are never classified,
and a remote match whose `pr:` is blank is covered by no rule, so in both
cases a record that may belong to this PR is never shown to the user. Also
make two loose instructions concrete.

## Problem / Context

PR #897 (`WI-LRH-CLOSEOUT-STEP2-SEARCH-HARDENING`) made Step 2 classify
every match before acting on exit `1`. Its PR-mode substitute review
(`project/executions/AD_HOC/2026_12_12_01_19_31_WI_LRH_CLOSEOUT_STEP2_SEARCH_HARDENING_IMPL_SELFREVIEW.md`)
left these non-blocking findings:

1. **Exit 0 with older blocking-status matches.**
   `lrh prompt check-execution --slug` blocks only on the newest match
   (`SlugCheckResult.blocking` in `src/lrh/prompt_workflow_slug.py` checks
   the matches tied for the latest instant). Its output still lists every
   match, newest first. When the newest is `failed`, `reverted` or
   `superseded`, the result is exit `0` even if an older `landed` or
   `in_progress` match is listed. Step 2's exit-0 text uses only the newest
   match, as `rerun_of`. An older local record that is this PR's own (for
   example a `landed` record with a blank `pr:`, which the `pr:` search
   cannot find) is never shown, and closeout creates a second record.
2. **Remote match with a blank `pr:`.** Item 2 of the exit-1 list reads a
   `source=PR#<N>` match's `pr:` from the PR head and stops if it names
   this PR. It moves on without asking if it names other work. A blank or
   missing `pr:` fits neither branch, so no rule says what to do.
3. **"Update the checkout" is vague.** When
   `git merge-base --is-ancestor <merge-commit-sha> HEAD` fails, the skill
   says "update the checkout and re-run Step 2" without naming the
   commands. Closeout often runs from a detached `origin/main` because
   `main` is checked out in another worktree.
4. **Item 1 is stricter than the tool.** Step 2 stops on any `planned` or
   unrecognized match. The tool blocks on one only when it is tied for
   newest. Stricter is probably right, but the text does not say it is on
   purpose.

The review's other findings are out of scope:

- **The merge-conflict guard** (CI never ran on a conflicted PR head, and
  nothing flagged it until the late review) is already a required change
  of `WI-LRH-LAND-WORDING-AND-CLOSEOUT-PR`. Open PR #898 would abandon that
  item and carry the guard into `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`.
- **The validation-grep nit** concerned the now-resolved predecessor work
  item's own Validation line. This item uses an anchored pattern instead.

Prior art check:

- **Duplication:** none for items 1–4. No open work item or PR edits
  Step 2's slug-check rules. PR #898 adds `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE`,
  which changes where closeout commits go, not how it matches records.
- **Demand:** the self-review record above names these findings as
  follow-ups. No other work item or backlog entry asks for them.

## Scope

- Skill text only: `src/lrh/skills/lrh-closeout/SKILL.md` Steps 2 and 5,
  and `references/closeout-workflow.md` ("Commands" exit-1 list, the
  "Prior run under the slug" row), plus their regenerated installed and
  plugin copies.

## Required Changes

- **Classify every match on both exit codes.** Restructure "Prior run under
  this slug" to run the classification on exit `0` too:
  - every listed `landed`/`in_progress` match goes through the local and
    remote rules;
  - the newest terminal match still sets `rerun_of`.
- **Remote blank `pr:`.** In the remote rule, treat a blank or missing
  `pr:` on a `source=PR#<N>` record as unknown: show it to the user with
  PR #N, and say it may be a pending closeout PR for this one. Do not try
  to land it from this checkout.
- **Name the update commands.** Replace "update the checkout" with the
  steps: `git fetch origin`, then `git checkout --detach origin/main`
  (or `git pull` when on `main`), then re-run Step 2.
- **State the strictness.** Add one sentence saying item 1 is deliberately
  stricter than `check-execution`'s own blocking rule, and why: an
  unresolved record anywhere in the slug's history is not safe to build
  around.
- **Keep the copies in sync.** Mirror the rules in Step 5's summary and in
  `closeout-workflow.md`, then regenerate the copies:
  - `lrh skills install --local --target all --source current-repo --force`
  - the `claude-plugin` export, run from repo source if the `lrh` on PATH
    lacks that target.

## Non-Goals

- No change to `check-execution`'s exit codes, output or blocking rule.
- No `mergeable`/conflict guard in confirm-fixes or `/lrh-land`; see
  Problem / Context.
- No change to the Step 4 gate or any other `GATE-DEFINITION` region.
- No change to `/lrh-land`'s or other skills' own record searches.

## Acceptance Criteria

- All items in the `acceptance:` frontmatter list.

## Validation

- scripts/test
- scripts/lint
- scripts/format --check --diff
- lrh validate
- diff -r src/lrh/skills/lrh-closeout .claude/skills/lrh-closeout
- diff -r src/lrh/skills/lrh-closeout plugins/lrh/skills/lrh-closeout
- git grep -nE '^\s*grep -r' -- src/lrh/skills/lrh-closeout

## Risk Notes

- Classifying older matches on exit 0 adds a question in a case that was
  silent before. To keep it rare, only `landed`/`in_progress` matches are
  shown; older terminal matches stay silent.
- `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` (PR #898) will also edit
  `lrh-closeout/SKILL.md`, in the commit and push sections. Whichever lands
  second should rebase; the two change different sections.

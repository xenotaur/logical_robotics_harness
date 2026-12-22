---
id: WI-CLOSING-QUESTION-HOOK
title: 'Add an opt-in PreToolUse hook that denies a closing question offering /lrh-execute for a blocked or unavailable work item'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Built `lrh hooks closing-question` (PR #983): an opt-in PreToolUse hook on `mcp__ccd_turn__wrap_up` that denies a closing question offering `/lrh-execute` or `/lrh-implement` for a work item `/lrh-execute` Step 1 would stop on, checked against a live `origin/main` fetch. Opt-in how-to: `docs/how-to/block-unready-closing-questions.md`.'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/open_prerequisite_closing_questions.md
  - project/design/backlog.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - add_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - 'add_hook_to_checked_in_claude_settings'
  - 'edit_user_global_claude_settings'
acceptance:
  - 'A new `lrh` subcommand reads a Claude Code PreToolUse hook payload on stdin and, for `mcp__ccd_turn__wrap_up` only, denies (permissionDecision "deny") when `tool_input.ask` or any `tool_input.actions[].label` offers `/lrh-execute` or `/lrh-implement` (or the plugin form, `/lrh:lrh-execute` or `/lrh:lrh-implement`) for a `WI-*` work item that /lrh-execute Step 1 would stop on; every other call gets no decision (exit 0, no output)'
  - 'The work-item check applies /lrh-execute Step 1 rules against origin/main (`lrh-execute/SKILL.md` Step 1 and `lrh-execute/references/creation-pr-check.md`): one successful `git fetch origin main` per hook call that offers at least one ID, the work item present there with `status: proposed`, `blocked` a bare YAML false there (a missing, quoted or otherwise unreadable value denies), and every `depends_on` entry present there with `status: resolved`; these are read from origin/main frontmatter with the existing parser, not by matching readiness text'
  - 'In an LRH repo, a failed fetch or an unreadable work item denies with a reason saying so; outside an LRH repo (no project/work_items) the command makes no decision'
  - 'The deny reason quotes `blocked_reason` word for word (or, when it is empty, says that no reason is recorded; or names the unmet availability rule or the unresolved or missing dependency) and tells Claude to ask about that item and to show /lrh-execute only as an "After that (not actionable yet)" line in its closing message text, never in `ask` or a label; it is computed fresh on every call, so a settled decision no longer denies'
  - 'Unit tests cover allow, deny-blocked, deny-blocked-without-reason, deny-unreadable-blocked, deny-unavailable, deny-unresolved-dependency, deny-missing-dependency, deny-fetch-failed, the plugin command form, no-WI-named, non-wrap_up tool, non-LRH cwd, and allow for a mixed question that offers a ready item and only mentions a blocked one ("Run /lrh-execute WI-READY instead of WI-BLOCKED?"), both with no command in the labels and with a bare-command label, and deny for "After that (not actionable yet): /lrh-execute WI-BLOCKED" in `ask`; a how-to doc gives an opt-in `.claude/settings.local.json` (or user settings) snippet with a timeout, and states the limits; `lrh validate` reports 0 errors'
required_evidence:
  - unit_tests
  - lrh_validate
  - manual_review
artifacts_expected:
  - 'src/lrh/ (new hook-check module and CLI subcommand)'
  - 'tests/ (unit tests for the hook check)'
  - 'docs/ (how-to: opt in to the closing-question hook)'
  - 'project/design/open_prerequisite_closing_questions.md (D5 status)'
  - 'project/design/backlog.md (close the deferred-hook entry)'
---

# WI-CLOSING-QUESTION-HOOK

## Summary

Sessions still sometimes end with a question box offering `/lrh-execute <WI>`
while that work item is blocked, waiting on a dependency, or not yet available
on `origin/main`. The skill rule (D4) is advisory. This work item adds the deterministic layer from
D5: an `lrh` command, used as an opt-in Claude Code `PreToolUse` hook on
`mcp__ccd_turn__wrap_up`, that denies such a question with a reason Claude can
act on.

## Problem / Context

- Design: `project/design/open_prerequisite_closing_questions.md` D5; backlog
  entry "Deferred: a PreToolUse hook on the closing-question box".
- D1-D4 have landed (`WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS`,
  `WI-EXECUTE-BLOCKED-WI-STOP`, `WI-SKILLS-LRH-NEXT-STEP-REPORTING`), so
  `blocked: true` with `blocked_reason` now exists on proposed work items.
- Evidence (PR #950, 2026-12-16): the hook fires on `wrap_up`, its input
  carries `tool_input.ask` and `tool_input.actions[].label`, and a deny works.
  Claude gets an `is_error` result with the reason, retries once with a
  question built from it, and does not loop. A stale deny (fixed-text reason
  after the decision was settled) left the turn with no question box, so the
  check must read live state on every call. The retry's buttons were guesses,
  so the reason must quote `blocked_reason`.
- Readiness JSON has no structured `blocked` field, and its text drops the
  colon when `blocked_reason` is empty (`src/lrh/assist/work_item_prompt_core.py:113-114`).
  So the check reads the frontmatter itself. Readiness reads the working tree,
  so the check reads `origin/main`.

Prior art check:
- Duplication: none. No `PreToolUse` handling exists in `src/`. `PROP-LRH-SIGNED-GATE-ANSWERS`
  cites the deferred hook as related, not a duplicate. External: Claude Code's
  own hook mechanism is adopted, not rebuilt.
- Demand: the backlog entry above and D5's recommendation (PR #950). Close the
  backlog entry when this lands.

## Scope

- One `lrh` subcommand (name chosen at implementation, e.g.
  `lrh hooks closing-question`) that reads the hook payload on stdin and
  prints a PreToolUse decision or nothing.
- The origin/main work-item check, reusing the existing frontmatter parser and
  the Step 1 rules.
- Unit tests and an opt-in how-to with a settings snippet and its limits.
- D5 and backlog status updates.

## Required Changes

1. Add the hook-check module: parse the payload; act only on
   `mcp__ccd_turn__wrap_up`; find `/lrh-execute` or `/lrh-implement` in `ask`
   or `actions[].label`, including the plugin forms `/lrh:lrh-execute` and
   `/lrh:lrh-implement`. Only offered IDs count: a `WI-*` ID that directly
   follows the command (`/lrh-execute WI-X`) in `ask` or a label, whatever
   wording surrounds it. A bare command in a label adds no IDs of its own.
   IDs that do not directly follow a command ("instead of WI-Y") are ignored.
2. If no ID is offered, make no decision and do not fetch. Otherwise run
   `git fetch origin main` once per hook call, then check every offered ID
   against that one `origin/main` snapshot with the Step 1 rules:
   - the work item is present with `status: proposed`;
   - `blocked` is a bare YAML false; a missing, quoted or otherwise unreadable
     value denies;
   - every `depends_on` entry is found, in any status bucket, with
     `status: resolved`. Step 1 reads dependencies from the working tree; the
     hook reads them from the same `origin/main` snapshot.

   Deny on the first failure, with a reason that quotes `blocked_reason` (or
   says that no reason is recorded, when it is empty) or names the unmet rule
   or dependency. The reason also tells Claude to ask about that item and to put
   any "After that (not actionable yet)" line with the command in its closing
   message text, never in `ask` or a label, where it would be denied again.
3. Outside an LRH repo, make no decision. Inside one, deny on fetch failure or
   an unreadable item.
4. Wire the subcommand into the CLI, with tests for each case in Acceptance.
5. Write the how-to: the opt-in settings snippet (`matcher:
   "mcp__ccd_turn__wrap_up"`, a command hook with a timeout), what the user
   sees on a deny, and the limits below.
6. Update D5 (built, opt-in, and also checks `depends_on`) and close the backlog
   entry.

## Non-Goals

- No checked-in `.claude/settings.json` hook, and no edits to anyone's user
  settings: it affects every contributor, so it stays opt-in.
- No `AskUserQuestion` matching until a fire-and-deny test confirms its payload
  shape.
- Not catching questions that do not name the work item directly after the
  command (such as a bare `/lrh-execute` label with "Implement WI-BLOCKED
  now?"), workstream targets (`/lrh-execute WS-X`),
  decisions that live only in chat, or backends other than Claude.
- No change to `/lrh-execute` Step 1 itself.

## Acceptance Criteria

- `wrap_up` offering `/lrh-execute` or `/lrh-implement` for a work item that
  is blocked, unavailable or has an unresolved dependency is denied with a
  reason quoting the blocker; other calls get no decision.
- Only IDs offered with the command are checked; a blocked item that is only
  mentioned does not deny. "After that" wording in the box is no exemption;
  the deny reason sends that line to the closing message text.
- The check reads `origin/main` frontmatter, after one fresh fetch per
  call that offers an ID; with no offered ID it does not fetch.
- Fetch failure or an unreadable item in an LRH repo denies; a non-LRH cwd
  makes no decision.
- Unit tests cover the cases listed in the frontmatter; the how-to exists.
- `lrh validate` reports 0 errors.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- Manual: install the snippet in a scratch clone's `.claude/settings.local.json`, start a desktop session, and confirm a deny for a blocked fixture WI and no deny once it is unblocked.

## Risk Notes

- Latency: a fetch on every `wrap_up` that offers a work item ID. The hook does not
  fetch otherwise; set a timeout in the snippet.
- Offline use denies these offers (fail safe, same as Step 1); the reason says
  the fetch failed so the user knows why.
- A stale `lrh` on `PATH` (another checkout) runs old logic; the how-to says
  which `lrh` the snippet calls.

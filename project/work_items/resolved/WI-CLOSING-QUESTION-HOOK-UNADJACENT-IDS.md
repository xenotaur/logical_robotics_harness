---
id: WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS
title: 'Make the closing-question hook check a work-item ID that is not written directly after the command'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented in PR #1036: the closing-question hook checks work-item IDs not written directly after the command.'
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
depends_on:
  - WI-CLOSING-QUESTION-HOOK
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
  - 'When ask or an action label contains /lrh-execute or /lrh-implement (or a plugin form) and no WI-* or WS-* ID directly follows any command, every WI-* ID in ask and the labels is checked, except one whose status on origin/main is resolved'
  - 'When a WS-* ID directly follows a command and no WI-* ID does, the hook makes no decision and does not fetch'
  - 'When at least one WI-* ID directly follows a command, only adjacent WI-* IDs are checked, as today'
  - 'A deny from the fallback tells Claude to remove the bare command or the ID from ask and the labels'
  - 'With no command in ask or any label, the hook makes no decision and does not fetch'
  - 'Unit tests cover each case above; the how-to, CLI reference and design note D5 describe the new rule and its limits; lrh validate reports 0 errors'
required_evidence:
  - unit_tests
  - lrh_validate
artifacts_expected:
  - src/lrh/closing_question_hook.py
  - src/lrh/cli/hooks.py
  - tests/closing_question_hook_test.py
  - docs/how-to/block-unready-closing-questions.md
  - docs/reference/cli/hooks.md
  - project/design/open_prerequisite_closing_questions.md
  - project/design/backlog.md
---

# WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS

## Summary

The opt-in `lrh hooks closing-question` hook checks only a work-item ID written
directly after `/lrh-execute` or `/lrh-implement`. A desktop closing box can
offer an unready item with other wording and get through. This work item adds
a fallback for that case.

## Problem / Context

- "Implement WI-X now with /lrh-execute?" yields no offer from `find_offers`.
  The design note records a desktop box worded this way on 2026-12-12.
- `WI-CLOSING-QUESTION-HOOK` excluded this on purpose (its Non-Goals). This
  item revises that choice.

Prior art check:
- Duplication: none. This extends `find_offers`; no new mechanism.
- Demand: the "Remaining gap" text in the resolved next-step-reporting backlog
  entry (PR #987). No separate open entry or work item asks for it.

## Scope

- The offer-finding rule, its tests and the documents that state its limits.

## Required Changes

1. Detect a command with no ID by requiring a boundary on both sides: keep the
   existing path lookbehind, and require that no letter, digit, `_`, `-`, `/`
   or `.` followed by a letter comes right after it, so that
   `/lrh-implementation` and `/lrh-execute/SKILL.md` do not count while a
   sentence-ending `/lrh-execute.` does.
2. When a command is present and neither a `WI-*` nor a `WS-*` ID is adjacent
   to any command, take every `WI-*` ID in `ask` and the labels as a fallback
   offer, using the existing ID grammar with a left boundary. A placeholder
   such as `<WI-ID>` is not an ID.
3. For a fallback offer only, skip an ID whose status on `origin/main` is
   `resolved`. An ID missing from `origin/main` is still denied. Adjacent
   offers keep today's checks.
4. Give fallback denials their own wording: the box names the ID and contains a
   bare command, so remove the command or the ID from `ask` and the labels
   before retrying. When several commands are bare, name the first one found.
   This applies to the fetch-failure reason too.
5. Update `test_other_mentions_are_ignored`, which now expects no offer for
   "Implement WI-BLOCKED now?" with a bare-command label, and add tests for
   each acceptance case and for both command boundaries.
6. Update every statement of the old rule: the module docstring, the
   `lrh hooks closing-question` help text in `src/lrh/cli/hooks.py`, the
   how-to's "What it checks" and "Limits", the CLI reference, D5 and the
   backlog text.

## Non-Goals

- No `AskUserQuestion` or free-text matching.
- No readiness check for workstream targets (`/lrh-execute WS-X`).
- No change to the checks applied to an adjacent offer.
- No attempt to catch a second, unadjacent ID when a `WI-*` or `WS-*` ID is
  adjacent.

## Acceptance Criteria

- A command with no adjacent ID anywhere: every `WI-*` ID in `ask` and the
  labels is checked, except resolved ones.
- A command followed by a `WS-*` ID and no adjacent `WI-*` ID: no decision and
  no fetch.
- A command with an adjacent `WI-*` ID: only adjacent IDs are checked.
- No command: no decision and no fetch.
- A fallback denial says to remove the bare command or the ID.
- Unit tests cover these cases; the module docstring, CLI help, how-to, CLI
  reference and D5 describe the rule and its limits.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

## Risk Notes

- False denies: any unresolved ID mentioned anywhere in a box that also has a
  bare command is checked. The hook is opt-in, the reason names the item, and
  Claude can reword.
- Skipping resolved IDs means a fallback offer to re-run a resolved item gets
  through; `/lrh-execute` Step 1 still stops it.

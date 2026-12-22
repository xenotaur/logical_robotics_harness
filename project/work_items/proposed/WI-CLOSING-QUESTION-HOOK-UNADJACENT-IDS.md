---
id: WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS
title: 'Make the closing-question hook check a work-item ID that is not written directly after the command'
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
  - 'When ask or an action label contains /lrh-execute or /lrh-implement (or a plugin form) and no WI-* ID directly follows any command, every WI-* ID in ask and the labels is checked'
  - 'When at least one ID directly follows a command, only adjacent IDs are checked, as today'
  - 'With no command in ask or any label, the hook makes no decision and does not fetch'
  - 'Unit tests cover each case above; the how-to, CLI reference and design note D5 describe the new rule and its limits; lrh validate reports 0 errors'
required_evidence:
  - unit_tests
  - lrh_validate
artifacts_expected:
  - src/lrh/closing_question_hook.py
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

1. In `find_offers`, when a command is present anywhere and no adjacent ID
   exists, return every `WI-*` ID in `ask` and the labels.
2. Name the command in the deny reason even though the ID was not next to it.
3. Update the test that now expects no offer for "Implement WI-BLOCKED now?"
   with a bare-command label, and add the other cases.
4. Update the how-to Limits, the CLI reference, D5 and the backlog text.

## Non-Goals

- No `AskUserQuestion` or free-text matching.
- No workstream targets (`/lrh-execute WS-X`).
- No change to the readiness checks applied to an offered item.
- No attempt to catch a second, unadjacent ID when another ID is adjacent.

## Acceptance Criteria

- A command with no adjacent ID anywhere: every `WI-*` ID in `ask` and the
  labels is checked.
- A command with an adjacent ID: only adjacent IDs are checked.
- No command: no decision and no fetch.
- Unit tests cover these cases; the how-to, CLI reference and D5 describe the
  rule and its limits.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

## Risk Notes

- False denies: an ID that is only mentioned, next to a bare command, is
  checked. The hook is opt-in, the reason names the item, and Claude can reword.

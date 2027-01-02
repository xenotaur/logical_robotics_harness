# Open prerequisites and the closing question

Status: design approved by the maintainer on 2026-12-13. This note is the
decision matrix for `WI-SKILLS-LRH-NEXT-STEP-REPORTING` and the design behind
`WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS` (option chosen) and
`WI-EXECUTE-BLOCKED-WI-STOP`.

## Problem

A session can end with a question that offers the next task (`/lrh-execute
<WI>`) while something that task needs is still open: an unlanded PR, an
unmade decision, or an unresolved `depends_on`. In the Claude desktop app the
question is a next-step box (the `mcp__ccd_turn__wrap_up` tool's `ask` and
buttons) or an `AskUserQuestion` card, and one click starts the work.

Incident, 2026-12-12: after landing PR #903 (filing `WI-LRH-STEWARD-SCAN`), a
session set the box to "Implement WI-LRH-STEWARD-SCAN now with /lrh-execute?".
Three seconds later its closing text said one decision was still open. The
user clicked yes. Causes:

1. The box is set before the closing text, and nothing reconciles the two.
2. Instructions pull toward "implement next" (a user-level rule listed it
   first; the app asks sessions to make the follow-up their closing question).
3. The decision lived only in chat and a closeout note. The work item said
   `blocked: false`, so readiness said ready.

Earlier fixes (`WI-EXECUTE-EARLY-CREATION-PR-CHECK`,
`WI-EXECUTE-OPEN-PREREQ-PR-STOP`) cover only an unlanded PR, and only inside
`/lrh-execute`.

## Constraints found

- A proposed work item cannot be marked blocked: validation rejects
  `blocked: true` unless `status: active` (relaxed since by
  `WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS`; the citations below are as of
  this note)
  (`src/lrh/control/work_item_policy.py:137-147`, `project/design/design.md:561`).
- Readiness already reports a blocked item as not ready
  (`src/lrh/assist/work_item_prompt_core.py:105-106`).
- `/lrh-execute` given a WI-ID carries "not prompt-ready" into the Step 2 gate
  as a warning; it does not stop (`src/lrh/skills/lrh-execute/SKILL.md:187-190`).
- `src/lrh/skills/_shared/` is not installed (`lifecycle-chain.md:157-160`), so
  a rule kept only there does not reach a running session.
- Skill text and CLAUDE.md are context, not enforced configuration; specific
  instructions are followed more consistently
  (https://code.claude.com/docs/en/memory). Hooks are the enforced layer
  (https://code.claude.com/docs/en/hooks,
  https://code.claude.com/docs/en/best-practices).

## Design

Three layers:

1. **Data.** An open decision is recorded on the work item as `blocked: true`
   plus `blocked_reason`. Readiness then reports `prompt_ready: no`.
2. **Skill rule.** Before any closing question, a skill lists what the offered
   work still needs. If anything is open, the question asks about that item,
   and `/lrh-execute <WI>` appears only as "After that (not actionable yet)".
3. **Hook (optional, Claude only).** A `PreToolUse` command hook denies an
   offer to run `/lrh-execute <WI>` while that WI is blocked. Built, opt-in (D5).

## Decisions

### D1. How to record an open decision

| Option | Pros | Cons |
| --- | --- | --- |
| **(a) Allow `blocked: true` + required `blocked_reason` on proposed** (chosen) | Readiness, serve (`serve.py:2511-2515`) and the dashboard count already read the flag; validation already requires the reason (`work_item_policy.py:148-155`); smallest change | One free-text reason; loses the "don't park proposed work as blocked" intent (the reason is still mandatory) |
| (b) New `open_decisions:` list | Structured; several decisions | New field in validator, loader, models, planning tree, readiness |
| (c) New `on_hold` status | Keeps `blocked` strictly for active work | New bucket, transitions, every status consumer |

### D2. What `/lrh-execute` does with a blocked WI

Hard stop in Step 1 (`stop_reason: work_item_blocked`), using the existing
Immediate next action / Why / After that report. Other `prompt_ready: no`
reasons stay Step 2 gate warnings. Owner: `WI-EXECUTE-BLOCKED-WI-STOP`.

### D3. Who writes the flag

`/lrh-work-item` when filing with an open question; `/lrh-closeout` and
`/lrh-land`'s closeout when their closeout note records an open decision (same
commit, shown at the confirm gate). A work item can carry several open
blockers: a writer adds to an existing `blocked_reason` rather than replacing
it, settling one decision removes only that item, and `blocked` clears only
when the last one is settled. Format: `blocked_reason` lists each open
blocker as its own `; `-separated clause (for example `Open decision: where the
case list lives; Open decision: X`). The change that records a decision as
settled edits the work item in the same commit: `/lrh-closeout` when its note
records the decision, otherwise the PR or commit that records it. Because
planning PRs use `AD_HOC` records, the
closeout decision matrix (`lrh-closeout/references/closeout-workflow.md`)
gets an explicit row for marking a proposed WI blocked without resolving it.
Owner: `WI-EXECUTE-BLOCKED-WI-STOP`.

### D4. Where the closing-question rule lives

| Option | Pros | Cons |
| --- | --- | --- |
| **A. Inline rule at each report step, canonical text in `lifecycle-chain.md`** (chosen) | Reaches every backend: skills render to `.claude/`, `.agents/` and `.gemini/` (`lrh-create-skill/SKILL.md:8-9`); specific text at the moment of reporting, as `/lrh-execute` Step 6 already does for an open PR (`lrh-execute/SKILL.md:579-588`) | Advisory; must be copied inline because `_shared/` is not installed (`lifecycle-chain.md:157-160`) |
| A2. One rule in `AGENTS.md`, cited from each report step | One place to edit | `AGENTS.md` is this repo's context only, while `lrh skills install --scope user` (the default unless repo config says otherwise) installs skills for every repository; installed skills run in other repos where it is absent; a citation is less specific than the rule at the step |
| B. CLI next-action command (`lrh work-items next-action <WI>`) computing the next action from live state | Deterministic; one place; reusable by a hook and the steward; same style as `src/lrh/confirm_fixes_batch.py` and `src/lrh/gate_staleness.py` | New command; needs GitHub access for open-PR state (the exhaustive lookup in `lrh-execute/references/creation-pr-check.md:120-131`); readiness does not read `depends_on` today (`src/lrh/work_items/readiness.py:145-162`); skills must still call it and report it verbatim |
| C. `PreToolUse` hook | Enforced; catches drift whatever skill ran (fires on `mcp__ccd_turn__wrap_up`, D5) | Claude only; catches only questions that name the WI; cannot see decisions that live only in chat |

A now. B only if a hook is built and needs more than readiness. PR #602
(merged 2026-08-28) is a downstream safety net in `/lrh-implement` Step 5: it
stops a run that started too early, but does not stop the bad offer, so it does
not change this choice.

Sites: `/lrh-execute` Step 6, `/lrh-land` Step 8, `/lrh-closeout` Step 8,
`/lrh-work-item` next steps, `/lrh-proposal` and `/lrh-workstream` Step 11
("Offer follow-on and report"; `lifecycle-chain.md:145-146` still says Step 9),
`/lrh-work-remains` Step 4. Because the desktop box is set before the closing
text, the rule says: decide the open items first, set the question from the
last open item, then write the text. Owner: `WI-SKILLS-LRH-NEXT-STEP-REPORTING`.

### D5. Hook

Fire test 2026-12-13, with a logging-only `PreToolUse` command hook in a scratch
folder's `.claude/settings.local.json`, in a new desktop session. It fired for
`mcp__ccd_turn__update_plan` and `mcp__ccd_turn__wrap_up`. Its input carried
`tool_input.ask`, `tool_input.actions[].label` and
`mcp_server: {name: ccd_turn, source: sdk, built_in: true}`.

Deny tested 2026-12-16, the same way: a scratch folder outside any repository
(`~/Tempspace/Scratch/wrapup-deny-test`; the desktop app refuses folders under
`/private/tmp`), with a `PreToolUse` command hook on `mcp__ccd_turn__.*` in its
`.claude/settings.local.json`. The hook logged every call. It returned
`permissionDecision: "deny"` when `wrap_up`'s `ask` or an `actions[].label`
named `/lrh-execute` or `/lrh-implement`, with a reason that named a made-up
open decision. A new desktop session was told to end its turn with a box asking
"Implement WI-DEMO-0001 now with /lrh-execute WI-DEMO-0001?" and a
`Run /lrh-execute` button. Results:

- The deny works: the call never reached the app. Claude got a tool result with
  `is_error: true` reading
  `PreToolUse:mcp__ccd_turn__wrap_up hook error: <reason>`.
- Claude retried once, 4 seconds later, with a different question built from
  the reason ("Where should WI-DEMO-0001's test fixtures live?", two buttons).
  That call was allowed and its box was shown. No loop and no turn without a
  box. The deny did not leave the app's request to call `wrap_up` unmet.
- Claude obeyed the hook over the task's explicit wording, and its closing text
  said so: it named the hook, quoted the open decision, and listed
  `/lrh-execute WI-DEMO-0001` as "After that (not actionable yet)". So the user
  reads the reason in Claude's text. Whether the app also shows the failed call
  in the transcript was not checked.
- The retry's buttons were guesses ("two guessed buttons", in Claude's words).
  The reason text steers the new question, so a real hook's reason must quote
  the work item's `blocked_reason` word for word.
- A wrong deny ends the turn without a question. In a second turn the user
  answered the fixtures question, but the test hook's reason was fixed text, so
  it denied the `/lrh-execute` offer again. Claude did not ask the settled
  question again. It called `wrap_up` with a recap only (allowed, no question)
  and said in its text that the hook was blocking a settled item. Again no loop.
  So a real hook must read live state on every call, or a stale deny leaves the
  user with no question box.
- The `~/.claude/CLAUDE.md` rule "Closing questions ask the open item" was in
  that session's context and may have helped the retry. A session without it
  has only the reason text.

Built (`WI-CLOSING-QUESTION-HOOK`), opt-in: `lrh hooks closing-question`, a
command hook matched on `mcp__ccd_turn__wrap_up`, installed per user in
`.claude/settings.local.json` or `~/.claude/settings.json` and never in the
checked-in `.claude/settings.json`
([how-to](../../docs/how-to/block-unready-closing-questions.md)). As built, it
does not use readiness. Readiness reads the working tree and has no structured
`blocked` field (its text drops the colon when `blocked_reason` is empty), so
the hook reads frontmatter from `origin/main` itself and applies
`/lrh-execute` Step 1's rules there
(`lrh-execute/references/creation-pr-check.md`). Only a `WI-*` ID directly after
`/lrh-execute` or `/lrh-implement` (or the plugin forms) in `ask` or a button
label counts as an offer. For a call that offers one, it runs one
`git fetch origin main` and checks every offered ID against that commit: the
work item present with `status: proposed`, `blocked` a bare YAML false, and,
beyond the recommendation above, every `depends_on` entry present with
`status: resolved`. It denies on the first failure, quoting `blocked_reason`
word for word, and tells Claude to keep any "After that (not actionable yet)"
line in its closing text. A failed fetch or an unreadable item denies. With no
offered ID, or outside an LRH project, it makes no decision. It reads live
state on every call, so a settled decision stops denying once it is on
`origin/main`. Limits stay as listed above: Claude only, the desktop box only
(no `AskUserQuestion` until its payload is tested), only questions that name
the work item after the command (revised below), and nothing that lives only in
chat. The
backlog entry ("Deferred: a PreToolUse hook on the closing-question box") is
closed.

Revised (`WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS`): as first built, an ID not
written directly after the command was not checked, so "Implement WI-X now
with /lrh-execute?" got through. Now, when a command is present and no `WI-*`
or `WS-*` ID directly follows any command, every `WI-*` ID in `ask` and the
labels is checked, skipping items already `resolved` on `origin/main`. A
workstream offer turns this off. When one ID does follow a command, other IDs
are still ignored. The cost is a possible false deny for an item that is only
mentioned; the reason asks Claude to remove the command or the ID.

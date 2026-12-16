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
3. **Hook (optional, Claude only).** A `PreToolUse` command hook could deny an
   offer to run `/lrh-execute <WI>` while that WI is blocked. Deferred.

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

Tested 2026-12-13 with a logging-only `PreToolUse` command hook in a scratch
folder's `.claude/settings.local.json`, in a new desktop session. It fired for
`mcp__ccd_turn__update_plan` and `mcp__ccd_turn__wrap_up`. Its input carried
`tool_input.ask`, `tool_input.actions[].label` and
`mcp_server: {name: ccd_turn, source: sdk, built_in: true}`. Deny behavior was
not tested.

Not built. Reasons to wait: without D1-D3 there is no flag to check; a deny
leaves the app's request to call `wrap_up` unmet (Claude must retry with a
different question or end with no box); it needs `lrh` on `PATH` and a cwd in
an LRH repo; and checked-in project settings would affect every contributor.
Revisit as its own work item after D1-D4 land, starting with a deny test.
Tracked in `project/design/backlog.md` ("Deferred: a PreToolUse hook on the
closing-question box").

---
resolution: null
blocked_reason: null
blocked: false
id: WI-GATE-CHOICE-RENDER-ADAPTER
title: "Name each target's structured-choice tool in the rendered Gate presentation section"
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-INVOCATION-AND-GATE-RESET
  - WS-LRH-SIGNED-GATE-ANSWERS
related_design:
  - "project/design/gate_structured_choice_spike.md"
  - "src/lrh/skills/_shared/gate-presentation.md"
depends_on:
  - WI-GATE-CONFIRM-RENDERING
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - change_gate_cardinality_or_consent_policy
  - edit_gate_definition_regions
acceptance:
  - "When installed for Codex, each skill's Gate presentation section names `request_user_input` as the choice prompt and says it is available only in Plan mode, falling back to listing the replies in the closing text otherwise"
  - "When installed for Antigravity, each skill's Gate presentation section names `ask_question` as the choice prompt, after the Antigravity points the spike left unverified are re-checked and the result is recorded in the spike note"
  - "Claude installs keep `AskUserQuestion` and the desktop next-step box wording unchanged"
  - "The canonical source text and every GATE-DEFINITION region are unchanged; only the rendered copies differ, and installer tests cover each target's output"
  - "The gate-presentation packaging test still passes for every install tree"
  - "lrh validate reports 0 errors and the test suite passes"
required_evidence:
  - lrh_validate
  - run_tests
artifacts_expected:
  - "src/lrh/skills/installer.py"
  - "tests/skills_installer_test.py"
  - "tests/packaging_tests/skills_gate_presentation_test.py"
  - "project/design/gate_structured_choice_spike.md"
  - ".agents/skills/ and .gemini/plugins/lrh/skills/ reinstalled copies"
---

# Name each target's structured-choice tool in the rendered Gate presentation section

## Summary

`WI-GATE-CONFIRM-RENDERING` gave every gate-bearing skill a Gate presentation
section that says to offer a gate's declared replies "as a structured choice
when the environment provides one", naming only `AskUserQuestion` as an
example. Its spike (`project/design/gate_structured_choice_spike.md`) found
that Codex has `request_user_input` (Plan mode only by default) and
Antigravity has `ask_question`. This item makes the Codex and Antigravity
render adapters add one sentence naming the target's own tool, so agents on
those platforms reach for it.

## Problem / Context

The installer renders one `SKILL.md` source to Claude, Codex and Antigravity
(`src/lrh/skills/installer.py`, `CodexSkillRenderer` and
`AntigravitySkillRenderer`). The adapters do not rewrite tool names in prose,
so the shared text cannot say "use `request_user_input`" without telling
Claude agents to call a tool they lack. A per-target sentence, added at
render time, avoids that.

### Duplication search

- In-repo: no adapter rewrites gate text today. Option C in
  `WI-GATE-CONFIRM-RENDERING` (a capability-negotiation layer) was deferred
  until this evidence existed; this item is the smallest form of it.
- External: none.
- Recommendation: proceed.

### Demand search

- Requested by `WI-GATE-CONFIRM-RENDERING` acceptance ("If the spike finds a
  viable primitive, a follow-up work item is drafted").

## Scope

- Add per-target wording to the Codex and Antigravity renderers for the
  `## Gate presentation` section only.
- Re-check the unverified Antigravity points and record the result in the
  spike note.

## Required Changes

1. In `CodexSkillRenderer`, append to each rendered Gate presentation section
   one sentence naming `request_user_input`, with the Plan-mode limit and the
   closing-text fallback.
2. In `AntigravitySkillRenderer`, do the same for `ask_question`, after the
   Antigravity re-check.
3. Add installer tests for both targets and keep the packaging test passing.
4. Reinstall the local Codex and Antigravity trees.

## Non-Goals

- No change to which gates exist, what a reply authorizes, or who may answer.
- No MCP elicitation route: Antigravity does not document it, and on Codex the
  server drives it, not the model.
- No change to Claude's rendering.

## Acceptance Criteria

Consult the `acceptance:` frontmatter field, which is the authoritative list.

## Validation

- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh skills status --target codex --local`
- `lrh skills check --target antigravity --local`

## Risk Notes

- `request_user_input` is source-level Codex behavior, not documented; a Codex
  release could rename or remove it. The sentence keeps the closing-text
  fallback for that reason.
- If the Antigravity re-check finds `ask_question` is limited to `/plan` or
  `/grill-me`, drop the Antigravity half rather than overclaiming.

## Open Questions

- Should the Codex sentence suggest entering Plan mode for gate-heavy runs, or
  only describe the limit?

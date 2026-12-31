# Focus design session handoff

Written 2026-12-18 and saved here 2026-12-22. It hands the deferred decisions of
`WS-LRH-FOCUS-MODEL` to a new session. It is a session prompt, not a decision
record. Its facts were true when written, so check them before relying on them.
The decisions belong in the workstream file.

## Prompt

Paste the block below into a new session.

```text
Hold the focus design session for LRH. Read, in order: project/design/proposals/adopted/lrh-multi-focus-support/00_proposal.md, project/workstreams/proposed/WS-LRH-FOCUS-MODEL.md, and the "design session" mention in project/work_items/proposed/WI-LRH-PROJECT-UPDATE-SKILL.md. Both baseline work items are merged (PRs #910 and #947): active leaves no longer depend on focus, and only a focus with status: active counts as the focus.

Decide, with the owner, the three deferred items, so the workstream's last exit criterion (each scheduled as a work item or dropped, reason recorded) can be met:
1. A read-only focus registry (focus/proposed/) with lrh serve focus views.
2. What to do with the unused precedence resolver: wire it in, remove it, or keep it as a tested library that nothing consumes yet (the adopted proposal's interim choice).
3. Whether to allow several active foci.

Facts to carry in. The owner describes threads as cutting across workstreams, so threads may be many-to-many with workstreams, which would weaken the "umbrella focus with parent workstreams" interim advice. LCATS has two or three concurrent threads and a stale current_focus.md, and that interim advice hasn't been applied there. resolve_precedence and project_summary_from_core_state have no production callers, so check callers before designing around either. Several active foci are to be revisited only if a project still needs them after the proposal's Decisions 1-6 land. They would require updating precedence_semantics.md in the same change set, a primary-wins tie-break, amending the singular-focus statements in design.md and humans.md, and extending RuntimeInvocation.focus_id to match any active focus.

Present options with trade-offs and a recommendation per item. Don't implement anything. Record each decision in WS-LRH-FOCUS-MODEL, and create work items only for what's chosen.
```

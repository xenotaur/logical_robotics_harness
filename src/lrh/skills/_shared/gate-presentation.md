# Gate Presentation

Canonical text for how an LRH skill shows a human gate
(`WI-GATE-CONFIRM-RENDERING`; `PROP-LRH-SIGNED-GATE-ANSWERS` Decision 9).
This file is not installed with the skills, so every gate-bearing `SKILL.md`
carries the rule below word for word in its own `## Gate presentation`
section, and declares each gate's valid replies next to that gate.
`tests/packaging_tests/skills_gate_presentation_test.py` pins every copy in
every install tree and fails when a skill with a confirm gate lacks the rule.

The rule governs how a gate is shown. It never changes which gates exist, how
many times the human is asked, what a reply authorizes, or who may answer:
those stay with each gate's own text and with `DEC-SINGLE-ASK-RUN-GATES`,
`DEC-AGENT-EXECUTED-MERGE-GATE` and `DEC-DELIBERATE-CHAIN-INITIATION`. New
blocks sit outside `<!-- GATE-DEFINITION -->` regions, so adding or editing
them does not make skip consent stale.

## The rule

**Gate presentation** (`WI-GATE-CONFIRM-RENDERING`; canonical text:
`_shared/gate-presentation.md`). Show each gate in this skill the same way:

- Put the ask at the end of your final top-level message for the turn, after
  the material it asks about. Never leave it inside intermediate tool output,
  a collapsible log or a progress note, and end the turn there.
- Offer the gate's declared valid replies as a structured choice when the
  environment provides one, with the recommended reply first. In the Claude
  desktop app this is the closing next-step box: its question is the gate's
  ask and its buttons are the first replies, as many as the box allows; name
  any others in the closing text. Elsewhere use the environment's own choice
  prompt (for example `AskUserQuestion`), or list the replies in the closing
  text when there is none.
- Always leave a way to stop and ask for guidance: a declared "Stop" or "Not
  now" reply, or the free-text answer the choice allows.
- A reply outside the list is still a reply. Read it under the gate's own
  rules; do not force it into the nearest listed option.

The declared replies change how the ask is shown, not what it covers or who
may answer it.

## Declaring valid replies

Each gate carries one line next to it, outside any `GATE-DEFINITION` region:

```markdown
**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Approve plan" · "Adjust plan" · "Stop".
```

Keep each reply to one to three words: in the desktop box a reply is a button
label. Where one reply must answer two questions (a merge plus a workstream
exit-criteria question at `/lrh-land` Step 6), the replies say so ("Merge,
criteria met" / "Merge only"). A later signed-answer question record
(`WI-GATE-QUESTION-RECORD`) reuses the same list as its valid answers.

## Sites carrying the rule

| Skill | Gates with declared replies |
|---|---|
| `/lrh-implement` | Step 4 confirm plan |
| `/lrh-closeout` | Step 4 confirm gate |
| `/lrh-work-item` | Step 5 user confirms; Step 11 workstream update |
| `/lrh-workstream` | Step 5 user confirms |
| `/lrh-proposal` | Step 5 user confirms |
| `/lrh-create-skill` | Step 4 user confirms |
| `/lrh-review-response` | Step 4 confirm gate |
| `/lrh-confirm-fixes` | Step 2 empty-thread gate; Step 4 confirm gate |
| `/lrh-readiness` | Step 4 confirm gate |
| `/lrh-doc-audit` | Step 7 confirm gate |
| `/lrh-doc-organize` | Step 6 confirm gate |
| `/lrh-doc-work` | Step 7 confirm gate |
| `/lrh-work-audit` | Step 7 confirm gate |
| `/lrh-execute` | Step 2 chain authorization gate |
| `/lrh-land` | Step 2 chain authorization gate; Step 6 merge and closeout |
| `/lrh-config-gates` | Steps 3, 3b and 4; Step 5 push |
| `/lrh-config-skills` | Step 3; Step 4 push |
| `/lrh-export-claude` | Step 3 confirm before writing |
| `/lrh-export-codex` | Step 3 confirm before writing |
| `/lrh-export-antigravity` | Step 2 confirm before writing; Step 3 overwrite confirm |
| `/lrh-steward-start` | Step 4 confirm gate |
| `/lrh-steward-resume` | Step H3 hand over; Step R1 run still open; Step R3 take over |

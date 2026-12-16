---
id: WS-LRH-SIGNED-GATE-ANSWERS
kind: planning_node
title: "LRH Signed Gate Answers"
status: proposed
stage: designed
origin: design_review
owner: anthony
contributors:
  - anthony
summary: "Deliver PROP-LRH-SIGNED-GATE-ANSWERS: gates publish a question record, the maintainer answers from one place with a Touch ID-backed signature, and a session acts on an answer only after lrh approval verify accepts it, falling back to the live ask otherwise."
rationale: "Every gate answer must be typed into its own session today, and relayed approvals are refused by design; a 2026-12-13 acceptance test showed a session will act on a verified signed answer under a project rule plus the maintainer's opt-in, and refuses invalid ones."
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_design:
  - "project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md"
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md"
  - "project/design/proposals/adopted/lrh-chain-defaults/00_proposal.md"
work_items:
  - WI-GATE-CONFIRM-RENDERING
  - WI-GATE-QUESTION-RECORD
  - WI-LRH-APPROVAL-VERIFY
  - WI-LRH-APPROVE-SIGNER
  - WI-DEC-SIGNED-GATE-ANSWERS
  - WI-LRH-STEWARD-GATE-NUDGES
exit_criteria:
  - "The phase-1 gate (/lrh-land Step 6, PROP-LRH-SIGNED-GATE-ANSWERS Decision 6) declares its valid replies, and in the Claude desktop app its next-step box buttons are exactly those replies"
  - "lrh approval verify exists with tests covering a valid answer, a bad signature, an unknown signer, a wrong namespace, a record that does not match the caller's live repository, PR, gate, head SHA or session id, a changed or stale plan hash, a reply that is not allowed, an expired answer and a replayed nonce; its default check mode never spends a nonce; and every failure falls back to the live ask"
  - "lrh approve lists pending question records, shows each record's question and full presented plan before signing, and signs only with a key that requires Touch ID or a security-key touch; the trust anchor setup is documented and root-owned"
  - "DEC-SIGNED-GATE-ANSWERS is recorded, AGENTS.md and /lrh-land Step 6 accept a verified signed answer only under the stored opt-in and human-initiated-invocation evidence, and a model-initiated run never does"
  - "At least one real PR has been merged and closed out through /lrh-land on a signed answer delivered by a steward nudge, and one deliberately invalid answer was refused, with both recorded in execution records"
  - "Every work item listed in work_items is resolved; step 7 (the LRH Console window) is filed in a follow-on workstream, not here"
---

# LRH Signed Gate Answers

## Purpose

This workstream delivers `PROP-LRH-SIGNED-GATE-ANSWERS`: the maintainer
answers LRH gate questions from one place, with a signature only they can
make, instead of typing each answer into its own Claude Code desktop session.
Each step is useful on its own, and the live ask keeps working throughout.

## Scope

- Declared valid replies per gate, used for the desktop box buttons.
- The question record format and publishing, extending the steward
  snapshot's `ask`.
- `lrh approval verify`, the nonce store and the root-owned trust anchor.
- `lrh approve`, the terminal signer.
- `DEC-SIGNED-GATE-ANSWERS`, the opt-in, and `/lrh-land` Step 6 acceptance.
- Steward nudges that tell a session its answer is ready.
- Not here: the LRH Console approval window and its own signer go to a
  follow-on workstream.

## Prior Art Check

### Duplication search

- `WI-GATE-CONFIRM-RENDERING` covers structured-choice gate phrasing in
  general; it is amended and adopted here as step 1, not duplicated.
- `WS-LRH-SESSION-STEWARD` builds the steward and snapshot this workstream
  extends; it does not sign or relay approvals, and this workstream keeps
  that.
- No other workstream covers signed approvals.

### Demand search

- The steward's 2026-12-13 question and its follow-up note asking for a
  better approval path for gates.

## Work Items

1. `WI-GATE-CONFIRM-RENDERING` (amended): gates declare their valid replies;
   the desktop box buttons are exactly those. Exit criterion 1 names only the
   phase-1 gate because signed answers need only that one; the work item
   itself still covers every gate, and the closure criterion requires it.
2. `WI-GATE-QUESTION-RECORD`: question record schema and publishing.
3. `WI-LRH-APPROVAL-VERIFY`: `lrh approval verify`, nonce store,
   trust-anchor guide.
4. `WI-LRH-APPROVE-SIGNER`: `lrh approve` terminal signer, using a
   Secretive Secure Enclave key.
5. `WI-DEC-SIGNED-GATE-ANSWERS`: `DEC-SIGNED-GATE-ANSWERS`, opt-in,
   `/lrh-land` Step 6.
6. `WI-LRH-STEWARD-GATE-NUDGES`: steward nudges and the real-PR dogfood
   (depends on 5 and on `WI-LRH-STEWARD-SNAPSHOT-BUILD`).
7. LRH Console approval window and signer (deferred to a follow-on
   workstream).

The proposal's open decisions were settled on 2026-12-15, and steps 2–6
were filed the same day. Steps
1 and 5 edit gate-definition text, which invalidates skip consent. Step 5
depends on step 1, so they are two batches: land each step's gate edits in one
PR and re-grant consent after each.

## Exit Criteria

See frontmatter `exit_criteria`.

## Non-Goals

- No GitHub-side enforcement of merges in this workstream.
- No signing by the steward or any agent.
- No change to review-fix approvals (separate investigation
  `WI-REVIEW-RESPONSE-BATCH-SURVEY`).
- No Codex or Antigravity support in phase 1. `WI-GATE-CONFIRM-RENDERING`'s
  spike note only reports whether those tools have a structured-choice
  primitive; it adds no support.

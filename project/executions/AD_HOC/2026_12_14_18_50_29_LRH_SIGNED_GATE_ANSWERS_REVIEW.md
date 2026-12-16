---
execution_id: 2026_12_14_18_50_29_LRH_SIGNED_GATE_ANSWERS_REVIEW
prompt_id: PROMPT(AD_HOC:LRH_SIGNED_GATE_ANSWERS_REVIEW)[2026-12-14T18:48:38+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_15_LRH_SIGNED_GATE_ANSWERS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/921
commit: e99068fa39e23caa7bf08b844a20dc300ff08151
agent: claude-code (claude-opus-5-5)
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/921
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
created_at: 2026-12-14T18:50:29+00:00
---

# Summary

Address the two Copilot review comments on PR #921 (PROP-LRH-SIGNED-GATE-ANSWERS) inside /lrh-land Step 4; the maintainer approved fixing both at the review-response confirm gate.

# Result

Both comments were valid; both fixed in commit 5e6e7e09 (proposal only).

1. discussion_r4907374139 — a plan hash alone cannot replace Step 6's full preview. Fixed: Decision 1's question record now carries the question text and the full presented plan (merge command, closeout plan table with every record's session transcript, WI resolution text, WS exit criteria), hashed over its canonical serialization; Decision 4's verifier recomputes the hash from that text; Decision 8's signer shows the full plan before signing.
2. discussion_r4907374163 — "Merge only" vs running the whole previewed closeout. Fixed: Decision 7 now routes a verified answer through Step 6's reply classification (lrh-land/SKILL.md:468-510), so "Merge only" never closes a workstream or adopts a proposal, and Step 7's live ask on material divergence (lrh-land/SKILL.md:621-636) stays.

Skipped: none. Pushed directly to the PR branch.

# Validation

`lrh validate`: 0 errors, 1 pre-existing warning (OWNER_NOT_IN_CONTRIBUTORS on resolved WI-LRH-DURABLE-MANUAL-RUN-STATE). Cited line ranges checked against src/lrh/skills/lrh-land/SKILL.md on the branch.

# Follow-up

Threads are resolved by /lrh-confirm-fixes (lrh-land Step 5), not here.

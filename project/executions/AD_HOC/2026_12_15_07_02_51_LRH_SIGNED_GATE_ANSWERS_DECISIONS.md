---
execution_id: 2026_12_15_07_02_51_LRH_SIGNED_GATE_ANSWERS_DECISIONS
prompt_id: PROMPT(AD_HOC:LRH_SIGNED_GATE_ANSWERS_DECISIONS)[2026-12-15T07:02:15+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/935
commit: 8529fef7a85ce5123e6f72d1c419345334a9a3ba
agent: claude-code (claude-opus-5-5)
instruction_source: project/design/proposals/proposed/lrh-signed-gate-answers/00_proposal.md
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
created_at: 2026-12-15T07:02:51+00:00
---

# Summary

Record the maintainer's choices for the three open decisions in PROP-LRH-SIGNED-GATE-ANSWERS and fold the PR #921 self-review findings into WS-LRH-SIGNED-GATE-ANSWERS.

# Result

The maintainer approved all three recommendations live on 2026-12-15 ("Yes, as recommended"):

- Decision 2: (i) Secretive Secure Enclave key now; (ii) FIDO as the multi-machine fallback; (iii) an LRH signer with the Console stage. Grounded locally: MacBookPro18,4 with Touch ID enrolled; no security key attached; /usr/bin/ssh-keygen (OpenSSH_10.5p1) fails `-t ed25519-sk` with "No FIDO SecurityKeyProvider specified".
- Decision 5: (c) confirmed; "user-local" corrected to per-clone with the agent-writable limit stated.
- Decision 6: phase 1 is /lrh-land Step 6 only.
- Proposal Open Questions and Implementation Plan updated; updated_on 2026-12-15.
- WS: exit criterion 1 scoped to the phase-1 gate; signer criterion says full presented plan; closure criterion covers listed work items with step 7 moved to a follow-on workstream; Codex/Antigravity spike clarified as not support; steps 4-5 no longer wait on decisions.

# Validation

`lrh validate`: 0 errors, 1 pre-existing warning (OWNER_NOT_IN_CONTRIBUTORS on resolved WI-LRH-DURABLE-MANUAL-RUN-STATE).

# Follow-up

File WS steps 2-6 as work items; remaining non-blocking findings from PR #921 (verifier test list omits the namespace check and never checks the session id; resolution text must be settled before a signed record; Decision 9's no-WS and criteria-'n' paths) belong in those work items.

---
execution_id: 2026_12_15_19_57_32_FIX_GATE_STALENESS_INSTALLED_TARGET_PR649_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:FIX_GATE_STALENESS_INSTALLED_TARGET_PR649_CLOSEOUT_NOTE)[2026-12-15T19:57:28+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_08_29_06_10_00_FIX_GATE_STALENESS_INSTALLED_TARGET
pr: https://github.com/xenotaur/logical_robotics_harness/pull/649
commit: cf41c76686a4992bfeebb819aca93dd83e2b8570
created_at: 2026-12-15T19:57:32+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/649
session_transcript: claude-app:23a15fdd-6d6c-4d84-a7be-960a54769157
---

# Summary

Backfilled CHAIN-NOTE record for `/lrh-land` Step 7 of PR #649
(`WI-GATE-STALENESS-INSTALLED-TARGET-FINGERPRINT` implementation). The
primary record's body is immutable, so the CHAIN-NOTE goes in this new
`_CLOSEOUT_NOTE` record. It was omitted from the original closeout
(commit `56c5a309`), which landed the four PR-linked execution records and
resolved the WI but never wrote a CHAIN-NOTE. The omission was caught by
`/lrh-work-remains` on 2026-12-15 and backfilled here at the user's
direction; the figures below are taken from the landed #649 review and
confirm records, not from memory.

# Result

One review-response round and one confirm-fixes round ran on PR #649.
The automatic first-push review (Copilot + Codex) on commit `b9db14c0`
surfaced 8 comments, then 4 more on the same commit in a second triage
pass. At confirm-fixes, 9 threads were resolved after fixes and 2
Unaddressed threads were deliberately left open with rationale. The real
P1 findings were a `_shared/chain-defaults.md` watch entry that the
installer never copies to any install target, and a single-target watch
that missed other configured targets.

`/lrh-land` Step 5's recovery gate fired on the two deferred threads
(`record_fingerprints` had no production caller; whole-file vs.
marker-scoped fingerprinting). The user answered **defer**, with the
merge executed by the agent. PR #649 merged as `cf41c766`.

CHAIN-NOTE:

```text
cycles=1; stops=0; gates=[chain-auth, defer, merge]; friction=gh pr merge --delete-branch failed on the local worktree lock and left the remote branch undeleted (removed by hand); closeout omitted this CHAIN-NOTE until backfilled; self_review_rounds=2; bot_rounds=1; note="review caught a real _-prefix install-exclusion bug and a multi-target gap; two Unaddressed threads deferred by the user at the recovery gate"
```

# Validation

- `lrh validate` run after this record was written (see PR for result).
- Source figures checked against the landed
  `..._IMPL_REVIEW.md` and `..._IMPL_CONFIRM.md` records on `main`.

# Follow-up

- Marker-scoped fingerprinting (Codex P2 on #649) still has no tracking
  work item that this author could find by filename.
- The unresolved Codex P1 thread on PR #512 is being replied to and
  resolved separately; this record does not itself do that.

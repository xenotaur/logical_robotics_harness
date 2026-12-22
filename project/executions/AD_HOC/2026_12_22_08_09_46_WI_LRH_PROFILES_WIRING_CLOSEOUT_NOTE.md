---
execution_id: 2026_12_22_08_09_46_WI_LRH_PROFILES_WIRING_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_LRH_PROFILES_WIRING_CLOSEOUT_NOTE)[2026-12-22T08:09:46+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_18_21_53_54_WI_LRH_PROFILES_WIRING
pr: https://github.com/xenotaur/logical_robotics_harness/pull/972
commit: c566256d96c9d0412e3d18f63e86a0d855d40568
created_at: 2026-12-22T08:09:46+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/972
session_transcript: claude-app:8be6b358-6c88-44bd-993d-661852da828c
---

# Summary

Closeout note for PR #972 (creation of WI-LRH-PROFILES-WIRING), landed via /lrh-land. The primary record is immutable, so the CHAIN-NOTE lives here.

# Result

PR #972 merged as c566256d (merge commit, SHA-locked to head e19d3c8a) after the owner replied "Merge, ho!". The primary, two _REVIEW, _CONFIRM and two _CONFIRM_SELFREVIEW records were landed. The work item stays proposed: this PR only created it.

CHAIN-NOTE: cycles=2; stops=0; gates=[review-response, fix-before-merge, merge]; friction=spec-gaps; self_review_rounds=2; note="Chain-init confirmation skipped under valid consent; first self-review found real gaps in the drafted work item, fixed before merge at the owner's choice"

Five non-blocking findings from the second self-review, with the handling presented at the merge ask (to be put into the implementation run plan):
1. Required Change 3 wins for meta init: an ambient LRH_PROFILE with --mode local or hybrid, or a workspace root argument, is rejected there, despite the general statement that an ambient profile gives way.
2. "default" or an empty name counts as no profile selected.
3. --profile with --mode global uses the profile, since that mode never consults LRH_CONFIG or LRH_WORKSPACE.
4. A bad LRH_PROFILE in lrh request commands also gives a clean error.
5. serve fails at startup on a bad profile, and the profile-not-in-use warning goes to stderr.

# Validation

Merge state verified MERGED before closeout; lrh validate and closeout-sync results are in the closeout commit.

# Follow-up

Implement WI-LRH-PROFILES-WIRING with /lrh-execute, carrying the five points into the run plan; then create the Console and docs work items.

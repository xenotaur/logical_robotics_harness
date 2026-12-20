---
execution_id: 2026_12_14_20_14_03_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_SELFREVIEW)[2026-12-14T20:14:02+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_19_46_24_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/908
commit: 7215ed1fd9d2539cb155c9160aad87a90eb51f4f
created_at: 2026-12-14T20:14:03+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/908
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Substitute review for PR #908 (`WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`) in PR mode
(`/lrh-self-review --pr`), run from `/lrh-land` Step 5. Copilot reviewed only
an early push (`c6e41839`), so head `b9f1d088` had no hosted review. A
cold-context subagent got the PR URL, the head SHA and the PR-mode review
prompt, and was asked to label each finding BLOCKING or NON-BLOCKING.

# Result

- **Verdict:** 0 blocking, 3 non-blocking. Safe to merge as-is.
- **Confirmed by the reviewer:** `lrh validate` 0 errors and readiness
  `ready`, both on the branch and with the PR files overlaid on current
  `origin/main`; the Copilot test-path fix is in the diff and
  `tests/control_tests/validator_test.py` exists; every cited source,
  doc and test precedent exists; Required Changes 1 and 3 match the
  proposal's Decisions 4 and 7.
- **Non-blocking findings** (1 re-checked by the main session):
  1. The proposed `related:` shape rule still misses existing values:
     "harness PR #441 (round 6, Codex)" (`project/design/backlog.md:241`),
     "PR #720, #733 (closeout), #738" (`:2060`), and free prose such as
     "Codex app-server" (`:1184`), which would fall through to "backlog
     entry ID". Suggestion: warn when a fallback value is not
     lowercase-kebab.
  2. `WS-PER-FILE-BACKLOG`'s first Open Question (`:152`, whether item 1
     waits for adoption) is now answered by the work item and can be marked
     answered.
  3. The adoption gate is prose-only (`depends_on: []`, readiness `ready`),
     so `/lrh-execute WS-PER-FILE-BACKLOG` could pick the item up early.
     Required Change 2 amends Decision 4 during implementation, after
     adoption; folding the `related:` rule into Decision 4 before adoption
     avoids adopting a known-flawed rule. `related_design` will also go
     stale when the proposal moves to `adopted/`.
- This record is committed with the closeout on `main`, not on the PR, so it
  does not create a new unreviewed PR head.

# Validation

- CI green on head `b9f1d088` (all 5 checks); 0 unresolved review threads.
- `lrh validate`: 0 errors after closeout.

# Follow-up

- Before adopting `PROP-LRH-PER-FILE-BACKLOG`: settle the `related:` rule in
  Decision 4 (findings 1 and 3) and mark the workstream's first Open
  Question answered (finding 2).

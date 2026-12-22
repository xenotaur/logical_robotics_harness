---
execution_id: 2026_12_20_22_54_04_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION:WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_CLOSEOUT_NOTE)[2026-12-20T22:54:04+00:00]
work_item: WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION
status: landed
rerun_of: 2026_12_19_22_23_39_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION
pr: https://github.com/xenotaur/logical_robotics_harness/pull/980
commit: e03ad68670bfe2315cc943532485182db9d221d7
created_at: 2026-12-20T22:54:04+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/980
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Closeout of PR #980, implementing WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION.

# Result

```text
cycles=1; stops=0; gates=[chain, merge]; friction=none; self_review_rounds=1; bot_rounds=1; note="Baseline and post-move test counts matched at 3056; no review findings needed a fix."
```

Non-blocking findings carried forward:

1. `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` was left naming
   `tests/cli_tests/backlog_test.py`, because PR #973 was open and implements
   it at that path.
2. `backlog_test.py` (PR #973) and `branches_test.py` (PR #700) need
   classifying, and moving if they test a subcommand through `main.py`, once
   those PRs land.
3. `project/design/proposals/adopted/lrh-secrets-command/00_proposal.md:292`
   still names `tests/cli_tests/secrets_test.py`; read as historical narrative.

# Validation

- CI green and no unresolved threads at `283abfc8` immediately before merging.

# Follow-up

- Items 1 and 2 above.
- WI-META-TESTS-LAYOUT-AUDIT can now run against the completed layout.

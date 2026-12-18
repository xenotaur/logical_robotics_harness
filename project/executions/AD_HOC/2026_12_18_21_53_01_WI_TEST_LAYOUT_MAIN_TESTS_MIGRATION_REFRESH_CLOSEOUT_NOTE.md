---
execution_id: 2026_12_18_21_53_01_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_REFRESH_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_REFRESH_CLOSEOUT_NOTE)[2026-12-18T21:53:00+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_17_03_22_51_WI_TEST_LAYOUT_MAIN_TESTS_MIGRATION_REFRESH
pr: https://github.com/xenotaur/logical_robotics_harness/pull/960
commit: fff41033114e1677bb03e09f3f63130ed809160b
created_at: 2026-12-18T21:53:01+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/960
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Closeout of PR #960, which refreshed the planning artifact
WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION. The PR has no work-item record, so this
note sits with its AD_HOC records.

# Result

```text
cycles=1; stops=1; gates=[split, ci-failure, merge]; friction=CI failed on an unrelated validation error from main; self_review_rounds=1; bot_rounds=1; note="Stopped on the failing check, then merged main into the branch after the user said to continue."
```

The work item stays `proposed`: the PR changed the plan, not the tests.

Non-blocking findings from the cold-context review:

1. `project/design/proposals/adopted/lrh-secrets-command/00_proposal.md:292`
   names `tests/cli_tests/secrets_test.py` in the present tense. The reviewer
   read it as historical. The work item's instruction to search for old paths
   and judge each statement covers it.
2. The PR description still mentioned PR #949 as open; corrected before merge.

The migration itself was not rehearsed: two attempts to run it in a scratch
copy were denied, so the file and path lists come from reading the code.

# Validation

- CI green and no unresolved threads at `9948e874` immediately before merging.

# Follow-up

- Implement WI-TEST-LAYOUT-MAIN-TESTS-MIGRATION.
- PR #700 adds `tests/cli_tests/branches_test.py` and was open with conflicts
  on 2026-12-18.

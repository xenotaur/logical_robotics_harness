---
execution_id: 2026_12_20_23_46_51_WI_CLOSING_QUESTION_HOOK_REVIEW
prompt_id: PROMPT(AD_HOC:WI_CLOSING_QUESTION_HOOK_REVIEW)[2026-12-20T23:06:12+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_20_22_49_29_WI_CLOSING_QUESTION_HOOK
pr: https://github.com/xenotaur/logical_robotics_harness/pull/983
commit: 125efe847b1f537d68b8bb51663b7529b69380b3
created_at: 2026-12-20T23:46:51+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/983
session_transcript: claude-app:b6200e71-5fed-4818-a217-c1f777be47f6
---

# Summary

Review-response round 1 on PR #983: three bot findings fixed in one commit.

# Result

Fixed in c513f810 (pushed to the PR branch after the user approved "Apply fixes" at the gate):

- Codex (discussion_r4995430401): the offer and path regexes now accept lowercase letters and underscores, matching the work-item ID grammar in `src/lrh/work_items/validate.py`.
- Copilot (discussion_r4995445508): `run_git` decodes git output as UTF-8 with `errors="replace"`, so undecodable bytes can no longer raise UnicodeDecodeError and let the offer through.
- Copilot (discussion_r4995445528): a present `depends_on` that parses to null is now denied as unreadable. Checked first that no work item on main parses to null.

The `wi-closing-question-hook-review` slug already had landed records from PR #963; the user approved a rerun under the same slug. This record was kept off the PR branch and filed at closeout.

# Validation

- `PYTHONPATH=src:. python3 -m unittest tests.closing_question_hook_test tests.cli_tests.hooks_test`: 42 tests OK on c513f810.
- `scripts/format --check`, `scripts/lint`, `lrh validate` (0 errors), `git diff --check origin/main...HEAD`: clean.
- PR CI green on c513f810.

# Follow-up

None from this round. A non-blocking note about null `depends_on` strictness is recorded in the closeout note.

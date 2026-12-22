---
execution_id: 2026_12_22_20_55_32_BACKLOG_SYMLINK_LINT_AND_SEARCH_KEYS
prompt_id: PROMPT(AD_HOC:BACKLOG_SYMLINK_LINT_AND_SEARCH_KEYS)[2026-12-22T20:50:43+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1002
commit: b250abc96a862847f760539f6f79918a44f4218c
created_at: 2026-12-22T20:55:32+00:00
agent: claude_app
instruction_source: 'Ad-hoc user request: fix the three issues recorded in the PR #973 closeout note'
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Fixed the three issues recorded in the PR #973 closeout note. The user chose
"Fix the three issues".

# Result

Opened https://github.com/xenotaur/logical_robotics_harness/pull/1002:

- `src/lrh/control/validator.py`: issue paths for symlinks that leave the
  project, or loop, name the link's own location instead of raising. The
  closeout note described the crash for the lint pass; it affected every
  artifact type, so the fix is in the shared path helper.
- `src/lrh/control/validator.py`: the frontmatter lint pass skips symlinks
  under `backlog/`, which makes the existing reference docs accurate.
- `src/lrh/control/work_item_policy.py`: a work item linked from outside the
  project takes its bucket from the link's location.
- `src/lrh/backlog_workflow.py` and `docs/reference/cli/backlog.md`: search
  matches nested frontmatter as `key: value` text.

# Validation

Run on `1c06e443`:

- Full Python suite: 3,297 tests pass, run as 25 `scripts/test` groups over
  four parallel workers. The total equals the count unittest discovery finds.
- `scripts/format --check --diff` and `scripts/lint`: clean.
- `lrh validate`: 0 errors, 1 warning that predates this change.
- The new tests fail against the source of `origin/main`.

# Follow-up

- `lrh validate` aborts with `UnicodeDecodeError` on a typed artifact that is
  not UTF-8 (`_parse_markdown_frontmatter` in `validator.py`). It is older than this
  change and does not involve symlinks.

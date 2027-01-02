---
execution_id: 2026_12_31_07_53_19_SESSIONS_DISCOVER_LIMITS_DOCS
prompt_id: PROMPT(AD_HOC:SESSIONS_DISCOVER_LIMITS_DOCS)[2026-12-31T07:45:26+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1039
commit: b6b6f10e
created_at: 2026-12-31T07:53:19+00:00
agent: claude_app
session_transcript: claude-app:d9d23a45-65f5-497f-8043-b8f04b86ae0d
---

# Summary

Document for users what `lrh sessions discover` does not cover, and record the
remaining gaps against PROP-LRH-EXECUTION-SESSIONS.

# Result

PR #1039 opened. Adds the manual steps to `docs/reference/cli/sessions.md`, a
`discover --help` description and a backlog entry.

PR #1011 merged first and moved the proposal to `adopted/` as `adopted` /
`implemented`, with `lrh snapshot` reporting deferred. This PR's own proposal
status updates were dropped in favor of that; it adds only a note under Stage 3
about the limits of `discover`.

# Validation

- `scripts/test`: 3408 tests OK (desktop tests not requested)
- `scripts/format --check --diff`, `scripts/lint`: pass
- `lrh validate`: 0 errors, 1 pre-existing warning

# Follow-up

- Merge PR #1039, then mark this record `landed`.
- Deferred gaps are in `project/design/backlog.md`.

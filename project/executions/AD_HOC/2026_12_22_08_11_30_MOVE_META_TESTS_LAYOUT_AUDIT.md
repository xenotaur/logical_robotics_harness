---
execution_id: 2026_12_22_08_11_30_MOVE_META_TESTS_LAYOUT_AUDIT
prompt_id: PROMPT(AD_HOC:MOVE_META_TESTS_LAYOUT_AUDIT)[2026-12-22T08:10:53+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/996
commit: 23113c679cc19b64f0acee1780e7d1bdf9996619
created_at: 2026-12-22T08:11:30+00:00
agent: claude_app
instruction_source: user request in session
session_transcript: claude-app:56e26950-a2c7-4fe5-acae-55216781527b
---

# Summary

Moved the `tests/meta_tests/` layout audit to
`project/audits/2026-12-20-meta-tests-layout-audit.md` at the user's request,
so it sits with the repository's other audits.

# Result

- Renamed the file with a dated prefix and added it to `project/audits/README.md`.
- Repointed the two proposed work items that cite it.
- Left execution records and the resolved WI-META-TESTS-LAYOUT-AUDIT unchanged.

# Validation

- `lrh validate` - 0 errors, 1 unrelated warning
- `lrh work-items readiness` - `prompt_ready: yes` for both repointed items
- `git diff --check` - clean

# Follow-up

None.

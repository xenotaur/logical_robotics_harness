---
execution_id: 2026_12_16_22_22_21_SKILLS_DOC_RELATED_DESIGN_REPOINT
prompt_id: PROMPT(WI-SKILLS-DOC-RELATED-DESIGN-REPOINT:SKILLS_DOC_RELATED_DESIGN_REPOINT)[2026-12-16T18:30:05+00:00]
work_item: WI-SKILLS-DOC-RELATED-DESIGN-REPOINT
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/954
commit: 81bd90b869fc8a27e8dd4c359d7cc22c73e03846
created_at: 2026-12-16T22:22:21+00:00
agent: claude_code
instruction_source: project/work_items/proposed/WI-SKILLS-DOC-RELATED-DESIGN-REPOINT.md
session_transcript: claude-app:b8ccff86-7173-4b64-858b-1dc6f386f062
---

# Summary

Repointed `related_design` in the three resolved doc-skills work items (audit,
organize, work) from `proposals/proposed/lrh-doc-skills/` to
`proposals/adopted/lrh-doc-skills/`.

# Result

PR #954 opened with one changed frontmatter line in each of the three files.
Prior art: no duplicate work item or open PR found. The session alias line for
`project/sessions/index.jsonl` is left to closeout.

# Validation

- `scripts/version tools`: ruff 0.15.12, black 26.3.1, pylint 2.16.2, Python 3.11.8; pyright not installed
- `scripts/format --check --diff`: 344 files unchanged
- `scripts/lint`: pass
- `scripts/test --log`: pass
- `lrh validate`: 0 errors, 1 unrelated warning (`OWNER_NOT_IN_CONTRIBUTORS`)
- `lrh work-items validate`: `unresolved-metadata-reference` warnings 129 to 126; none left for the three items

# Follow-up

`project/workstreams/resolved/WS-SKILLS-DOC.md` carries the same old path and
is outside this work item's scope.

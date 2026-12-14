---
execution_id: 2026_12_12_19_46_24_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS
prompt_id: PROMPT(AD_HOC:WI_LRH_BACKLOG_SCHEMA_AND_VIEWS)[2026-12-12T19:40:13+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/908
commit: 7215ed1fd9d2539cb155c9160aad87a90eb51f4f
created_at: 2026-12-12T19:46:24+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BACKLOG-SCHEMA-AND-VIEWS.md
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Create work item `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` via `/lrh-work-item` as
item 1 of `WS-PER-FILE-BACKLOG`: the backlog entry schema, frontmatter-only
`lrh validate` checks, and read-only `lrh backlog list|search` from
`PROP-LRH-PER-FILE-BACKLOG`.

# Result

- Wrote `project/work_items/proposed/WI-LRH-BACKLOG-SCHEMA-AND-VIEWS.md`
  (`type: deliverable`, `status: proposed`) with Summary, Problem / Context
  (prior-art and demand search), Scope, six Required Changes, Non-Goals,
  Acceptance Criteria, Validation, and Risk Notes.
- Carries finding 1 of the PR #890 substitute self-review: Required Change
  2 defines `related:` value shapes covering URLs, PR references and slash
  commands, and updates the proposal's Decision 4 to match.
- Implementation is gated on the proposal's adoption, following the
  `WS-LRH-MEMORY-COMMAND` precedent; the user confirmed the draft including
  this gate ("Yes, write it").
- Frontmatter values were inferred from this session's work and the
  `WI-LRH-MEMORY-READ-SIDE` precedent rather than a separate interview, and
  confirmed by the user before writing.
- Opened PR #908.

# Validation

- `lrh prompt check-execution --slug wi-lrh-backlog-schema-and-views
  --work-item AD_HOC`: no prior record.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.

# Follow-up

- Add the work item to `WS-PER-FILE-BACKLOG` `work_items:` if the user
  approves.
- Implement with `/lrh-execute WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` after
  `PROP-LRH-PER-FILE-BACKLOG` is adopted.

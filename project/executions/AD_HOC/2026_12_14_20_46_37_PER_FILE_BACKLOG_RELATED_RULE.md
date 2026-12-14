---
execution_id: 2026_12_14_20_46_37_PER_FILE_BACKLOG_RELATED_RULE
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_RELATED_RULE)[2026-12-14T20:46:36+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr:
commit:
created_at: 2026-12-14T20:46:37+00:00
agent: claude_app
instruction_source: 'PR #890 and #908 self-review findings (2026_12_12_03_00_14_PER_FILE_BACKLOG_WORDING_SELFREVIEW, 2026_12_14_20_14_03_WI_LRH_BACKLOG_SCHEMA_AND_VIEWS_SELFREVIEW)'
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Settle the `related:` value rule in `PROP-LRH-PER-FILE-BACKLOG` Decision 4
before adoption, so the proposal is not adopted with a rule already known to
be flawed. Addresses non-blocking findings from the PR #890 and PR #908
substitute self-reviews. Documentation only.

# Result

- Surveyed every `**Related:**` field in `project/design/backlog.md` on
  `origin/main` (41 fields, 189 values split on `;`): 70 bare paths, 32 PR
  references (most with notes, such as "harness PR #441 (round 6, Codex)"),
  81 annotated prose values, 4 slash commands, 2 planning IDs; 36 paths
  carry `:<line>` suffixes. LRH artifact IDs use prefixes beyond `WI-`,
  `WS-` and `PROP-` (`DEC-`, `FOCUS-`, `ROADMAP-`, `EV-`).
- Proposal Decision 4: each `related:` item is one bare reference with notes
  in the body; seven shapes read first-match-wins (URL, slash command, pull
  request, repository path with optional line suffix, LRH artifact ID,
  backlog entry ID, unrecognized). Decision 7 adds a shape warning. Decision
  9 adds how migration rewrites legacy `**Related:**` fields. `updated_on`
  bumped.
- `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: implements the rule instead of defining
  it (Problem / Context, Scope, Required Changes 2 and 3, acceptance, Risk
  Notes).
- `WS-PER-FILE-BACKLOG`: first Open Question marked answered (item 1 waits
  for adoption).
- The user confirmed the rule, including the bare-reference requirement over
  keeping prose allowed, before any file was edited ("Yes, write it").

# Validation

- `lrh prompt check-execution --slug per-file-backlog-related-rule
  --work-item AD_HOC`: no prior record.
- `scripts/format --check --diff`: 337 files unchanged.
- `scripts/lint`: test-framework guardrails OK.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.

# Follow-up

- Remaining before adoption: the proposal's other Open Questions
  (`project/backlog/` location, `deferred` status, legacy-file reads during
  transition, closed-entry migration, committed index).

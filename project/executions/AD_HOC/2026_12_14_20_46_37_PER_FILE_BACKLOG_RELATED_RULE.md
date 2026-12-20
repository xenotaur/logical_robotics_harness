---
execution_id: 2026_12_14_20_46_37_PER_FILE_BACKLOG_RELATED_RULE
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_RELATED_RULE)[2026-12-14T20:46:36+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/929
commit: bc3ea09481a63bbf801f696487d62e9753b89eb9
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

## Second commit: the remaining Open Questions (2026-12-15)

The user reviewed the five remaining Open Questions, stated positions on
location, legacy reads, and closed-entry migration, asked for a survey and
analysis of the location, `deferred`, and committed-index questions, and
approved writing the recommendations into this PR ("Yes, on #929").

- Survey: of the nine LRH-family repositories with local checkouts, six have
  backlogs, all at `project/design/backlog.md` (LCATS under `lcats/`), all
  titled "Design Backlog"; none uses `project/backlog/`. Taurcode and
  ReplicationVector (one entry each) were not in the downstream list.
- Decision 2: `project/backlog/` confirmed, citing the non-design share of
  entries and the path collision with the legacy file.
- Decision 4: `deferred` status (in `open/`, `revisit_when` required, 15 of
  LRH's 50 entries already read as deferred) and an optional `closed` date.
- Decision 6: committed-index options and conflict analysis, citing
  `project/sessions/index.jsonl` closeout races; no committed index.
  `list` hides `deferred` by default; `search` reads non-stub legacy files.
- Decision 7: `deferred` needs `revisit_when`; stray legacy `*backlog*.md`
  warning, recognising stubs by `type: backlog_pointer`.
- Decision 9: resolved and obsolete entries migrate to `closed/`;
  `/lrh-backlog-sweep` cleanup skill.
- Open Questions emptied with each answer recorded; Implementation Plan adds
  Taurcode, ReplicationVector, and item 5 (legacy sweep).
- `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` and `WS-PER-FILE-BACKLOG` updated to
  match, including a new workstream item 5 and exit criterion.

# Validation

- `lrh prompt check-execution --slug per-file-backlog-related-rule
  --work-item AD_HOC`: no prior record.
- `scripts/format --check --diff`: 337 files unchanged.
- `scripts/lint`: test-framework guardrails OK.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.

# Follow-up

- The proposal has no remaining Open Questions; adoption is the next step.
- `WS-PER-FILE-BACKLOG` still points `related_design` at
  `proposals/proposed/`, which goes stale on adoption.

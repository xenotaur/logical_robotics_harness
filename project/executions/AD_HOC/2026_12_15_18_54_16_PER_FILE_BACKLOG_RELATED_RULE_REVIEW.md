---
execution_id: 2026_12_15_18_54_16_PER_FILE_BACKLOG_RELATED_RULE_REVIEW
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_RELATED_RULE_REVIEW)[2026-12-15T18:54:16+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/929
commit: bc3ea09481a63bbf801f696487d62e9753b89eb9
created_at: 2026-12-15T18:54:16+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/929#discussion_r4920018701
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Address the one Copilot finding on PR #929 (thread
`PRRT_kwDOR7l1D87EC-yg`, on head `e4532bc0`): Decision 4's repository-path
shape ("contains `/`") also matched the annotated value the rule forbids
(`src/lrh/skills/lrh-land/SKILL.md (Step 4/Step 5)`) and a combined value
(`src/a.py; src/b.py`), so the Decision 7 shape warning would not have
fired on exactly the values the bare-reference rule exists to reject. Codex
reported no findings on the same head. The user approved the fix ("Yes, fix
it").

# Result

- Verified the finding against the current text: valid. Both example values
  contain `/` and matched shape 4.
- Proposal Decision 4: a bare check runs before classification (no `;`, no
  whitespace apart from the space in `PR #<n>`), and each shape must match
  the whole item rather than a prefix. A non-bare item is unrecognized.
  Shapes 1, 2, and 3 were reworded as whole-value forms; paths containing
  whitespace cannot be referenced.
- Correction (2026-12-15): an earlier version of this record said shape 4
  was also tightened. It was not: shape 4 still read "contains `/`", which
  the PR-mode substitute self-review on `1588e5a9` caught as a blocking
  finding; see `2026_12_15_19_58_42_PER_FILE_BACKLOG_RELATED_RULE_SELFREVIEW`.
- Proposal Decision 7: the warning covers items that are not bare as well
  as unmatched ones.
- `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: Required Changes 2 and 3, the
  frontmatter and body acceptance criteria, and Risk Notes now name the bare
  check, with tests for an annotated item, a `;`-joined item, and a path
  with a trailing note.

# Validation

- `lrh prompt check-execution --slug per-file-backlog-related-rule-review
  --work-item AD_HOC`: no prior record.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.
- `scripts/format --check --diff`: 337 files unchanged.
- `scripts/lint`: test-framework guardrails OK.

# Follow-up

- Hosted review bots in this repository review only when a PR opens, so
  this head needs a substitute self-review before landing.

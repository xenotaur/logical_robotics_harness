---
execution_id: 2026_12_12_01_19_59_PER_FILE_BACKLOG_WORDING_REVIEW
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_WORDING_REVIEW)[2026-12-12T01:19:59+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_05_02_19_20_PER_FILE_BACKLOG_WORDING
pr: https://github.com/xenotaur/logical_robotics_harness/pull/890
commit: 5ea3a22f9c5f41d72cc230ac85a62a03866d3178
created_at: 2026-12-12T01:19:59+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/890
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

Review-response round for PR #890 (per-file backlog wording fixes), run
inline from `/lrh-land` Step 4. Two open Copilot threads were triaged; both
were valid and fixed in
`project/design/proposals/proposed/lrh-per-file-backlog/00_proposal.md`.

# Result

- **Fixed — overstated motivation** (Copilot, `discussion_r4808478458`):
  the Background intro said no backlog format "tooling can edit safely",
  which contradicted the updated prosoc example (deduped automated appends
  work). It now says there is no shared, format-independent way for tooling
  to add, update, close, or dedupe entries.
- **Fixed — root-level paths in `related:`** (Copilot,
  `discussion_r4808478494`): the Decision 4 shape rule read a root-level
  path such as `README.md` (cited at `project/design/backlog.md:46`) as a
  backlog entry ID. Root-level files are now written with a `./` prefix
  (`./README.md`), and migration rewrites legacy root-level references to
  that form.
- The user confirmed this triage and the exact replacement text at the
  review-response confirm gate ("Apply both") before any file was touched.

# Validation

- Checkout identity: local `HEAD` `c23f83df` matched the PR head before
  changes.
- `scripts/format --check --diff`: 311 files unchanged.
- `scripts/lint`: 311 files unchanged; test-framework guardrails OK.
- `scripts/test`: Ran 2483 tests, OK.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.

# Follow-up

- Resolve both threads at confirm-fixes once the diff is verified.

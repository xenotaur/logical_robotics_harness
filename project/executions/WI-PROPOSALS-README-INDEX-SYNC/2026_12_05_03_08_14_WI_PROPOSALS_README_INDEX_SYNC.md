---
execution_id: 2026_12_05_03_08_14_WI_PROPOSALS_README_INDEX_SYNC
prompt_id: PROMPT(WI-PROPOSALS-README-INDEX-SYNC:WI_PROPOSALS_README_INDEX_SYNC)[2026-12-05T02:18:59+00:00]
work_item: WI-PROPOSALS-README-INDEX-SYNC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/891
commit: 8ad8cdb7617f6a6b2bd035c45630f57d742458ab
agent: claude-code
instruction_source: project/work_items/resolved/WI-PROPOSALS-README-INDEX-SYNC.md
session_transcript: claude-app:c27ef998-e04d-42a9-8a08-410a84652223
created_at: 2026-12-05T03:08:14+00:00
---

# Summary

Implemented `WI-PROPOSALS-README-INDEX-SYNC` through `/lrh-execute`, which
inlined `/lrh-implement`. The user approved the run plan and chain
conditions at the `/lrh-execute` Step 2 gate; the live plan did not diverge
from it.

# Result

- `project/design/proposals/README.md`, `## Current proposal sets`:
  - Added 26 entries: the 25 the work item listed, plus
    `proposed/lrh-per-file-backlog/` (added on `main` by PR #868 after the
    item was filed; Required Changes item 1).
  - Corrected `proposed/ci-capability-scaffolding.md` to `proposed` /
    `partial`.
  - Regrouped the section into `### Adopted` and `### Proposed`,
    alphabetical by path, with a short ordering note. Existing entries keep
    their wording.
- No proposal file changed; no other README section changed.
- Validation-script caveat: the work item's embedded check script keeps
  YAML quotes, so it reports false mismatches for
  `proposed/lrh-console-local-dogfood/` and `proposed/lrh-profiles/`, whose
  frontmatter quotes its values (`status: "proposed"`). With quotes
  stripped from the frontmatter values the check is clean. The work item
  file was not edited.

# Validation

- Tools: Python 3.11.8, ruff 0.15.12.
- Index check (quote-tolerant variant of Required Changes item 5): `proposals
  README index OK`, exit 0. Verbatim script: exit 1, only the two
  quoted-frontmatter false mismatches above.
- `scripts/format --check --diff`: clean. `scripts/lint`: exit 0.
- `scripts/test`: 2483 tests OK.
- `lrh validate`: 0 errors, 1 warning that predates this change
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- Diff-mode self-review: no high or medium findings; one low wording fix
  (`review-wait-posture`: "obviated", not "superseded") applied before push.

# Follow-up

- Optional: make the work item's check script (or any future validator)
  strip YAML quotes from frontmatter values.
- Optional: a persistent validator that keeps this index in step with the
  tree (a Non-Goal of this item).

---
execution_id: 2026_12_22_07_50_09_WI_DOCS_SKILLS_CATALOG_DRIFT_CHECK_CREATION
prompt_id: PROMPT(AD_HOC:WI_DOCS_SKILLS_CATALOG_DRIFT_CHECK_CREATION)[2026-12-22T07:50:09+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/995
commit: 7ba92cc3745aad2033a6861f4ac8b63c217fc432
created_at: 2026-12-22T07:50:09+00:00
agent: claude_app
instruction_source: 'project/audits/docs/docs-audit-2026-12-13.md (R1/R2); follow-up to PR #961'
session_transcript: claude-app:1fbd9c88-8c72-4bb8-b427-ebca2257b281
---

# Summary

Filed `WI-DOCS-SKILLS-CATALOG-DRIFT-CHECK` in
`project/work_items/proposed/`, the follow-up the docs audit's R1 recommended
after PR #961 landed the hand-maintained skills reference catalog. Planning
artifact only; the drift checks it describes are not implemented here.

# Result

PR #995. One file added, 155 lines, no code or docs changes.

The work item specifies two checks rather than R1's one, and the reason is
evidential rather than a preference. R1 proposed asserting the catalog's
**skill-name set** against the skill directories. That set was never wrong in
PR #961 — it verified in exact bijection across all three cold-context review
rounds. Every defect those rounds found was in the hand-written prose cells:
a permission-absent condition restated as a prohibition (twice, in two
different rows), a user-intent trigger made normative with the guard clause's
operative half dropped, `human-initiated` absent from the entire page while
four skills' frontmatter requires it, a default stated as an absolute, and a
row contradicting its own Argument cell. **A name-set check would have caught
none of them.**

The second check — qualifier preservation against `SKILL.md` frontmatter — is
specified bidirectionally for a concrete reason recorded in the work item: a
one-directional sweep run during PR #961 searched only for normative language
the page *added*, returned clean, and was reported as evidence the column was
sound. The class found in the very next round was a *dropped* qualifier, which
that sweep could not detect by construction.

Audit R2 ("Condensing `description:` risks dropping normative content ... where
a description carries a safety property, keep the property and cut the
narrative instead") described this failure mode before the catalog was
written. The work item cites R2 rather than re-deriving it.

Prior art was searched before writing, including plain subject terms rather
than only today's vocabulary: no existing work item, workstream, or proposal
covers catalog drift. The only `project/` match for "skills catalog" and
"generated table" is the audit itself.

Creation record filed in the `AD_HOC` bucket, not under the new work item's
own ID, so it is not wrongly auto-resolved when that work item resolves.

# Validation

- `lrh work-items readiness` — `prompt_ready: yes`, blocking: none, so the
  item is directly executable once merged.
- `lrh validate` — 0 errors, 1 warning, pre-existing and on an unrelated
  resolved work item not in this diff.
- `lrh work-items validate` — one `unresolved-metadata-reference` warning on
  `WI-SKILLS-PLANNING-ID-PROPOSAL`, confirmed present on `origin/main` and
  untouched by this branch.
- Branch cut fresh from a fetched `origin/main`, since this session's prior
  branch was already merged.

# Follow-up

- Implement via `/lrh-execute WI-DOCS-SKILLS-CATALOG-DRIFT-CHECK` once #995
  merges.
- The work item's own open questions carry forward: how wide the curated
  qualifier vocabulary should be (PR #961's bidirectional sweep flagged 15
  cells of which 0 were defects), and whether
  `docs/reference/export-and-session-id-skills.md` — which condenses the same
  frontmatter for 11 of the same skills — needs the same coverage.
- Later docs-audit phases (navigation index repairs onward) remain unstarted.

---
execution_id: 2026_12_22_22_18_20_CODEX_EXPORT_RESCUE_CANONICAL_DEST
prompt_id: PROMPT(WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST:CODEX_EXPORT_RESCUE_CANONICAL_DEST)[2026-12-22T22:16:41+00:00]
work_item: WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1014
commit: 30415d3d5db348496eba740c9553195128b15c5b
created_at: 2026-12-22T22:18:20+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST.md
session_transcript: claude-app:dcf660e9-d89f-41e7-a220-edcede420919
---

# Summary

Consolidate the rescued Codex exports with the production importer and correct two stale docs.

# Result

The operator approved the real import after a dry run: 13 directories imported into codex/imports/2026/08/; source directories left in place. Corrected the rescue README and the backlog entry (PR #1014). No separate prior-art check was run; the work item records one.

# Validation

cmp of raw.json and export.md against sources: 13 verified, 0 mismatched. inspect-export: 13 valid, source hash match. lrh validate: 0 errors, 1 pre-existing warning. Format, lint and test scripts not run (docs only).

# Follow-up

Resolve the work item at closeout. One source directory (the thread-123 one) holds its own attempt.json, which the importer replaced in the copy rather than carrying over; check it before any source cleanup.

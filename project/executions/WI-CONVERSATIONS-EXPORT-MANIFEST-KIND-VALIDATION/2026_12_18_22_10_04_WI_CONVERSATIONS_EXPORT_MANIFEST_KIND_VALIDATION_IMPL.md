---
execution_id: 2026_12_18_22_10_04_WI_CONVERSATIONS_EXPORT_MANIFEST_KIND_VALIDATION_IMPL
prompt_id: PROMPT(WI-CONVERSATIONS-EXPORT-MANIFEST-KIND-VALIDATION:WI_CONVERSATIONS_EXPORT_MANIFEST_KIND_VALIDATION_IMPL)[2026-12-18T03:42:36+00:00]
work_item: WI-CONVERSATIONS-EXPORT-MANIFEST-KIND-VALIDATION
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/974
commit: f4f9cdf587e788ba36cad2aabbeed9c10bb4474d
created_at: 2026-12-18T22:10:04+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CONVERSATIONS-EXPORT-MANIFEST-KIND-VALIDATION.md
session_transcript: claude-app:7ecadecc-0bde-4a14-b953-3887ae1d2895
---

# Summary

Implement pairwise kind/source_tool validation in the conversation export
manifest, remove the dead generic kind, add the two taxonomy comments, and fix
the storage-interop set README reading order.

# Result

Opened PR #974. All five Required Changes are done. A manifest whose kind does
not match its source_tool is now rejected, and inspect-export reports it
invalid. 210 manifests in the local session archive all have matching pairs,
so no tolerant read path was added.

# Validation

- scripts/format --check --diff: clean
- scripts/lint: clean
- scripts/test: passed (desktop tests not requested)
- lrh validate: 0 errors, 1 pre-existing warning on an unrelated resolved WI
- scripts/version tools: pyright not installed

# Follow-up

- docs/reference/cli/conversation.md describes only the Codex manifest and does
  not mention the pairing rule (predates this change).

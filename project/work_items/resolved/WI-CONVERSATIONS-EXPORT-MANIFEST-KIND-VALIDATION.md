---
resolution: 'Implemented and merged in PR #974'
blocked_reason: null
blocked: false
id: WI-CONVERSATIONS-EXPORT-MANIFEST-KIND-VALIDATION
title: Validate kind and source_tool as a pair in the conversation export manifest
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/lrh-conversations-storage-interop/02_export_manifest_taxonomy.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - implement_family_2_contract
acceptance:
  - 'ConversationExportManifest rejects a manifest whose kind does not match its source_tool, and lrh conversation inspect-export reports it invalid'
  - 'The dead "lrh_conversation_export" literal is removed from SUPPORTED_KINDS'
  - 'export_manifest.py carries the Family 3 cross-link comment and the Decision 5 enforcement-trigger comment, including the deferral exception'
  - 'The lrh-conversations-storage-interop set README reading-order line points at the adopted note'
  - 'Tests cover each valid kind and source_tool pair and each mismatched pair, and lrh validate reports 0 errors'
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/conversations/export_manifest.py
  - tests/conversations_tests/export_manifest_test.py
  - tests/conversations_tests/export_inspector_test.py
  - tests/assist_tests/prompt_workflow_sessions_test.py
  - project/design/proposals/proposed/lrh-conversations-storage-interop/README.md
---

# Validate kind and source_tool as a pair in the conversation export manifest

## Summary

Make the per-tool `kind` literals in `ConversationExportManifest` a real
discriminator by validating them as a pair with `source_tool`, remove the dead
generic `kind`, and add the two discoverability comments the adopted taxonomy
note calls for.

## Problem / Context

`ConversationExportManifest.__post_init__` validates `kind` and `source_tool`
against independent allowlists (`SUPPORTED_KINDS`, `SUPPORTED_SOURCE_TOOLS`),
so contradictory metadata such as `kind: lrh_codex_conversation_export` with
`source_tool: antigravity` is accepted, and `inspect-export` reports it valid.
`PROP-LRH-CONVERSATIONS-EXPORT-MANIFEST-TAXONOMY` (adopted) requires the
pairwise check (Decision 1, Implementation Plan step 1) and the two comments
(Decision 5, Implementation Plan step 2). `SUPPORTED_KINDS` also holds
`"lrh_conversation_export"`, which nothing produces;
`PROP-LRH-CLAUDE-CONVERSATION-EXPORTER` called it a generic fallback kind.

### Duplication search
- In-repo: No existing implementation found
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: PROP-LRH-CONVERSATIONS-EXPORT-MANIFEST-TAXONOMY — "Conversation Export Manifest Taxonomy" (this item implements its follow-ups)
- Backlog: No matching open entries (the manifest generalization entry is already resolved)
- Recommendation: No action

## Scope

- Pairwise `kind` and `source_tool` validation in `ConversationExportManifest`
- Removal of the dead generic `kind` literal
- Two explanatory comments in `export_manifest.py`
- One README reading-order fix

## Required Changes

1. In `src/lrh/conversations/export_manifest.py`, define the valid mapping
   (`lrh_codex_conversation_export` to `codex`,
   `lrh_antigravity_conversation_export` to `antigravity`,
   `lrh_claude_conversation_export` to `claude_code`) and validate the pair in
   `__post_init__`, so `inspect-export` reports a mismatch as invalid.
2. Remove `"lrh_conversation_export"` from `SUPPORTED_KINDS`, noting in the
   commit that `PROP-LRH-CLAUDE-CONVERSATION-EXPORTER` described it as a
   generic fallback kind.
3. Add a comment cross-linking Family 3's rationale (why `pdf_import.py` does
   not use the shared manifest) and a comment stating the Decision 5
   enforcement trigger: a Family-1 adapter for a fourth tool, or a second
   Family-2 adapter that does not use the relevant contract, escalates to a
   lint or conformance-test design. Copy the deferral exception into the same
   comment: while the Family 2 contract is deferred, Jules ingestion shipping
   without it does not trip the trigger.
4. In `project/design/proposals/proposed/lrh-conversations-storage-interop/README.md`,
   fix the reading-order line that still names `02_export_manifest_taxonomy.md`
   as if it lived in that directory.
5. Update fixtures that pair a mismatched `kind` with `source_tool`, starting
   with `tests/assist_tests/prompt_workflow_sessions_test.py` (around line 501),
   and add tests in `tests/conversations_tests/export_manifest_test.py` and
   `export_inspector_test.py` for every valid pair and every mismatched pair.
   In `tests/assist_tests/prompt_workflow_sessions_test.py`, the
   `wrong_tool.md` fixture tests the `source_tool` filter in
   `src/lrh/prompt_workflow_sessions.py`, which is reached only when
   `from_mapping` succeeds. Make that fixture a consistent Codex pair (Codex
   `kind` and `source_tool`, same `source_id`) so the filter stays tested; a
   mismatched file would be skipped before it. Cover the mismatch rejection
   there, if wanted, with a separate file whose text is written without the
   constructor.

## Non-Goals

- Do not implement the Family 2 "Archive Ingestion Record" contract; it is
  deferred until the Jules zip format is known.
- Do not build lint or conformance-test enforcement; only the trigger comment.
- Do not change `pdf_import.py` or the manifest's on-disk shape.
- Do not change any `kind` literal that is currently produced.

## Acceptance Criteria

- `ConversationExportManifest` rejects a mismatched `kind` and `source_tool`,
  and `lrh conversation inspect-export` reports such a manifest invalid.
- `"lrh_conversation_export"` is gone from `SUPPORTED_KINDS`.
- `export_manifest.py` carries both comments, with the deferral exception in
  the trigger comment.
- The set README reading-order line is correct.
- Tests cover each valid and each mismatched pair; `lrh validate` reports 0
  errors and the full test suite passes.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`

## Risk Notes

- The stricter check could reject manifests already written to disk. Check
  existing sample exports and fixtures before merging, and decide whether any
  legacy mismatch needs a tolerant read path.
- No dependency on `WI-SESSION-SYNC-JULES-INGESTION`, and overlap is
  unlikely, though that item lists directories that contain this one's files.

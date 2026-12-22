---
resolution: 'Added archive_ingestion.py; Codex and Jules attempt.json writers build validated schema_version 2 records; version 1 stays readable. Merged in PR #997.'
blocked_reason: null
blocked: false
id: WI-CONVERSATIONS-FAMILY2-ARCHIVE-INGESTION-CONTRACT
title: Define and validate the Family 2 Archive Ingestion Record contract
type: operation
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-SESSION-ARCHIVE-SYNC
related_design:
  - project/design/proposals/adopted/lrh-conversations-storage-interop/02_export_manifest_taxonomy.md
depends_on:
  - WI-SESSION-SYNC-JULES-INGESTION
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - implement_shared_backend_abstraction
acceptance:
  - A validated Family 2 contract (kind, source_tool, attempt/dedup key, timestamps, privacy/authority baseline) exists in code, with a kind-to-source_tool pair rule
  - codex_archive.py attempt.json and jules_archive.py attempt.json both conform to it, or each divergence is documented and justified
  - Existing on-disk Codex attempt.json files remain readable, or a migration path is specified and tested
  - The Decision 5 enforcement-trigger comment in export_manifest.py is updated to say the contract has landed
  - lrh validate reports 0 errors
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/conversations/
  - tests/conversations_tests/
---

# Define and validate the Family 2 Archive Ingestion Record contract

## Summary

Design and implement the Family 2 "Archive Ingestion Record" contract from
`PROP-LRH-CONVERSATIONS-EXPORT-MANIFEST-TAXONOMY` Decision 3, which that
note deferred until the Jules zip format was known. The format is now known
(`WI-SESSION-SYNC-JULES-INGESTION`), so the contract can be designed from two
real members instead of one.

## Problem / Context

Two adapters write unvalidated `attempt.json` archive-bookkeeping records:
`codex_archive.py` (`kind: lrh_codex_export_attempt`) and
`jules_archive.py` (`kind: lrh_jules_export_attempt`). The taxonomy note's
Decision 3 sketches a contract, and its Open Questions section lists known
mismatches against the Codex shape. Jules ingestion deliberately shipped with
the same ad hoc shape rather than invent a third unvalidated format.

What the Jules zip format showed (documented in the
`jules_archive.py` module docstring):

- One zip is one session; the session id appears only in the filename
  `jules_session_<id>.zip`, so the id is the natural attempt/dedup key.
- A zip is a snapshot of changed files, not a transcript. It has no
  timestamps or metadata of its own, so `imported_at` is the only reliable
  time and member zip mtimes are the only export-time hint.
- Content integrity is expressed as a zip sha256 plus per-member sha256 and
  size; the dedup rule is "same id and same hash is skipped, same id with a
  different hash is a conflict unless forced".
- Jules records carry no `thread_id`, so the Codex-specific `thread_id`
  field cannot be a required contract field; a neutral source-id name is
  needed.
- Codex `attempt.json` uses `started_at`/`updated_at`, records live exports as
  well as imports, and has `ephemeral` and `operation` fields. Jules mirrors
  those names today. Decision 3's `imported_at` must be reconciled with them.

## Scope

- Specify the contract fields and the `kind`-to-`source_tool` mapping.
- Implement validation, reusing the pair-validation approach from
  `ConversationExportManifest`.
- Bring both existing producers onto it, or document why not.
- Update the enforcement-trigger comment in `export_manifest.py`.

## Required Changes

1. Add `src/lrh/conversations/archive_ingestion.py` with the contract, the
   `kind`-to-`source_tool` mapping and a validator.
2. Have `codex_archive.py` and `jules_archive.py` build their `attempt.json`
   through it (`schema_version` 2), keeping version 1 records readable.
3. Update the enforcement-trigger comment in `export_manifest.py`.
4. Add tests under `tests/conversations_tests/`.

## Non-Goals

- Do not fold Family 2 into `ConversationExportManifest` (Family 1).
- Do not build lint or conformance-test enforcement; Decision 5 defers it
  until a fourth Family 1 tool or a second Family 2 adapter ships without the
  contract.
- Do not introduce a shared `SessionBackend` abstraction.

## Validation

- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`

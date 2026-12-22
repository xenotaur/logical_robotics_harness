---
id: "PROP-LRH-CONVERSATIONS-EXPORT-MANIFEST-TAXONOMY"
type: design_proposal
title: "Conversation Export Manifest Taxonomy"
status: adopted
created_on: 2026-09-25
updated_on: 2026-12-22
implementation_status: implemented
implemented_by:
  - WI-CONVERSATIONS-EXPORT-MANIFEST-KIND-VALIDATION
  - WI-SESSION-SYNC-JULES-INGESTION
  - WI-CONVERSATIONS-FAMILY2-ARCHIVE-INGESTION-CONTRACT
parent: "PROP-LRH-CONVERSATIONS-STORAGE-INTEROP"
related_design:
  - "project/design/proposals/proposed/lrh-conversations-storage-interop/00_proposal.md"
  - "project/design/proposals/proposed/lrh-conversations-storage-interop/01_chatgpt_pdf_import.md"
  - "project/design/backlog.md"
  - "project/work_items/resolved/WI-SESSION-SYNC-JULES-INGESTION.md"
supersedes: []
superseded_by: null
---

# Conversation Export Manifest Taxonomy

## Summary

This design note records a three-family taxonomy for LRH's
conversation-export/transcript metadata shapes. It also ratifies, with a
rationale, the per-tool `kind` literals already used by the shared-manifest
family, and defers enforcement tooling in favor of a discoverable, concrete
trigger for revisiting that decision later.

**Implementation status (2026-12-22):** all four Implementation Plan steps are
done. The text below records the decision as it was made, so its "planned" and
"not yet implemented" wording is historical. The Family 2 contract landed in
`src/lrh/conversations/archive_ingestion.py`. It settles the Open Questions
reconciliation by keeping `started_at`/`updated_at`, requiring `imported_at` on
imports only, and writing `schema_version` 2 with `attempt_key`, `privacy` and
`authority`; version 1 records stay readable without migration.

## Background / Motivation

`project/design/backlog.md`'s "Generalize conversation export manifests
beyond Codex before `/lrh-export`" entry (opened 2026-08-07, touched again
2026-09-09) asked for a choice among three `kind`-versioning strategies
before more non-Codex adapters landed on
`export_manifest.ConversationExportManifest`. It was marked resolved on
2026-12-03 (recorded by `WI-EXPORT-SESSION-ID-DOCS`): adapters for three
tools (Codex, Antigravity, Claude), implemented across four producer modules
(`codex_file_export.py`, `codex_app_server_export.py`,
`antigravity_export.py`, and `claude_export.py`), ship with per-tool `kind`
literals (`KIND`, `KIND_ANTIGRAVITY`, `KIND_CLAUDE` in
`export_manifest.py`). That entry records the outcome, but not why per-tool
literals were preferred over the other two strategies. Two other adapters,
`codex_archive.py` (backing `archive-codex-thread` and
`import-codex-exports`) and `pdf_import.py` (backing `convert-pdf`), do not
use the shared manifest at all and were never reconciled against that entry
either — one deliberately (`01_chatgpt_pdf_import.md` predates that entry by
about three months and records its own contract on purpose), one by omission
(`codex_archive.py`'s `attempt.json` fields are specified in
`WI-CODEX-EXPORT-DURABLE-ARCHIVE-DEFAULT`, but have no design proposal or
validated contract).

Another adapter is now planned: `WI-SESSION-SYNC-JULES-INGESTION` (proposed,
unimplemented) plans Jules session-export ingestion, citing two existing
Codex precedents — `import-codex-exports` and `convert-codex-file` — without
noting that they diverge in manifest-conformance (the former unvalidated,
the latter manifest-backed). This is the concrete trigger for recording the
taxonomy now, while the WI is still open and free to amend.

## Prior Art Check

### Duplication search
- In-repo: No existing design proposal, workstream, or work item resolves
  this taxonomy question directly. `01_chatgpt_pdf_import.md` documents one
  sibling contract but not the cross-adapter reconciliation.
- Sibling repos: None identified.
- External libraries: None applicable — an internal contract-consistency
  question, not one an external library solves.
- Recommendation: Proceed.

### Demand search
- Work items: `WI-SESSION-SYNC-JULES-INGESTION` (proposed) is the concrete
  trigger that makes this decision time-sensitive; not itself a duplicate
  request.
- Proposals: `PROP-LRH-CONVERSATIONS-STORAGE-INTEROP` (`00_proposal.md`) is
  the stated parent for this class of design work; this note fulfills that
  role for the export-manifest question specifically.
- Backlog: Found — `project/design/backlog.md`, "Generalize conversation
  export manifests beyond Codex before `/lrh-export`" (opened 2026-08-07,
  resolved 2026-12-03). The manifest generalization it asked for has
  shipped; this note does not reopen it.
- Recommendation: Proceed. The note adds the rationale and the cross-family
  taxonomy that the resolved entry does not cover.

## Design Decisions

### Decision 1: `kind` strategy for the shared manifest

Options considered (from the original backlog entry):
- Backward-compatible `kind` — add a new per-tool literal per adapter,
  validated via `SUPPORTED_KINDS`.
- Fully general `kind` (e.g. `lrh_conversation_export`) with `source_tool`
  carrying the distinction.
- Schema-versioned compatibility rules, with `kind` stable and
  `schema_version` as the real compatibility axis.

**Ratified: backward-compatible, per-tool `kind` literals.** This is what
already ships for all three tools, which is stronger evidence than a
speculative choice among the other two would provide. It also requires no
migration of existing on-disk artifacts, unlike the fully-general option,
and no versioning machinery for a compatibility problem (`schema_version`
drift) that has not yet actually occurred, unlike the schema-versioned
option.

**Invariant to specify:** a per-tool `kind` only works as a discriminator
if it constrains `source_tool`. Today `ConversationExportManifest.
__post_init__` validates `kind` and `source_tool` against independent
allowlists (`SUPPORTED_KINDS`, `SUPPORTED_SOURCE_TOOLS`), so contradictory
metadata such as `kind: lrh_codex_conversation_export` with
`source_tool: antigravity` is accepted, and `inspect-export` reports it
valid. The follow-up implementation must define the valid
`kind`-to-`source_tool` mapping and validate the pair, not just each
field. This note does not change the manifest; it records the requirement.

**Follow-up:** remove the dead `"lrh_conversation_export"` literal from
`SUPPORTED_KINDS` in `export_manifest.py` — a half-started generalization
stub with zero producers.

### Decision 2: Three-family taxonomy

Not every conversation-export-shaped artifact belongs in
`ConversationExportManifest`. The distinguishing axis is **purpose**, not
source (static file vs. live thread) — `codex_file_export.py` is
static-file-sourced and still belongs to the manifest family, which rules
out "is the source live" as the taxonomy key.

- **Family 1 — Session Export Manifest** (`export_manifest.
  ConversationExportManifest`, unchanged): a one-shot, review-ready,
  validated export of a single identifiable transcript. Members:
  `codex_file_export.py`, `codex_app_server_export.py`,
  `antigravity_export.py`, `claude_export.py`.
- **Family 2 — Archive Ingestion Record** (new; not yet a validated
  contract): bulk/private-archive bookkeeping for material landed into the
  durable session archive — dedup, attempt/retry provenance — not a single
  reviewable artifact. Members today: `codex_archive.py`. Candidate member:
  Jules ingestion, per its own stated design intent.
- **Family 3 — Static External Transcript Import** (already documented in
  `01_chatgpt_pdf_import.md`, unchanged): a one-shot conversion of a
  foreign, non-LRH-tool artifact into a private transcript. Member:
  `pdf_import.py`.

A follow-up change (Implementation Plan step 2) will add a short comment
to `export_manifest.py` cross-linking Family 3's rationale, so "why doesn't this adapter use the shared
contract" is answerable from the code itself, not only from a proposal
three directories away.

### Decision 3: Family 2's minimal contract shape

Proposed shape (not yet implemented; deferred until Jules's zip format is
known):
`kind` (discriminated per source, e.g. `lrh_codex_export_attempt`, future
`lrh_jules_export_attempt`), `source_tool`, an attempt/dedup key,
`imported_at`, plus the same baseline `privacy`/`authority` fields that the
Family 1 manifest and the Family 3 PDF import each already carry. This closes `codex_archive.py`'s
current zero-validation gap on its `attempt.json` output.

### Decision 4: `WI-SESSION-SYNC-JULES-INGESTION` — narrow revision, not reversal

The WI's Non-Goal rejecting a shared `SessionBackend`/connection
abstraction across Claude, Codex, and Jules is sound (Interface
Segregation Principle: the three have genuinely different connection
models — live API, local session file, downloaded zip) and is **not**
revisited by this note. What is revised: the WI should state explicitly
that Jules's *output metadata* follows the Family 2 contract (Decision 3)
rather than leaving ambiguous which of its two cited precedents
(`import-codex-exports` vs. `convert-codex-file`) governs its shape.

### Decision 5: Enforcement — deferred, with a discoverable trigger

No lint/test tooling is built now. Only one more adapter (Jules) is
currently planned, and building conformance tooling for a two-instance
outlier pattern risks encoding the wrong abstraction before real
requirements are known. Instead, a follow-up change (Implementation Plan
step 2) will add a short comment at the top of `export_manifest.py` stating a
concrete trigger — "if a Family-1 adapter for a fourth tool or a second
Family-2 adapter ships without using the relevant contract, escalate to a
lint/conformance-test enforcement design" — placed in the file itself, where
an adapter author will see it. Until that comment lands, this note is the
only record of the trigger; this design-only change does not touch
`export_manifest.py`.

While the Family 2 contract is deferred, Jules ingestion shipping without it
does not trip this trigger: that work is what supplies the requirements to
design the contract from. Once the contract lands, the trigger applies to any
Family-2 adapter that does not use it, including Jules.

## Non-Goals

- Does not reverse `WI-SESSION-SYNC-JULES-INGESTION`'s rejection of a
  shared `SessionBackend` connection/discovery abstraction — that
  reasoning stands.
- Does not migrate `pdf_import.py` onto the shared manifest — Family 3
  remains a deliberately distinct contract per `01_chatgpt_pdf_import.md`.
- Does not implement Family 2's contract in code as part of this note —
  design only (see Open Questions on timing).
- Does not build lint or test enforcement tooling — deferred per Decision 5.
- Does not change `ConversationExportManifest`'s existing shape or its
  three current `kind` literals — Decision 1 ratifies, not modifies, the
  status quo.

## Implementation Plan

Small-to-medium scope, no single novel architectural build:

1. Specify and implement pairwise `kind`/`source_tool` validation in
   `ConversationExportManifest` (Decision 1's invariant), and remove the dead `"lrh_conversation_export"` `SUPPORTED_KINDS` literal
   (small work item or ad hoc change).
2. Add the Family 3 cross-link comment and the Decision 5 enforcement-
   trigger comment to `export_manifest.py` (small work item or ad hoc
   change).
3. Done in the change that introduced this note:
   `WI-SESSION-SYNC-JULES-INGESTION` was revised per Decision 4 (direct edit
   to the existing, unimplemented WI). No further edit to it is owed here.
4. Family 2 contract implementation — deferred until Jules's zip format is
   reverse-engineered, then tracked as a standalone work item, which
   `WI-SESSION-SYNC-JULES-INGESTION` is responsible for creating.

## Open Questions

None open.

**Resolved 2026-12-13 — Family 2 timing: deferred until the Jules format is
known.** Building it now would design a two-member abstraction with one real
member before Jules's requirements are known. Until then, `codex_archive.py`'s
`attempt.json` stays unvalidated. When the contract is built, reconcile the
Decision 3 shape with `attempt.json`, which uses `started_at`/`updated_at`
rather than `imported_at`, carries `schema_version`, also records live
exports, and has no `privacy`, `authority`, or explicit attempt/dedup key
field.

## Cross-References

- Parent proposal: `project/design/proposals/proposed/lrh-conversations-storage-interop/00_proposal.md`
- Sibling design note (Family 3): `project/design/proposals/proposed/lrh-conversations-storage-interop/01_chatgpt_pdf_import.md`
- Resolved backlog entry: `project/design/backlog.md` ("Generalize conversation export manifests beyond Codex before `/lrh-export`")
- Work item revised alongside this note: `project/work_items/proposed/WI-SESSION-SYNC-JULES-INGESTION.md`
- Contract module: `src/lrh/conversations/export_manifest.py`

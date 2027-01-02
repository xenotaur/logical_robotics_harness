---
resolution: null
blocked_reason: null
blocked: false
id: WI-LRH-ASSISTANTS-STAGE-2
title: Stage 2 — Assistant typed models and loaders
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-04
related_workstreams:
  - WS-LRH-ASSISTANTS
related_design:
  - project/design/proposals/adopted/lrh-assistants/00_proposal.md
depends_on:
  - WI-LRH-ASSISTANTS-STAGE-1
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
acceptance:
  - typed dataclasses Assistant, AssistantProfile, AssistantBinding and the modular profile objects (scope, policy, preferences, communication, context, review) exist in src/lrh/control
  - a loader discovers exactly project/assistants/*/assistant.md and assembles an AssistantProfile from its companion files
  - Workstream gains managed_by and the assistant contract fields, and AssistantBinding is compiled from them
  - assistant_role is readable via ExecutionRecord.frontmatter (src/lrh/prompt_workflow_records.py), matching how agent/instruction_source/session_transcript are handled today, with no backfill of existing records and left un-enum-validated like agent
  - project/executions/README.md documents assistant_role as the canonical source; no duplicate field documentation is created elsewhere
  - an assistants_by_id index is available on the loaded project state
  - the serve-interface-steward package loads cleanly through the new loader
  - all new Python has unit tests and lrh validate stays green
required_evidence:
  - code_diff
  - lrh_validate
  - manual_review
artifacts_expected:
  - code
  - unit_tests
---

# WI-LRH-ASSISTANTS-STAGE-2 — Stage 2: Assistant typed models and loaders

## Summary

Deliver Stage 2 of `PROP-LRH-ASSISTANTS`: the typed runtime models and loaders
for the assistant artifact class introduced (docs-only) in Stage 1. This is the
first Python increment. It adds no validation rules (Stage 3), no core-state
context projection (Stage 4), and no CLI (Stage 5).

**Status: unblocked (decided 2026-12-22).** This work item was held behind
`PROP-LRH-SESSION-ARCHIVE-SYNC` and the broader execution-tree /
session-tracking work, as a sequencing choice with no hard code dependency.
That proposal is now adopted and implemented, `WS-SESSION-ARCHIVE-SYNC` is
resolved, and the modeled fields of `Workstream` and `ExecutionRecord` had not
changed since the block was recorded. The "execution-tree" condition named no
work items, so it was dropped rather than verified. Recheck the design
decisions and acceptance criteria below against current code before
implementing; they were written in July 2026.

## Problem / Context

Stage 1 established the `project/assistants/` package convention, the token
vocabulary, and a fully worked `serve-interface-steward` package as
documentation only ([WI-LRH-ASSISTANTS-STAGE-1](../resolved/WI-LRH-ASSISTANTS-STAGE-1.md),
merged in PR #418). Nothing yet parses those files into typed objects, so no
consumer can depend on them. Stage 2 makes the convention real in code, giving
later stages (validation, projection, inspection) typed models to build on.

This work item implements the resolved decisions recorded in the adopted
proposal:
- **Code layout (Q1):** the `Assistant` / `AssistantProfile` / `AssistantBinding`
  dataclasses live in `src/lrh/control` alongside `Workstream`, `WorkItem`, and
  `DesignProposal`. Assistant *behavior* and the `lrh assistant` CLI are
  deferred to a new top-level `src/lrh/assistants/` package in later stages;
  Stage 2 is models + loaders only.
- **Execution-record linkage (Q2):** the optional `assistant_role:` field is
  added now, alongside `AssistantBinding`, as an optional nullable field with no
  backfill.

Two further decisions, resolved 2026-07-25 following review from the session
that reworked the execution-record schema (`PROP-LRH-EXECUTION-SESSIONS`,
landed via PR #421):

- **`assistant_role:` is open-ended, not enum-validated** — follows the
  `agent:` precedent in `src/lrh/control/validator.py`
  (`_validate_execution_record`), which is deliberately left un-enum-validated
  because the schema is open-ended. Assistant IDs are an extensible namespaced
  set (`ASST-*`), not a fixed catalog, so the same reasoning applies. If any
  validation is added, remember `_parse_simple_yaml` strips quotes from scalars
  but not list elements (`element.strip("'\"")` needed) and to guard non-`str`
  values before pattern checks.
- **Documentation location: `project/executions/README.md` is canonical** for
  execution-record optional fields. Add `assistant_role:` there (grammar +
  worked example, alongside `agent`/`instruction_source`/`session_transcript`);
  do not create a fourth copy of the field documentation. `PROMPTS.md` and the
  `lrh-implement` skill reference should point at the README, not restate it.
- **Runtime target for `assistant_role:` (resolved 2026-07-31)** — a typed
  execution-record model and loader already exist:
  `ExecutionRecord` / `parse_execution_record()` in
  `src/lrh/prompt_workflow_records.py`. That dataclass has named fields for
  `execution_id`, `prompt_id`, `work_item`, `status`, `rerun_of`, `pr`,
  `commit`, `created_at`, plus a catch-all `frontmatter: dict[str, Any]` and
  `body: str` — notably, none of the three already-documented optional fields
  (`agent`, `instruction_source`, `session_transcript`) have named attributes
  either; they are read via `.frontmatter`. `assistant_role` follows the same,
  already-established pattern: **no new named field on `ExecutionRecord`**;
  it is accessed via `record.frontmatter.get("assistant_role")`, exactly like
  the other three optional fields today. This is the concrete Stage 2 target
  and requires no dataclass change.

Prior-art check: no assistant models exist in `src/lrh/control/models.py` today;
the similarly named `src/lrh/assist/` package is the unrelated request /
run-packet tooling. No duplication.

## Scope

In scope:
- Dataclasses in `src/lrh/control/models.py`: `Assistant`, `AssistantScope`,
  `AssistantPolicy`, `AssistantPreferences`, `AssistantCommunicationPolicy`,
  `AssistantContextPolicy`, `AssistantReviewPolicy`, `AssistantProfile`,
  `AssistantBinding`.
- Loader support (in `src/lrh/control/loader.py`) that discovers
  `project/assistants/*/assistant.md`, parses the companion files, and assembles
  an `AssistantProfile`; plus an `assistants_by_id` index on the loaded state.
- `Workstream` gains `managed_by` and the assistant contract fields
  (`assistant_contract`, `assistant_escalates_on`, `assistant_reports_on`,
  `assistant_cadence_mode`); `AssistantBinding` is compiled from them, so
  downstream consumers depend on the binding rather than raw workstream fields.
- `assistant_role` becomes a documented, readable optional field on execution
  records via `ExecutionRecord.frontmatter` (no new dataclass field, matching
  `agent`/`instruction_source`/`session_transcript`); existing records without
  it remain valid (no backfill).
- Unit tests for every new model, loader path, and the binding compilation,
  including loading the `serve-interface-steward` package.

Out of scope (later stages):
- Validation rules for assistants, bindings, tokens, memory, path safety
  (Stage 3).
- `AssistantState` / core-state context projection and named views (Stage 4).
- `lrh assistant list | inspect | context` CLI and the `src/lrh/assistants/`
  behavior package (Stage 5+).
- Any runtime, dispatch, scheduling, or dogfood binding.

## Required Changes

Add the dataclasses and loader logic above, keeping all parsing tolerant of the
flat-frontmatter + namespaced-token convention (the parser rejects nested
mappings). Keep `assistant_role` and the new `Workstream` fields optional so
existing artifacts continue to load and validate unchanged.

## Acceptance Criteria

See the `acceptance` frontmatter. In short: the typed models and loaders exist
in `src/lrh/control`, the `serve-interface-steward` package loads into an
`AssistantProfile`, `AssistantBinding` compiles from workstream fields, the
optional `assistant_role` field is added without backfill, and all new code has
unit tests with `lrh validate` green.

## Validation

- `scripts/test` — new unit tests pass (models, loaders, binding compilation,
  worked-package load).
- `scripts/format --check` and `scripts/lint` — clean.
- `lrh validate` — 0 errors; existing artifacts still load with the new
  optional fields absent.

---
resolution: null
blocked_reason: null
blocked: false
id: WI-CI-STACK-TEMPLATE-REGISTRY
title: Stack-gated CI/toolchain template registry for new and existing repos
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-CI-CAPABILITY-SCAFFOLDING
related_design:
  - project/design/proposals/proposed/ci-capability-scaffolding.md
depends_on: []
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - create_report
forbidden_actions:
  - force_push
  - delete_branch
  - modify_ci_pipeline
  - implement_ci_agent_skill
acceptance:
  - 'Evidence gate: before any template is added, lrh request assess-continuous-integration-status has been run read-only against at least one non-LRH Python repository and at least one Rust repository, and each result is recorded as a new project/evidence/EV-*.md record (the repository-family dogfood records EV-0009 section 8 requires before template decisions)'
  - 'Off-ramp: if the evidence shows the sampled repositories need heavy per-repository edits (the docs/how-to/project-setup/ci.md section 10 test), the work item resolves by recording that decision in project/memory/decision_log.md and no templates are added'
  - 'A package-data registry holds exactly two entries, python-black-ruff and rust-cargo-fmt-clippy, each declaring its detection signals, the files it creates, and the tool pins it records; template contents derive from the commands the dogfood assessments discovered, not from a wholesale copy of LRH scripts'
  - 'Stack detection returns no-match, and writes nothing, for an empty directory, an unknown stack, and a mixed Python-and-Rust repository, and reports which signals it saw'
  - 'lrh project init gains an opt-in option that applies the matched entry using the existing CREATE/SKIP plan output; existing profiles and default behavior are unchanged when the option is absent; existing files are never overwritten or merged, including under --force'
  - 'Template trees ship in the built wheel: pyproject.toml package-data covers every template file type, template scripts keep their executable bit when applied, and scripts/release-smoke proves the registry resolves and a matched template applies from an installed wheel'
  - 'ci_assess_status and ci_implement_workflow surface the registry match or no-match as advisory context, and a Rust repository matching a registry entry is not funneled to ABORT_NOT_PYTHON; the existing PROCEED/ABORT status vocabulary remains the judgment gate'
  - 'Unit tests cover detection (python, rust, mixed, unknown, empty), non-clobbering, and the opt-in option; docs/how-to/project-setup/ci.md section 10 and the lrh project init CLI reference describe the registry and gate; lrh validate reports 0 errors'
required_evidence:
  - test_output
  - lrh_validate
  - manual_review
artifacts_expected:
  - 'project/evidence/EV-*.md'
  - src/lrh/project/ci_templates.py
  - src/lrh/templates/ci/python-black-ruff/
  - src/lrh/templates/ci/rust-cargo-fmt-clippy/
  - src/lrh/project/bootstrap.py
  - src/lrh/cli/main.py
  - pyproject.toml
  - scripts/release-smoke
  - src/lrh/assist/templates/request/ci_assess_status.md
  - src/lrh/assist/templates/request/ci_implement_workflow.md
  - docs/how-to/project-setup/ci.md
  - project/memory/decision_log.md
---

## Summary

Add a small registry of CI and toolchain-pin templates keyed by detected stack (Python with black and ruff, Rust with cargo fmt and clippy), behind a conservative gate that applies nothing on an unknown or ambiguous stack. Apply it opt-in at `lrh project init` and surface it to the existing CI request templates for retrofitting existing repos.

## Problem / Context

New repositories repeatedly hit CI-versus-local drift because formatter and linter versions are not pinned: LRH solved this for itself (`pyproject.toml` `required-version` plus `constraints-dev.txt`, see `project/design/dev_toolchain_reconciliation.md`), but `lrh project init` ships none of it, so every new repo or agent rediscovers the problem. The CI request templates (`ci_assess_status`, `ci_implement_workflow`) decide whether CI work is appropriate, but are Python-biased (non-Python repos route to `ABORT_NOT_PYTHON`) and have no template library to apply.

`PROP-CI-CAPABILITY-SCAFFOLDING` defers reusable templates until dogfooding evidence exists, and EV-0009 section 8 asks for at least two repository-family dogfood records first. This work item therefore makes that evidence its first deliverable and keeps an off-ramp (`docs/how-to/project-setup/ci.md` section 10) if the evidence says templates are not worth maintaining. Bootstrap constraints found in `src/lrh/project/bootstrap.py`: `apply_plan` uses `write_text` (no executable bit), `--force` overwrites existing files, and `pyproject.toml` package-data currently globs only `*.md` for `lrh` templates.

### Duplication search
- In-repo: No existing implementation found. Related: `project/design/proposals/proposed/ci-capability-scaffolding.md` (phase 5 reassesses templates), `src/lrh/assist/templates/request/ci_assess_status.md`, `src/lrh/assist/templates/request/ci_implement_workflow.md`, `docs/how-to/project-setup/ci.md` section 10, `src/lrh/project/bootstrap.py` (no CI group).
- Sibling repos: None identified as implementing this; Velumin (Cargo.toml present) and LCATS, Taurcode, Taurworks (named in EV-0009 section 7) are dogfood candidates.
- External libraries: cookiecutter and copier exist, but `PROP-CI-CAPABILITY-SCAFFOLDING` non-goals exclude a universal project generator, and neither knows LRH's assess/abort gate.
- Recommendation: Proceed, extending the existing staged strategy rather than paralleling it.

### Demand search
- Work items: Found: seeds `WI-CI-TEMPLATE-FRAGMENTS-ASSESSMENT` and `WI-CI-SKILL-PROTOTYPE` listed in `WS-CI-CAPABILITY-SCAFFOLDING` (no WI files exist; `project/work_items/README.md` says create them only when the phase is ready). This item partially satisfies the first and supplies input to the second. `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` (proposed) overlaps only for LRH's own scripts.
- Proposals: Found: PROP-CI-CAPABILITY-SCAFFOLDING — "CI Capability Scaffolding" (may be partly satisfied).
- Backlog: No matching entries.
- Recommendation: Offer to link this item into `WS-CI-CAPABILITY-SCAFFOLDING` `work_items:` at Step 11; do not auto-close anything.

## Scope

- Dogfood `lrh request assess-continuous-integration-status` read-only on one non-LRH Python repo and one Rust repo and record the evidence.
- Add the two-entry registry and a conservative stack-detection gate.
- Apply a matched entry opt-in at `lrh project init`, never overwriting existing files.
- Surface the match to the existing CI request templates for retrofits.
- Tests and docs for the above.

## Required Changes

Paths below are a proposed layout; the implementor may adjust names.

1. Run the read-only CI assessment against one non-LRH Python repo and one Rust repo; record each as `project/evidence/EV-<next>.md`. Do not modify those repositories.
2. Record the proceed-or-playbook-only verdict in `project/memory/decision_log.md`; stop here if the verdict is playbook-only.
3. Add `src/lrh/project/ci_templates.py` with the registry and `detect_stack(project_root)` returning a single unambiguous match or no-match with the signals seen.
4. Add template trees `src/lrh/templates/ci/python-black-ruff/` and `src/lrh/templates/ci/rust-cargo-fmt-clippy/` (workflow YAML calling repository scripts, version-pin files, wrapper scripts), derived from the evidence.
5. Extend `pyproject.toml` package-data for the new file types and `scripts/release-smoke` to prove installed-wheel resolution and application.
6. Add the opt-in option to `lrh project init` in `src/lrh/cli/main.py` and `src/lrh/project/bootstrap.py`; reuse the CREATE/SKIP plan format; bypass `--force` overwrite semantics for this group; preserve the executable bit.
7. Update `ci_assess_status.md` and `ci_implement_workflow.md` to report the registry result and adjust `ABORT_NOT_PYTHON` routing only as far as a matched Rust repo requires; update any tests pinning template text.
8. Add unit tests under the repository test layout and update `docs/how-to/project-setup/ci.md` section 10 plus the `lrh project init` CLI reference.

## Non-Goals

- Do not implement the CI Agent Skill (`WI-CI-SKILL-PROTOTYPE`); this registry is its input.
- Do not add stacks beyond Python with black and ruff and Rust with cargo fmt and clippy.
- Do not auto-apply to mixed-stack repositories.
- Do not make template application the default for `lrh project init` or any existing profile.
- Do not merge into or overwrite existing files such as `pyproject.toml` or workflows.
- Do not modify LRH's own `.github/workflows/` or scripts, and do not implement `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS`.
- Do not introduce actionlint, pre-commit, tox/nox, or dev containers (PROP-CI-CAPABILITY-SCAFFOLDING non-goals).
- Do not replace the assess/implement judgment gate.

## Acceptance Criteria

- Evidence records exist for one non-LRH Python repo and one Rust repo before any template lands, or the off-ramp decision is recorded in the decision log.
- The registry has exactly two entries and detection returns no-match (writing nothing) for empty, unknown, and mixed repos.
- `lrh project init` applies a matched entry only when opted in, and never overwrites or merges existing files, including under `--force`.
- Templates are present in the built wheel and `scripts/release-smoke` proves it; scripts keep their executable bit.
- The two CI request templates report the registry result, and a matched Rust repo is not routed to `ABORT_NOT_PYTHON`.
- Unit tests, docs updates, and `lrh validate` (0 errors) are complete.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `scripts/release-smoke`
- `lrh validate`

## Risk Notes

- Premature abstraction: templates before evidence is what PROP-CI-CAPABILITY-SCAFFOLDING warns against; the evidence gate and off-ramp are the mitigation.
- Pin staleness: shipped formatter and linter pins go stale as ruff and black release; the pins need an owner or a drift test against `constraints-dev.txt` (see Open Questions).
- False-positive detection: a wrong match would write CI files into the wrong kind of repo; default to no-match on any ambiguity.

## Dependencies / Order

No hard `depends_on`. Work in order: evidence, verdict, registry and gate, bootstrap wiring, request-template integration, docs. `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` is still proposed; the Python template ships the pins and `required-version` guidance now and can adopt `scripts/_env.sh` when that lands.

## Related Workstream and Designs

- Workstream: `project/workstreams/proposed/WS-CI-CAPABILITY-SCAFFOLDING.md`
- Design: `project/design/proposals/proposed/ci-capability-scaffolding.md`
- Evidence: `project/evidence/EV-0009.md`

## Open Questions

- Mixed Python and Rust repos: no-match (drafted default) or one template per lane?
- `pyproject.toml` `[tool.black]`/`[tool.ruff]` `required-version`: emit as an advisory snippet in the report, since a whole-file template cannot add it to an existing file?
- Who keeps template pins current: a drift test against LRH's `constraints-dev.txt`, or a recorded manual process?
- Which repos to dogfood: Velumin for Rust (has `Cargo.toml`) and which of LCATS, Taurcode, or Taurworks for Python?
- Option name and spelling for `lrh project init` (provisional: `--ci-template`).

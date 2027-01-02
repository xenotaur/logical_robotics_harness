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
  - 'Evidence gate: before any template is added, the assessment rendered by lrh request assess-continuous-integration-status has been carried out read-only against at least one non-LRH Python repository and at least one Rust repository, and each result is recorded as a new project/evidence/EV-*.md record (the repository-family dogfood records EV-0009 section 8 requires before template decisions)'
  - 'Off-ramp: if the evidence shows the sampled repositories need heavy per-repository edits (the docs/how-to/project-setup/ci.md section 10 test), the work item resolves by recording that decision in project/memory/decision_log.md with no templates added; the evidence records, that decision, and lrh validate with 0 errors are then sufficient, and the criteria marked If proceeding do not apply'
  - 'If proceeding: a registry shipped with the package holds exactly two entries, python-black-ruff and rust-cargo-fmt-clippy, each declaring its detection signals, the files it creates, and the tool pins it records; template contents derive from the commands the dogfood assessments discovered, not from a wholesale copy of LRH scripts'
  - 'If proceeding: stack detection returns no-match for an empty directory, an unknown stack, and a mixed Python-and-Rust repository, writes nothing itself, and reports which signals it saw'
  - 'If proceeding: lrh project init gains an opt-in option that takes auto or a registry entry name. auto applies the detected entry and creates no template files on no-match; a named entry applies to a repository with no stack signals (including a new empty directory) and is refused, creating no template files, when detection sees signals of a different or mixed stack. Both use the existing CREATE/SKIP plan output, existing profiles and default behavior are unchanged when the option is absent, and existing files are never overwritten or merged, including under --force'
  - 'If proceeding: template trees ship in the built wheel (include-package-data with setuptools-scm already ships git-tracked package files, so no new package-data glob is expected), template scripts keep their executable bit when applied, and the release smoke in src/lrh/dev/release_smoke.py (run by scripts/release-smoke) proves the registry resolves and an entry applies from an installed wheel'
  - 'If proceeding: ci_assess_status and ci_implement_workflow report the registry match or no-match as advisory context supplied by the request service; neither template rejects a matched Rust repository for being non-Python (the ABORT_NOT_PYTHON status in ci_assess_status and the primarily non-Python abort reason in ci_implement_workflow), and the ci_implement_workflow implementation guidance covers that Rust case; the judgment gate otherwise remains'
  - 'If proceeding: unit tests cover detection (python, rust, mixed, unknown, empty), auto and named application (including a named entry on an empty and on a conflicting repository), and non-clobbering; docs/how-to/project-setup/ci.md section 10, README.md, and a new docs/reference/cli/project.md page describe the registry, the option, and the gate; lrh validate reports 0 errors'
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
  - src/lrh/dev/release_smoke.py
  - src/lrh/assist/request_service.py
  - src/lrh/assist/templates/request/ci_assess_status.md
  - src/lrh/assist/templates/request/ci_implement_workflow.md
  - docs/how-to/project-setup/ci.md
  - README.md
  - docs/reference/cli/project.md
  - project/memory/decision_log.md
---

## Summary

Add a small registry of CI and toolchain-pin templates keyed by detected stack (Python with black and ruff, Rust with cargo fmt and clippy), behind a conservative gate that auto-applies nothing on an unknown or ambiguous stack. Apply it opt-in at `lrh project init`, by detection or, for a new repository, by naming the entry, and surface it to the existing CI request templates for retrofitting existing repos.

## Problem / Context

New repositories repeatedly hit CI-versus-local drift because formatter and linter versions are not pinned: LRH solved this for itself (`pyproject.toml` `required-version` plus `constraints-dev.txt`, see `project/design/dev_toolchain_reconciliation.md`), but `lrh project init` ships none of it, so every new repo or agent rediscovers the problem. The CI request templates (`ci_assess_status`, `ci_implement_workflow`) decide whether CI work is appropriate, but are Python-biased (`ci_assess_status` routes non-Python repos to `ABORT_NOT_PYTHON`, and `ci_implement_workflow` lists a primarily non-Python repository as an abort reason) and have no template library to apply.

`PROP-CI-CAPABILITY-SCAFFOLDING` defers reusable templates until dogfooding evidence exists, and EV-0009 section 8 asks for at least two repository-family dogfood records first. This work item therefore makes that evidence its first deliverable and keeps an off-ramp (`docs/how-to/project-setup/ci.md` section 10) if the evidence says templates are not worth maintaining. Bootstrap constraints found in `src/lrh/project/bootstrap.py`: `apply_plan` uses `write_text` (no executable bit) and `--force` overwrites existing files. Template files of any type already ship in the wheel when git-tracked (`include-package-data` with `setuptools-scm`).

Bootstrap writes no `pyproject.toml` or `Cargo.toml`, so a brand-new repository has no stack signals to detect. Naming an entry is what serves new repositories; detection serves existing ones.

### Duplication search
- In-repo: No existing implementation found. Related: `project/design/proposals/proposed/ci-capability-scaffolding.md` (its stage 4, the workstream's phase 5, reassesses templates), `src/lrh/assist/templates/request/ci_assess_status.md`, `src/lrh/assist/templates/request/ci_implement_workflow.md`, `docs/how-to/project-setup/ci.md` section 10, `src/lrh/project/bootstrap.py` (no CI group).
- Sibling repos: None identified as implementing this; Velumin (Cargo.toml present) and LCATS, Taurcode, Taurworks (named in EV-0009 section 7) are dogfood candidates.
- External libraries: cookiecutter and copier exist, but `PROP-CI-CAPABILITY-SCAFFOLDING` non-goals exclude a universal project generator, and neither knows LRH's assess/abort gate.
- Recommendation: Proceed, extending the existing staged strategy rather than paralleling it.

### Demand search
- Work items: Found: seeds `WI-CI-REQUEST-TEMPLATES` (this item edits the same two templates), `WI-CI-TEMPLATE-FRAGMENTS-ASSESSMENT` and `WI-CI-SKILL-PROTOTYPE` listed in `WS-CI-CAPABILITY-SCAFFOLDING` (no WI files exist; `project/work_items/README.md` says create them only when the phase is ready). This item overlaps the first, partially satisfies the second and supplies input to the third. `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` (proposed) overlaps only for LRH's own scripts.
- Proposals: Found: PROP-CI-CAPABILITY-SCAFFOLDING — "CI Capability Scaffolding" (may be partly satisfied).
- Backlog: No matching entries.
- Recommendation: Linked into `WS-CI-CAPABILITY-SCAFFOLDING` `work_items:`; do not auto-close anything.

## Scope

- Dogfood `lrh request assess-continuous-integration-status` read-only on one non-LRH Python repo and one Rust repo and record the evidence.
- Add the two-entry registry and a conservative stack-detection gate.
- Apply an entry (detected or named) opt-in at `lrh project init`, never overwriting existing files.
- Surface the match to the existing CI request templates for retrofits.
- Tests and docs for the above.

## Required Changes

Paths below are a proposed layout; the implementor may adjust names.

1. Run the read-only CI assessment against one non-LRH Python repo and one Rust repo; record each as `project/evidence/EV-<next>.md`. Do not modify those repositories.
2. Record the proceed-or-playbook-only verdict in `project/memory/decision_log.md`; stop here if the verdict is playbook-only.
3. Add `src/lrh/project/ci_templates.py` with the registry and `detect_stack(project_root)` returning a single unambiguous match or no-match with the signals seen.
4. Add template trees `src/lrh/templates/ci/python-black-ruff/` and `src/lrh/templates/ci/rust-cargo-fmt-clippy/` (workflow YAML calling repository scripts, version-pin files, wrapper scripts), derived from the evidence.
5. Extend `src/lrh/dev/release_smoke.py` to prove installed-wheel resolution and application; keep the template files git-tracked so they ship.
6. Add the opt-in option (`auto` or an entry name) to `lrh project init` in `src/lrh/cli/main.py` and `src/lrh/project/bootstrap.py`; reuse the CREATE/SKIP plan format; bypass `--force` overwrite semantics for this group; preserve the executable bit.
7. Have `src/lrh/assist/request_service.py` supply the registry result (the templates are static text apart from substituted variables; the request CLI already has `--repo-root`). Update `ci_assess_status.md` and `ci_implement_workflow.md` to report it, and relax their non-Python abort rules only as far as a matched Rust repo requires, including Rust implementation guidance in the latter. Update any tests pinning template text.
8. Add unit tests under the repository test layout; update `docs/how-to/project-setup/ci.md` section 10 and `README.md`, and create `docs/reference/cli/project.md`.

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

- Evidence records exist for one non-LRH Python repo and one Rust repo before any template lands.
- Off-ramp: a playbook-only verdict recorded in the decision log, with the evidence records and `lrh validate` at 0 errors, resolves the item; the criteria below apply only if proceeding.
- The registry has exactly two entries, and detection returns no-match for empty, unknown, and mixed repos.
- `lrh project init` applies an entry only when opted in: `auto` follows detection; a named entry works on a repo with no stack signals and is refused on a conflicting or mixed one. Existing files are never overwritten or merged, including under `--force`.
- Templates are present in the built wheel and the release smoke proves it; scripts keep their executable bit.
- Both CI request templates report the registry result, and neither rejects a matched Rust repo for being non-Python.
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
- False-positive detection: a wrong match would write CI files into the wrong kind of repo; `auto` defaults to no-match on any ambiguity, and a named entry is refused on conflicting signals.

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
- Option name and spelling for `lrh project init` (provisional: `--ci-template auto|<entry>`).
- When a named entry is applied to a new repository, does the template create a minimal `pyproject.toml` or `Cargo.toml`, or leave that to the language tooling?
- What should a named entry do on a repository whose stack the detector does not recognise (for example JavaScript), and on one that already matches it?
- Should a retrofit be all-or-nothing? Adding only the missing files could leave a new workflow calling existing scripts with a different interface; Velumin already has `scripts/format`, `scripts/lint`, and `scripts/test`.
- Is one Rust repository enough evidence, given that `docs/how-to/project-setup/ci.md` section 10 asks for several repositories to agree before using templates?

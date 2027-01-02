---
execution_id: 2026_12_22_22_21_20_WI_CI_STACK_TEMPLATE_REGISTRY
prompt_id: PROMPT(AD_HOC:WI_CI_STACK_TEMPLATE_REGISTRY)[2026-12-22T21:06:20+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1016
commit: 1a1a845f913b253fe3e3f22db12644cc71dc088e
created_at: 2026-12-22T22:21:20+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CI-STACK-TEMPLATE-REGISTRY.md
session_transcript: claude-app:684b2d61-a0a1-4de2-996a-3b5ee9b779da
---

# Summary

Create the planning artifact `WI-CI-STACK-TEMPLATE-REGISTRY` via `/lrh-work-item`: a stack-gated registry of CI and toolchain-pin templates (Python with black and ruff, Rust with cargo fmt and clippy), applied opt-in at `lrh project init` and surfaced to the existing CI request templates for retrofits. This is issue 1 from the repo-friction categorization. This record documents the work item's creation only; it does not implement it, so it is bucketed `AD_HOC` rather than under the new work item's own ID.

# Result

- Wrote `project/work_items/proposed/WI-CI-STACK-TEMPLATE-REGISTRY.md` (`status: proposed`) on branch `xenotaur/feat/wi-ci-stack-template-registry`, cut from `origin/main` at `f8a3e662`, and opened PR #1016.
- The prior-art check found the territory is already owned by `PROP-CI-CAPABILITY-SCAFFOLDING` and `WS-CI-CAPABILITY-SCAFFOLDING`, which defer reusable templates until dogfooding evidence exists (EV-0009 section 8). The work item therefore makes non-LRH Python and Rust dogfood evidence its first acceptance criterion, with an off-ramp to playbook-only per `docs/how-to/project-setup/ci.md` section 10. The user chose "write as drafted" over splitting the evidence pass into its own work item.
- Constraints found in `src/lrh/project/bootstrap.py` and `pyproject.toml` were recorded in the work item: `apply_plan` drops the executable bit, `--force` overwrites existing files, and package-data globs only `*.md` for `lrh` templates.
- Citations were re-verified unchanged after `origin/main` advanced 40 commits (`1f2b322e` to `f8a3e662`) during drafting.
- The CI Agent Skill wrapper (workstream phase 4 seed `WI-CI-SKILL-PROTOTYPE`) was deliberately left out of scope.

# Validation

- `lrh validate` — 0 errors, 1 warning (pre-existing, on the unrelated resolved item `WI-LRH-DURABLE-MANUAL-RUN-STATE`)
- `lrh work-items validate` — 0 errors; none of the 134 pre-existing warnings mention this item
- `lrh work-items readiness WI-CI-STACK-TEMPLATE-REGISTRY` — `prompt_ready: yes`, no blocking items, no warnings
- `scripts/format`, `scripts/lint`, `scripts/test` — not run; this PR adds only markdown control-plane files and no Python or tests

# Follow-up

- Offered, not yet taken: add `WI-CI-STACK-TEMPLATE-REGISTRY` to `WS-CI-CAPABILITY-SCAFFOLDING` `work_items:` (workstream phase 5 seed overlap); the workstream lists only `WI-CI-PLAYBOOK` today.
- The CI Agent Skill wrapper (option D of issue 1) remains unplanned; it corresponds to the workstream seed `WI-CI-SKILL-PROTOTYPE` and should consume this registry once it exists.
- Open design questions are recorded in the work item (mixed Python and Rust repos, `pyproject.toml` `required-version` handling, pin-freshness owner, dogfood repo choice, option name).
- At closeout (after PR #1016 merges): land this record. The work item itself stays `proposed` until implemented.

# Project Setup Playbooks

Project setup playbooks capture reusable, human-facing setup and validation guidance that can be applied across LRH and downstream repositories without forcing every project into one template.

## Playbooks

- [CI setup and debugging](ci.md) — assess, repair, and harden continuous integration across heterogeneous repositories using canonical commands, reproducible tool versions, workflow guardrails, and evidence-backed debugging.
- [Setting up the desktop app toolchain](desktop-toolchain.md) — opt-in Rust/Tauri setup, test tiers, and CI for the optional desktop app, all through the repository scripts with `--desktop`; Python-only work never needs it.
- [Setting up a conda environment](conda-environment.md) — bootstrap a personal conda (or venv) development environment for this repository, and why there's no committed `environment.yml` to build from.
- [Branch protection for LRH repositories](branch-protection.md) — optional branch rulesets for repos that use the LRH skills, how `/lrh-land` closeout behaves with and without a pull-request requirement, why a bypass permission does not make a direct push appropriate, and the auto-merge opt-in.
- [Claude Code permission allowlist](claude-code-permissions.md) — what the project-level `.claude/settings.json` pre-approves, what it deliberately still gates, and how to extend it.
- [PII and sensitive-content philosophy](pii.md) — decide whether and how to check a repository for PII or misplaced sensitive documents, why detection stays audit-only and opt-in, and how remediation differs from credential handling.

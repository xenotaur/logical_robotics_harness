# Project Setup Playbooks

Project setup playbooks capture reusable, human-facing setup and validation guidance that can be applied across LRH and downstream repositories without forcing every project into one template.

## Playbooks

- [CI setup and debugging](ci.md) — assess, repair, and harden continuous integration across heterogeneous repositories using canonical commands, reproducible tool versions, workflow guardrails, and evidence-backed debugging.
- [Setting up the desktop app toolchain](desktop-toolchain.md) — opt-in Rust/Tauri setup, test tiers, and CI for the optional desktop app, all through the repository scripts with `--desktop`; Python-only work never needs it.
- [Setting up a conda environment](conda-environment.md) — bootstrap a personal conda (or venv) development environment for this repository, and why there's no committed `environment.yml` to build from.
- [Claude Code permission allowlist](claude-code-permissions.md) — what the project-level `.claude/settings.json` pre-approves, what it deliberately still gates, and how to extend it.
- [Branch protection for repositories that use the LRH skills](branch-protection.md) — whether and how to add rulesets or classic branch protection, what `/lrh-land` closeout does on a protected versus an unprotected base branch (direct push by SHA, or a closeout PR and your merge reply), why a bypass permission doesn't make a direct push appropriate, and which GitHub claims could not be verified.
- [PII and sensitive-content philosophy](pii.md) — decide whether and how to check a repository for PII or misplaced sensitive documents, why detection stays audit-only and opt-in, and how remediation differs from credential handling.

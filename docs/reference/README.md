# Reference

Reference documentation records exact, stable LRH behavior that readers need to look up.

## What belongs here

- CLI command behavior, options, inputs, outputs, and exit expectations.
- Schemas, frontmatter fields, file formats, and validation rules.
- Stable repository conventions and documentation placement rules.
- Precise compatibility notes that should be maintained as behavior changes.

## What does not belong here

- Guided lessons that teach by walking through an example.
- Task recipes that combine multiple reference facts into an operational procedure.
- Design rationale without normative behavior.
- Duplicated project status, active work, or evidence from [`../../project/`](../../project/).

## How to decide whether to add content here

Add content here when the reader needs to look up exact behavior and expects the answer to stay synchronized with implementation or accepted project conventions. If content becomes a task procedure, put it in [how-to guides](../how-to/README.md) and link back to reference facts. If it becomes conceptual background, put it in [explanations](../explanations/README.md).

## Reference subsections

- [CLI reference](cli/README.md) — command-oriented reference material, including docs-request workflows.
- [Schema reference](schemas/README.md) — project-control and file-format reference material.
- [Agent skills config](schemas/agent-skills-config.md) — optional `project/agent_skills.yaml` schema for repository-local skill install defaults.
- [LRH skills](skills.md) — complete register of every LRH agent skill: what it is, when to use it, its invocation tier, and its argument.
- [Export and session-ID skills](export-and-session-id-skills.md) — every `/lrh-export` and `/lrh-session-id` skill (dispatchers, per-vendor variants, deprecated stubs) with what each wraps, its invocation rule, archive default, confirm gate, and `session_transcript` pointer format.
- [VCS backend interface](vcs-backend.md) — the backend-neutral action and backend contract behind `lrh vcs`, its error scope, and how to add a backend.
- [Desktop server protocol](desktop-server-protocol.md) — versioned machine contract for a desktop supervisor that owns an `lrh serve --desktop-protocol` child.
- [Documentation structure](documentation-structure.md) — placement guide for future human-facing docs.
- [Docs audit artifact convention](docs-audit-artifact-convention.md) — Markdown-first contract for docs-audit artifacts used by prompt-driven docs organization workflows.

## Related operational guides

- [How to run a release](../how-to/run-a-release.md) contains command and release-process details for maintainers.

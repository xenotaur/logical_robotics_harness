# CLI Reference

CLI reference documents exact behavior for LRH command-line entrypoints.

## What belongs here

- Stable command syntax, options, arguments, outputs, and exit behavior.
- Command-specific notes that must remain synchronized with implemented CLI behavior.
- Links from task-oriented guides to the exact command facts they rely on.

## What does not belong here

- Broad operational playbooks that happen to call CLI commands.
- Beginner tutorials that introduce the CLI through a full learning path.
- Internal implementation notes that are not user-facing command behavior.
- Project-control state copied from [`../../../project/`](../../../project/).

## How to decide whether to add content here

Add content here when the reader already knows which command they need and wants exact details. If the document tells a reader which commands to choose for a task, it probably belongs in [how-to guides](../../how-to/README.md) and should link back here for command specifics.

## Currently relevant docs

- [`validate`](validate.md) — validate LRH project control files.
- [`doctor`](doctor.md) — diagnose LRH project bootstrap readiness, or run the one-time `--fix-frontmatter` content migration.
- [`snapshot`](snapshot.md) — generate Markdown context packets from project control files.
- [`survey`](survey.md) — survey Python source trees for assist planning workflows.
- [`branches`](branches.md) — report-only local branch hygiene survey; classifies local branches and can write reviewable delete commands, but never deletes anything itself.
- [`request`](request.md) — render request prompts and inspect request-template resolution, including `audit_docs` and `organize_docs`.
- [`conversation`](conversation.md) — convert local conversation artifacts such as ChatGPT PDF exports.
- [`sessions`](sessions.md) — reconcile execution-record session pointers with the private session archive.
- [`steward`](steward.md) — manage the session steward's store (runs, leases, ownership, run-tagged inbox and close-log rows), gather read-only per-session evidence, scan transcripts for hard stops and review flags, and validate snapshot and thread-map files.
- [`serve`](serve.md) — start the safe-default local read-only server skeleton.
- [`dependency-map`](dependency-map.md) — print the read-only snapshot of a declared dependency-map view.
- [`work-items`](work-items.md) — validate, audit, and diagnose prompt-readiness for work-item files.
- [`check-id`](check-id.md) — check whether a `WI-*`, `WS-*` or proposal slug is already used: locally, on `origin` or in an open PR.
- [`secrets`](secrets.md) — scan, review, and purge leaked secrets from a repository's git history.
- [`pii`](pii.md) — scan a repository's full git history for misplaced documents and PII-shaped content.
- [`meta`](meta.md) — manage LRH meta workspaces and project registry records.
- [`skills`](skills.md) — install and inspect LRH agent skills for Claude, Codex, and Antigravity targets, and export ChatGPT upload bundles and a Claude plugin marketplace.
- [`backlog`](backlog.md) — list and search per-file backlog entries, and search legacy backlog files; read-only.
- [`memory`](memory.md) — write, list, validate, repair, recover orphaned worktree memories, sync, read, search, export, import, and transfer Claude Code's per-project memory corpus.
- [`approval`](approval.md) — publish a gate question record, and list the pending ones.
- [`chain-defaults`](chain-defaults.md) — report chain-authorization gate policy, skip-consent validity, and gate-definition staleness.
- [`agent-skills`](agent-skills.md) — report `project/agent_skills.yaml`'s resolved install-policy state.
- [`pr-brief`](pr-brief.md) — gather facts for, and render, a visual pull request briefing (used by `/lrh-pr-explain`).
- [`vcs`](vcs.md) — run backend-neutral VCS actions; currently the SHA-locked pull-request merge that `/lrh-land` and `/lrh-confirm-fixes` present.
- [`hooks`](hooks.md) — opt-in Claude Code hook commands; currently the `PreToolUse` check that denies a closing question offering `/lrh-execute` for a blocked or unavailable work item.

# LRH skills

This page is the complete register of LRH agent skills: what each one is, when
to use it, whether an agent may invoke it without being asked, and what argument
it takes. It is a lookup, not a lesson — scan it to find the skill you need, then
follow the links below for depth.

One row per skill directory under `src/lrh/skills/`. The `_shared/` directory is
not a skill: the installer skips `_`-prefixed directories, so it is excluded here.

## What this page is not

Readers arrive here for four different reasons. Only the first is this page:

- **What each skill is** — this page.
- **Installing skills per backend** — [Use LRH with AI Agent Assistants](../how-to/use-lrh-with-agent-assistants.md),
  organized by backend (Claude Code, Codex App, Antigravity, and others).
- **Updating installed skills** — [Keep skills up to date](../how-to/keep-skills-up-to-date.md),
  for status, diffs, and force-updates.
- **The `lrh skills` command itself** — [`lrh skills` CLI reference](cli/skills.md).
  That page documents the installer; this one documents the installed.

The export and session-ID families have their own deeper reference:
[Export and session-ID skills](export-and-session-id-skills.md) covers that
family in more depth — wrapped command, invocation rule, pointer format, and,
for the skills that write, archive defaults and confirm gates. Their rows below link into it rather than restate it.

## Invocation tiers

The tier column is a mechanical reading of each skill's frontmatter, not an
editorial judgment. Three states are possible, because two different keys govern
invocation and a skill may carry neither:

- **Explicit only** — the skill sets `disable-model-invocation: true`. An agent
  must not select it; the user invokes it by name. All three are deprecated
  stubs kept so an old name still resolves: `/lrh-antigravity-export`,
  `/lrh-codex-export`, and `/lrh-codex-session`. Do not select them for new work.
- **Conditional** — the skill states `when_to_use:`, which names the situations
  that justify invoking it and, usually, the ones that do not. This is the
  normal case. Two skills additionally state `disable-model-invocation: false`
  explicitly rather than leaving it absent — `/lrh-config-gates` and
  `/lrh-config-skills` — and are marked as such below.
- **Unconstrained** — the frontmatter carries neither key, so it sets no
  invocation constraint at all. These are the four session-ID skills:
  `/lrh-session-id`, `/lrh-session-id-antigravity`, `/lrh-session-id-claude`,
  and `/lrh-session-id-codex`. They are metadata-only — they report a pointer
  and write nothing — which is why other skills call them directly. Read this
  tier as "frontmatter states no rule," not as a grant of free invocation.

A skill's own gates are separate from its tier: many Conditional skills stop at
a confirm gate before writing anything, whoever invoked them.

## Skill catalog

Alphabetical by skill. Purpose and "when to use" are condensed from each
skill's `description:` and `when_to_use:` frontmatter; the argument column
reproduces `argument-hint:` verbatim, and `—` means the skill takes none.

| Skill | Purpose | When to use | Invocation tier | Argument |
| --- | --- | --- | --- | --- |
| [`/lrh-antigravity-export`](export-and-session-id-skills.md) | Deprecated stub; hands off to `/lrh-export-antigravity` with the same arguments. | Do not select for new work — use the replacement. | Explicit only | `[--out OUTPUT.md] [--transcript-path PATH \| --conversation-id ID \| --latest]` |
| `/lrh-closeout` | Runs post-execution closeout: lands execution records, resolves work items, closes workstreams, adopts proposals. | After a merged PR, resolved WI, or closed WS, or as the last link in a human-initiated `/lrh-land` or `/lrh-execute` chain. Aborts on a PR that is not `MERGED`. | Conditional | `[pr-url \| WI-ID \| WS-ID]` |
| [`/lrh-codex-export`](export-and-session-id-skills.md) | Deprecated stub; hands off to `/lrh-export-codex` with the same arguments. | Do not select for new work — use the replacement. | Explicit only | `[THREAD_ID]` |
| [`/lrh-codex-session`](export-and-session-id-skills.md) | Deprecated stub; hands off to `/lrh-session-id-codex` with the same arguments. | Do not select for new work — use the replacement. | Explicit only | `[THREAD_ID]` |
| `/lrh-config-gates` | Inspects and changes chain-defaults gate policy: the four human-decidable fields, consent-hash validity, and gate staleness, in one read. | To inspect or change chain-authorization gate behavior. Never to decide a gate on the user's behalf; each change and the consent grant confirm separately. | Conditional &nbsp;(explicit `false`) | `[--project-root <path>]` |
| `/lrh-config-skills` | Inspects and sets `project/agent_skills.yaml` install policy (sources, targets, scope); may create the file, since nothing else does. | To inspect or change this repository's `lrh skills install` defaults. Not for other project config; `install.overwrite` is display-only. | Conditional &nbsp;(explicit `false`) | `[--project-root <path>]` |
| `/lrh-confirm-fixes` | Pre-merge pass: verifies pushed fixes against the live HEAD diff, resolves satisfied threads, surfaces exceptions, ends at a merge-readiness verdict. | Only after review-response work has been applied, or from `/lrh-land`. Never as a general review trigger or to retrigger a hosted review bot. | Conditional | `[pr-url] [--subagent] [--surface-human]` |
| `/lrh-create-skill` | Creates a project-local skill under `src/lrh/skills/<name>/`, renders it into the install targets, and indexes it in `CLAUDE.md`. | To add a skill, automate a recurring workflow, or capture domain knowledge for reuse. Not for discussing existing skills. | Conditional | `[skill-name]` |
| `/lrh-design` | Produces a structured design: prior art, best practices, high- and low-level choices, trade-offs, and a recommendation. | When the LRH design process specifically is wanted. A generic design question does not need it; nothing writes before the Step 4 offer. | Conditional | `<feature, improvement, or system to design>` |
| `/lrh-doc-audit` | Audits a docs tree against Diátaxis, classifies each page, finds gaps and stale links, and writes a structured audit artifact. | When a docs-audit artifact is actually wanted, typically to scope a human-initiated `/lrh-doc-organize` workflow. Not for a general question about docs structure. | Conditional | `[docs-root-path]` |
| `/lrh-doc-organize` | Implements one scoped phase of a Diátaxis-informed reorganization — moves, stubs, README updates — as a reviewable PR. | To implement one reorganization phase, ideally from an audit artifact. Not for a general documentation edit. | Conditional | `[audit-path] [--phase N]` |
| `/lrh-doc-work` | Updates docs to reflect work that has landed, classifying each needed change by quadrant. | After a specific merged PR, resolved WI, or closed WS. Not for general documentation editing. | Conditional | `[pr-url \| WI-ID \| WS-ID]` |
| `/lrh-execute` | Takes one work item from implementation to merged: resolves the target, enforces `depends_on`, then inlines `/lrh-implement` and `/lrh-land`. | Only on an explicit request to execute a specific WI or WS end-to-end. The chain-authorization gate still runs first. | Conditional | `[WI-ID or WS-ID]` |
| [`/lrh-export`](export-and-session-id-skills.md) | Dispatcher: detects the vendor and runs the matching `lrh-export-<vendor>` skill inline. | Only on an explicit request to export or archive a transcript. Never proactively — every variant writes a durable copy by default. | Conditional | `[claude\|codex\|antigravity] [VARIANT_ARGS...]` |
| [`/lrh-export-antigravity`](export-and-session-id-skills.md) | Exports an Antigravity session to a private Markdown artifact and verifies it with `lrh conversation inspect-export`. | Only on an explicit request to export an Antigravity session. Never proactively; `--force` always waits for confirmation. | Conditional | `[--out OUTPUT.md] [--transcript-path PATH \| --conversation-id ID \| --latest]` |
| [`/lrh-export-claude`](export-and-session-id-skills.md) | Exports a Claude Code session to a private Markdown artifact and verifies it with `lrh conversation inspect-export`. | Only on an explicit request to export a Claude Code session. Never proactively; `--force` always waits for confirmation. | Conditional | `[--out OUTPUT.md] [--transcript-path PATH \| --session-id ID \| --current \| --latest]` |
| [`/lrh-export-codex`](export-and-session-id-skills.md) | Exports a Codex task through the Codex app-server exporter, then verifies the artifact and reports metadata only. | Only on an explicit request to export or archive a Codex thread. Never inferred from a passing mention of Codex. | Conditional | `[THREAD_ID]` |
| `/lrh-implement` | Runs the three-phase execution session: mints a prompt ID, confirms a plan, branches, implements, validates, opens a PR, records execution. | To execute a defined work item or ad-hoc task traceably, or as a link in a human-initiated `/lrh-execute` chain. Not for exploratory discussion. | Conditional | `[WI-ID or task description]` |
| `/lrh-land` | Drives an open PR through the terminal lifecycle: chain gate, review-response, confirm-fixes, merge gate, closeout. | Only on an explicit request to land a specific open PR, or from `/lrh-execute`. The chain-authorization gate still runs first. | Conditional | `[pr-url]` |
| `/lrh-pr-explain` | Explains a PR as a visual HTML briefing — summary, file treemap, diagrams, file-by-file breakdown, tests, pre-merge notes. Report-only. | To understand what a PR does before reviewing it. For a go/no-go use `/lrh-pr-triage`; to merge it use `/lrh-land`. | Conditional | `<pr-number-or-url> [--out DIR]` |
| `/lrh-pr-triage` | Investigates an open PR and produces an evidence-backed go/no-go landing recommendation. Report-only. | To decide whether to merge, close as obsolete, or hold a specific open PR. | Conditional | `<pr-number-or-url>` |
| `/lrh-proposal` | Creates a design proposal under `project/design/proposals/proposed/<slug>/`, written only after confirmation. | Only when actually creating a proposal artifact. Not for discussing or querying proposals. | Conditional | `[slug]` |
| `/lrh-readiness` | Closes the ready-work-item loop for a thin work item: drafts a patch, applies it after approval, re-validates readiness. | When a specific thin work item has a readiness gap to close. Not for general work-item discussion. | Conditional | `[WI-ID]` |
| `/lrh-review-response` | Fetches open PR review comments, triages each against the embedded protocol, applies fixes, and pushes to the open PR. | When the user wants open review comments addressed, or as a link in a human-initiated `/lrh-land` chain. Not merely because a PR was mentioned with no request to address them. | Conditional | `[pr-url]` |
| `/lrh-self-review` | Dispatches a cold-context subagent to review a diff or PR independently — a substitute for a hosted bot review. | Only at its two trigger points: diff-mode before a PR's first push, or PR-mode from `/lrh-confirm-fixes`. Not for ad-hoc review. | Conditional | `[--apply \| --pr <pr-url>]` |
| [`/lrh-session-id`](export-and-session-id-skills.md) | Dispatcher: detects the vendor and runs the matching `lrh-session-id-<vendor>` skill inline. Metadata-only. | When a record needs a session pointer and the caller does not want to pick the vendor skill itself. | Unconstrained | `[claude\|codex\|antigravity] [VARIANT_ARGS...]` |
| [`/lrh-session-id-antigravity`](export-and-session-id-skills.md) | Reports an Antigravity conversation as `antigravity-app:<id>`, without exporting transcript content. | When a record needs the pointer but no archive was requested. | Unconstrained | `[CONVERSATION_ID]` |
| [`/lrh-session-id-claude`](export-and-session-id-skills.md) | Reports a Claude.app session as `claude-app:<host-uuid-stem>`, plus the title, branch, PR, and alias eligibility `lrh prompt record-session-alias` needs. | When a record needs the Claude session pointer, including from `/lrh-closeout`, `/lrh-land`, and `/lrh-implement`. | Unconstrained | `[HOST_SESSION_ID \| PR_NUMBER \| PR_URL \| BRANCH]` |
| [`/lrh-session-id-codex`](export-and-session-id-skills.md) | Reports a Codex task as `codex-app:<id>`, without exporting transcript content. | When a record needs the pointer but no archive was requested. | Unconstrained | `[THREAD_ID]` |
| `/lrh-session-triage` | Judges one Claude Code desktop session — verdict, evidence, hard stops, loose ends, recommendation. Report-only. | To get a grounded judgment of one specific session. Not for the current session, not for sweeping many, and never to act on the verdict. | Conditional | `<session-id \| exact title \| folder>` |
| `/lrh-steward-resume` | Hands a steward run from one session to the next: the outgoing steward writes the handoff and closes the run, the new one opens its successor and reports what is in flight and still open. | Only when asked to hand over, take over or resume a steward run. Not to open a fresh run or to judge sessions. | Conditional | `RUN_ID \| --hand-over RUN_ID` |
| `/lrh-steward-start` | Opens a long-lived steward run over sessions, folders, repositories or the machine, after showing the scope and current runs. | Only when asked to start a steward run. Not to survey sessions, which needs no run, or to take over an existing one. | Conditional | `[scope ...]` |
| `/lrh-work-audit` | Surveys open work items, scores them for priority, and reports drift between declared state and repository reality as a structured audit artifact. | When a work-item audit artifact is actually wanted, or before triaging and executing work items. Not for a general question about work items. | Conditional | `[--scope proposed\|all] [WI-ID ...]` |
| `/lrh-work-item` | Creates a work item under `project/work_items/proposed/`, written only after confirmation. | Only when actually creating a work-item artifact. Not for discussing or querying work items. | Conditional | `[WI-ID]` |
| `/lrh-work-remains` | Reports what a session accomplished and what remains, grounded in tracked repo state against a fixed 18-item checklist. Read-only. | When a grounded "what's left" picture is wanted. Not merely because a session touched many files. | Conditional | — |
| `/lrh-workstream` | Creates a workstream node at `project/workstreams/proposed/<WS-ID>.md`, written only after confirmation. | Only when actually creating a workstream artifact. Not for discussing or querying workstreams. | Conditional | `[WS-ID]` |

## Source of truth

The `SKILL.md` frontmatter under `src/lrh/skills/*/` is canonical. This page is
a maintained projection of it, written by hand for this first version; nothing
generates or drift-checks it yet. When the two disagree, the frontmatter wins —
and this page is the thing to fix.

Two consequences worth stating plainly. A skill added, renamed, or retired
without a matching edit here leaves this page stale, and nothing will say so.
And the counts a reader might derive from the table are true of the commit they
read it at, not standing facts: re-derive from `src/lrh/skills/` rather than
quoting a total from here.

`CLAUDE.md`'s `## Skills` section is a separate, deliberately narrower index:
one line per skill for in-editor discovery, omitting the deprecated stubs, with
no tier or argument column and only incidental when-to-use guidance inside some
descriptions. It is not drifting from this page; it answers a different
question.

## Related reference

- [Export and session-ID skills](export-and-session-id-skills.md) — per-family depth for the export and session-ID skills.
- [`lrh skills` CLI reference](cli/skills.md) — the installer command, its targets, scope, and status values.
- [Agent skills config](schemas/agent-skills-config.md) — the optional `project/agent_skills.yaml` install-defaults schema.
- [Use LRH with AI Agent Assistants](../how-to/use-lrh-with-agent-assistants.md) — installing and operating skills per backend.
- [Keep skills up to date](../how-to/keep-skills-up-to-date.md) — checking status and force-updating installed skills.

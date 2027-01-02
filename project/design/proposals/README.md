# Design Proposals

This directory holds longer-form design proposals that go beyond the
existing `project/design/design.md`, `project/design/architecture.md`,
and `project/design/repository_spec.md`. Proposals are grouped into
proposal sets (one subdirectory each) so that a single coherent body
of work — a top-level umbrella plus its sub-proposals and worked-
example appendices — can be reviewed together.

## What lives here

A proposal set is a directory under `project/design/proposals/`
containing one or more design documents that share an `id:` prefix
and a single umbrella document. Each document carries
`type: design_proposal` in its YAML frontmatter and either a
`parent:` link (for sub-proposals and appendices) or no parent
(for the umbrella document at the top of the set).

Proposals are working artifacts. Lifecycle-aware proposals distinguish
`status`, which answers whether the design decision governs the project,
from `implementation_status`, which answers whether the governed design
has been delivered. Implementation claims should be backed by
`implemented_by` work items and `evidence` links.

Adopted design proposals govern future work even before implementation
lands. Their decisions may later be folded into `design.md`,
`architecture.md`, `repository_spec.md`, or one of the related
authoritative documents under `project/design/`.

## Lifecycle

Design proposals use two separate lifecycle axes: `status` answers
whether the design decision governs the project, while
`implementation_status` answers whether the governed design has been
delivered and should be backed by `implemented_by` and/or `evidence`.
The adopted design direction is captured in
[`adopted/design-proposal-lifecycle-traceability/00_proposal.md`](adopted/design-proposal-lifecycle-traceability/00_proposal.md).

`status: proposed` — drafted but not yet adopted. The author or a
reviewer may still substantively change the proposal.

`status: adopted` — the design has been adopted. Subsequent
changes go through new proposals or directly through edits to the
canonical documents (with the proposal updated to reflect them).

`status: superseded` — replaced by a later proposal; reference the
replacement in the frontmatter `superseded_by:` field.

`status: rejected` — considered and explicitly declined. Kept for
history.

Implementation is staged separately from proposal adoption. The
lifecycle-traceability proposal defines this order: parser and
validation model; `lrh design organize`; snapshot reporting; and
dogfood migration across LRH's own proposal set.

## Current proposal sets

Entries are grouped by lifecycle bucket and sorted alphabetically by path.
The rejected, superseded, and deferred buckets have no proposal sets yet.

### Adopted

[`adopted/design-proposal-lifecycle-traceability/`](adopted/design-proposal-lifecycle-traceability/)
— Proposes first-class design-proposal decision lifecycle metadata,
separate implementation lifecycle metadata, and traceability to work
items and evidence. Status: `adopted` / `partial` (parser/model,
validation, organization, and snapshot slices are implemented; broader
lifecycle dogfooding remains ongoing).

[`adopted/dev-toolchain-env-resolution.md`](adopted/dev-toolchain-env-resolution.md)
— Decides whether LRH-managed projects should rely on Taurworks
(`.taurworks/config.toml [activation.environment]` + `tw activate`) to resolve
which environment their canonical `scripts/format`/`scripts/lint`/`scripts/test`
run in, or own a Taurworks-free mechanism. Separates version *enforcement*
(LRH-native) from environment *resolution* (the coupling question), and adopts
Option C: native version guardrails plus optional, detected Taurworks resolution
— avoiding an LRH↔Taurworks circular dependency, since Taurworks is itself
LRH-managed. Settles the optional-Taurworks detection/interface contract (§9) and
spawns `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` for the native half. Status:
`adopted` / `not_started` (documentation-only decision; guardrail implementation
tracked by the work item, optional-resolver work item deferred until the contract
is confirmed against `taurworks`'s `WI-ACTIVATION-PRODUCERS-0001`).

[`adopted/lrh-antigravity-conversation-exporter/`](adopted/lrh-antigravity-conversation-exporter/)
— Defines the design and implementation model for exporting Google Antigravity agent conversation sessions into private-by-default, non-authoritative Markdown transcript artifacts backed by generalized `ConversationExportManifest` frontmatter metadata and heuristic sensitivity scanning. Status: `adopted` / `implemented`.

[`adopted/lrh-assistants/`](adopted/lrh-assistants/)
— Introduces `project/assistants/` as a first-class artifact class: an
assistant is a persistent, backend-neutral organizational role (charter,
scope, policy, portable skill, reviewed memory, and evaluations) that any
capable agent or human can instantiate to manage a bounded workstream through
a `managed_by` binding. Status: `adopted` / `partial`.

[`adopted/lrh-chain-defaults/`](adopted/lrh-chain-defaults/)
— Introduces a git-tracked chain-defaults profile
(`project/config/chain-defaults.yaml`) that the chain-running skills propose,
the user confirms or amends, and later gates reuse as a pre-filled default,
without weakening the merge or chain-initiation gates. Status: `adopted` /
`implemented`.

[`adopted/lrh-claude-conversation-exporter/`](adopted/lrh-claude-conversation-exporter/)
— Defines the design and implementation model for exporting Claude Code session
transcripts into private-by-default, non-authoritative Markdown transcript
artifacts backed by the generalized `ConversationExportManifest` and heuristic
sensitivity scanning, delivered as a Python API, the `lrh conversation
export-claude-session` CLI, and the Claude export skill (now
`/lrh-export-claude`). Status: `adopted` / `implemented`.

[`adopted/lrh-closeout/`](adopted/lrh-closeout/)
— Introduces the `/lrh-closeout` skill, which automates post-execution
closeout (landing execution records, resolving work items, closing
workstreams, and adopting proposals), and the `lrh prompt update-execution`
CLI it uses. Status: `adopted` / `implemented`.

[`adopted/lrh-codex-app-server-conversation-export/`](adopted/lrh-codex-app-server-conversation-export/)
— Extends the adopted Codex conversation exporter design with a production
app-server-backed current-session export path: `lrh conversation
export-codex-thread` first, then the Codex export skill (now
`/lrh-export-codex`) and later target-aware `/lrh-export` wrappers after
dogfood. Status: `adopted` / `implemented`.

[`adopted/lrh-codex-conversation-exporter/`](adopted/lrh-codex-conversation-exporter/)
— Defines a Codex conversation export path: private-by-default transcript
artifacts with structured manifests and deterministic inspection commands,
making Codex sessions LRH provenance without treating raw conversation text as
authoritative. Status: `adopted` / `implemented`.

[`adopted/lrh-confirm-fixes/`](adopted/lrh-confirm-fixes/)
— Introduces the `/lrh-confirm-fixes` skill, a pre-merge pass that
independently verifies pushed review fixes against the current `HEAD` diff,
resolves the threads the diff plainly satisfies, surfaces the exceptions, and
ends at a merge-readiness verdict without merging. Status: `adopted` /
`implemented`.

[`adopted/lrh-conversations-storage-interop/`](adopted/lrh-conversations-storage-interop/)
— Holds the adopted conversation-export manifest taxonomy from the
`lrh-conversations-storage-interop` set, whose other documents remain
[proposed](proposed/lrh-conversations-storage-interop/). Records three metadata
families, keeps per-tool manifest `kind` literals, requires `kind` and
`source_tool` to be validated as a pair, and defers the archive ingestion
contract until the Jules export format is known. Status: `adopted` /
`not_started`.

[`adopted/lrh-doc-skills/`](adopted/lrh-doc-skills/)
— Introduces three Diataxis documentation skills (`/lrh-doc-audit`,
`/lrh-doc-organize`, and `/lrh-doc-work`) and adopts the policy that `lrh
request` templates inspire skill references but remain separate artifacts.
Status: `adopted` / `implemented`.

[`adopted/lrh-execution-sessions/`](adopted/lrh-execution-sessions/)
— Formalizes the three-phase execution session model (design → instruction → execution) for
Claude.app and Codex Cloud workflows; proposes optional `agent`, `instruction_source`, and
`session_transcript` fields for execution records to make Claude.app-driven PRs traceable to their
source session JSONL; integrates execution sessions into the existing workstream → work-item →
execution-record hierarchy; and notes where Taurcode meta-prompts belong in LRH's distribution
model (`src/lrh/skills/` per the now-adopted `PROP-LRH-PROJECT-LOCAL-SKILLS`). Status: `adopted` /
`implemented` (docs and `lrh validate` changes landed via `WI-EXEC-SESSIONS-DOCS` and
`WI-EXEC-SESSIONS-SCHEMA`; session discovery via `PROP-LRH-SESSION-ARCHIVE-SYNC`; the skill stage
via `/lrh-implement`; `lrh snapshot` reporting is deferred).

[`adopted/lrh-export-session-id-skill-families/`](adopted/lrh-export-session-id-skill-families/)
— Unifies conversation export and session identity into two skill families:
`/lrh-export` and `/lrh-session-id` dispatchers that detect the vendor and run
a per-vendor variant (`lrh-export-<vendor>`, `lrh-session-id-<vendor>`) for
Claude Code, Codex, and Antigravity, with deprecated stubs for the old names.
Delivered by `WS-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES`; user-facing reference in
[`docs/reference/export-and-session-id-skills.md`](../../../docs/reference/export-and-session-id-skills.md).
Status: `adopted` / `implemented`.

[`adopted/lrh-frontmatter-parser/`](adopted/lrh-frontmatter-parser/)
— Consolidates LRH's two hand-rolled frontmatter parsers onto a single
PyYAML-based parser, paired with a one-time content-safety migration, a
permanent lint guard, and updated authoring guidance. Status: `adopted` /
`implemented`.

[`adopted/lrh-gate-policy/`](adopted/lrh-gate-policy/)
— Defines LRH's canonical human-gate policy: statement-shaped cascade semantics,
single-ask restatement handling, protected merge/closeout gates, retired hosted
review-bot retriggers, gate-definition staleness, and the
`human_initiated_invocation_evidence` control required before Stage 3.5 can
activate `skip_if_opted_in`. Status: `adopted` / `implemented`.

[`adopted/lrh-land-execute/`](adopted/lrh-land-execute/)
— Introduces four chain-running skills for the post-PR lifecycle as
deliberate, human-initiated runs: `/lrh-land` (land an open PR),
`/lrh-execute` (implement a work item and land it), `/lrh-next` (propose the
next action at a planning-tree node), and `/lrh-run-tree` (a bounded navigator
and executor loop). Status: `adopted` / `partial`.

[`adopted/lrh-memory-command/`](adopted/lrh-memory-command/)
— Establishes the `lrh memory` command family for Claude Code's per-project
memory corpus: validated writes that keep each memory file and its `MEMORY.md`
index entry in step, read and search commands, export, import, and transfer
between corpora, and `lrh memory sync` into the durable session archive.
Status: `adopted` / `implemented`.

[`adopted/lrh-multi-focus-support/`](adopted/lrh-multi-focus-support/)
— Reviews gaps in LRH's single-focus model (inconsistent focus status, two
definitions of active leaf, an unused precedence resolver, and little focus
display in `lrh serve`) and recommends closing them and adding a read-only
focus registry before supporting several active foci. Status: `adopted` /
`partial` (active-leaf decoupling and focus-status semantics are implemented via
`WI-LRH-FOCUS-ACTIVE-LEAF-DECOUPLE` and `WI-LRH-FOCUS-STATUS-SEMANTICS`; the
registry and the deferred decisions remain under `WS-LRH-FOCUS-MODEL`).

[`adopted/lrh-per-file-backlog/`](adopted/lrh-per-file-backlog/)
— Replaces single-file backlogs such as `project/design/backlog.md` with one
Markdown file per entry under `project/backlog/{open,closed}/`, with minimal
validated frontmatter (including a `deferred` status and quoted, shape-checked
`related:` references), a stray-legacy-file check, and read-only
`lrh backlog list|search` views first. Status: `adopted` / `not_started`
(implementation tracked by `WS-PER-FILE-BACKLOG`, first item
`WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`).

[`adopted/lrh-pii-scan/`](adopted/lrh-pii-scan/)
— Sets LRH's approach to detecting personally identifiable information and
misplaced documents, as distinct from credential findings, and introduces `lrh
pii scan`, an audit-only, two-layer scan across full git history with
repo-configurable rules. Status: `adopted` / `implemented`.

[`adopted/lrh-project-local-skills/`](adopted/lrh-project-local-skills/)
— Establishes first-class Claude Code skill support in LRH: the `src/lrh/skills/` package directory,
the `lrh-create-skill` and `lrh-work-item` distributable skills, and a per-machine installer
(proposed as `lrh setup`, now `lrh skills install`). A sub-proposal (`01_lrh_implement_skill.md`) designs `/lrh-implement`, the skill that
encodes the three-phase execution session model for implementing work items. Status: `adopted` /
`partial` (the skills and installer shipped; installed-version tracking, per-conflict
upgrade prompts, and project `CLAUDE.md` integration are deferred).

[`adopted/lrh-secrets-command/`](adopted/lrh-secrets-command/)
— Graduates LCATS's experimental secrets-hygiene scripts into a permanent `lrh
secrets scan|review|purge` command, adding a `review` subcommand that records
the triage of gitleaks findings before any history rewrite. Status: `adopted`
/ `implemented`.

[`adopted/lrh-self-review/`](adopted/lrh-self-review/)
— Introduces the `/lrh-self-review` skill, which dispatches a cold-context
subagent to review a local diff before a PR's first push (diff-mode) or an
open PR in place of a hosted review-bot retrigger (PR-mode). Status: `adopted`
/ `partial`.

[`adopted/lrh-session-archive-sync/`](adopted/lrh-session-archive-sync/)
— Establishes a durable local archive for agent session transcripts, the `lrh
sessions` command family (`sync`, `discover`, `link`, and `report`) that
reconciles it with the control plane, and the committed, non-authoritative
`project/sessions/` index of sessions and PRs. Status: `adopted` /
`implemented`.

[`adopted/lrh-skills-target-aware-install/`](adopted/lrh-skills-target-aware-install/)
— Extends `lrh skills install` from a Claude-only installer into a target-aware Agent Skills
installer, treating `.claude/skills/` and `.agents/skills/` (Codex) as parallel first-class local
install targets rendered from a shared canonical skill source, with ChatGPT Skills deferred to a
later, separately-researched export path. Status: `adopted` / `implemented`.

[`adopted/prompt-execution-search-and-match/`](adopted/prompt-execution-search-and-match/)
— Proposes shared execution-record parsing and query infrastructure for
exact prompt-ID lookup, prompt-file-to-record matching, and exploratory
execution-record search. Status: `adopted` / `implemented` command surface,
retained as background design context for the package-owned lookup, match,
and search workflow documented in `PROMPTS.md` and
`project/executions/README.md`.

[`adopted/safe-default-agentic-extra-packaging/`](adopted/safe-default-agentic-extra-packaging/)
— Proposes safe-default non-agentic `lrh` installs with explicit
opt-in autonomous capability via `lrh[agentic]` and/or `lrh-agentic`.
Status: `adopted` / `partial` (canonical packaging/governance boundary;
optional agentic extra/package behavior remains deferred).

[`adopted/tag-push-pypi-publishing/`](adopted/tag-push-pypi-publishing/)
— Proposes Option D tag-push release design for publishing the
safe-default `lrh` distribution to PyPI via Trusted Publishing
(OIDC), with TestPyPI rehearsal, installed-wheel smoke checks, and
evidence-backed release outputs. Status: `adopted` / `partial`
(canonical release direction; release-tag CI is implemented, while PyPI
publishing remains deferred).

[`adopted/workstreams-and-recursive-planning-tree/`](adopted/workstreams-and-recursive-planning-tree/)
— Proposes a documentation-first, minimal workstream planning model
(Project → Workstream → Work Item) with recursive planning-tree
semantics kept internal-ready and explicit non-goals deferring runtime
implementation. Status: `adopted` / `partial` (near-term design basis
with control-plane slices underway). The documentation-level Workstream
Schema MVP is captured in `project/design/workstream_schema_mvp.md`.

### Proposed

[`proposed/activity-lanes-and-observational-dashboard.md`](proposed/activity-lanes-and-observational-dashboard.md)
— Proposes a lightweight, tool-agnostic activity-lane model (`project/activity/ACT-*.md`) plus
observational adapters and derived dashboard snapshots so LRH can coordinate mixed workflows
(ChatGPT, Codex Cloud/App, Claude, VS Code/manual editing, GitHub PR stabilization) without
requiring centralized `lrh run` mediation. Status: `proposed` / `not_started` (documentation-only
proposal; no runtime implementation in this PR).

[`proposed/agent-targeted-review-response-templates/`](proposed/agent-targeted-review-response-templates/)
— Records the design space for tailoring `lrh request review_response` prompts
to a known target agent versus keeping one agent-general template, recommends
additive per-agent guidance validated by dogfooding, and defers implementation
until a revisit trigger. Status: `proposed` / `deferred`.

[`proposed/ci-capability-scaffolding.md`](proposed/ci-capability-scaffolding.md)
— Proposes reusable CI capability scaffolding through a human playbook, CI request-template refresh,
later CI Agent Skill prototype design, and dogfooded template/fragments reassessment. Status:
`proposed` / `partial` (design/control-plane alignment only; no CI workflow, playbook, template,
or skill implementation in the proposal PR).

[`proposed/constitutional-sandbox-envelope/`](proposed/constitutional-sandbox-envelope/)
— Proposes a constitutional sandbox envelope for future autonomous and
semi-autonomous LRH execution: agents may propose arbitrary actions, but
only policy-checked, sandboxed, logged, and interruptible capabilities may
execute. Status: `proposed` / `not_started` (documentation-only design;
no runtime behavior changes).

[`proposed/contributor-identity-contract/`](proposed/contributor-identity-contract/)
— Formalizes the contributor identity contract: `id` is a stable, repo-local
identifier and `github` is the cross-repository correlation key, validated for
human contributors; unifying `id` values across repositories is rejected as
redundant. Status: `proposed` / `not_started`.

[`proposed/invocation-and-gate-reset/`](proposed/invocation-and-gate-reset/)
— A seven-stage program that stops review-bot retrigger spend, removes
`disable-model-invocation` fleet-wide in favor of `when_to_use` plus real
confirm gates, and redesigns LRH's human-gate corpus into one policy carried
by chain defaults, validated by dogfooding. Status: `proposed` / `partial`.

[`proposed/local-agent-dogfood/`](proposed/local-agent-dogfood/)
— Proposes building a local-first agent as a ladder of small, usable toys,
starting with a read-only question-answering toy over the current checkout,
with evaluation and safety gates scaling with each toy's authority, toward an
LRH-owned durable session boundary. Status: `proposed` / `not_started`.

[`proposed/lrh-console-local-dogfood/`](proposed/lrh-console-local-dogfood/)
— Proposes a thin Tauri desktop shell around LRH Serve, Meta, and the
workstream dependency analyzer so they are usable from the Dock and browser,
proved in small local increments starting with L0 + L1: open the app, pick a
project, and answer a planning question from the dependency map. Status:
`proposed` / `not_started`.

[`proposed/lrh-console-visual-language/`](proposed/lrh-console-visual-language/)
— Proposes Alternative D, the Enhanced Swimlane Console, as the future light/dark visual language
for `lrh serve` dashboards and LRH Console views, with UX review criteria and a first implemented
`lrh serve` checklist for evaluating safe-default tranches without making mockups pixel-perfect
acceptance criteria. Status: `proposed` / `not_started` (documentation-only direction; no UI, CSS,
server-route, frontend-framework, or safe-default MVP scope changes).

[`proposed/lrh-conversations-storage-interop/`](proposed/lrh-conversations-storage-interop/)
— Proposes a unified architecture for LRH Conversations, policy-aware storage,
and external agent interop so raw AI-assisted development conversations remain
private-by-default, non-authoritative until promoted, scoped, auditable, and
portable across tools. The set now includes a focused ChatGPT PDF conversion
adapter design as an early manual capture path from browser Save as PDF exports
to private-by-default, non-authoritative Markdown transcripts. Status: `proposed`
/ `not_started` (documentation-only direction; no storage, chat UI, converter,
scanner, MCP, GitHub, HTTP, model-provider, or run execution implementation).

[`proposed/lrh-open-work/`](proposed/lrh-open-work/)
— Proposes the `/lrh-open-work` skill and companion `lrh request open-work`
template to survey open work across git state, work-item hygiene, stale
planning documents, and untracked audit follow-ups, composing existing audits
and adding `lrh git audit` and `lrh audits list-followups`. Status: `proposed`
/ `not_started`.

[`proposed/lrh-profiles/`](proposed/lrh-profiles/)
— Proposes named, isolated LRH profiles: separate Meta config, state, and
cache plus LRH Console config, selected by `LRH_PROFILE` or `--profile`, with
one shared layout specification kept aligned across the Python and Rust
resolvers; the `default` profile is today's layout. Status: `proposed` /
`not_started`.

[`proposed/lrh-serve-operational-triage-mvp/`](proposed/lrh-serve-operational-triage-mvp/)
— Proposes a safe-default, read-only/meta-aware `lrh serve` operational triage dashboard and
prompt workbench for registered projects, deterministic swimlanes, project/design/workstream/work-item
drill-down, readiness-aware prompt affordances, and first-class capability gaps. Status: `proposed` /
`not_started` (documentation-only direction; no UI, server-route, write endpoint, autonomous dispatch,
or repository-mutation behavior).

[`proposed/lrh-session-steward/`](proposed/lrh-session-steward/)
— Proposes a session steward: a Claude Code desktop session that, within a
scoped run, triages the maintainer's other sessions, closes finished ones with
the maintainer's approval, gathers waiting sessions into a digest of
ready-to-type replies, and starts queued tasks, delivered as `/lrh-steward-*`
skills over a thin `lrh steward` CLI. Status: `proposed` / `not_started`.

[`proposed/lrh-work-dashboard/`](proposed/lrh-work-dashboard/)
— Proposes a private work dashboard showing the maintainer's workflows,
nested threads and the Claude Code desktop sessions on each, with lifecycle
status, next step, and copyable ready replies first, rendered from a versioned
steward snapshot that the hand-run steward writes now and `lrh steward` writes
later. Status: `proposed` / `not_started`.

[`proposed/lrh-signed-gate-answers/`](proposed/lrh-signed-gate-answers/)
— Proposes signed gate answers: gates publish a question record, the
maintainer answers from one place with a Touch ID-backed OpenSSH signature,
and a session acts on an answer only after `lrh approval verify` accepts it
under the maintainer's opt-in, falling back to the live ask otherwise.
Status: `proposed` / `not_started`.

[`proposed/meta-operational-triage-semantics/`](proposed/meta-operational-triage-semantics/)
— Companion semantics proposal for the LRH meta operational triage dashboard,
defining action-oriented lane meaning, deterministic precedence, evidence-backed
classification, suggested-action contracts, lifecycle-vs-lane separation, and
target vocabulary migration from current field names. Status: `proposed` /
`not_started` (documentation/control-plane only; no dashboard runtime
implementation in the proposal PR).

[`proposed/outdated-thread-recovery/`](proposed/outdated-thread-recovery/)
— Gives `/lrh-land`'s review-response and confirm-fixes loop an
always-human-gated way to recover when confirm-fixes surfaces an outdated but
unresolved review thread that needs a real diff fix. Status: `proposed` /
`not_started`.

[`proposed/review-wait-posture/`](proposed/review-wait-posture/)
— Rescoped to the bounded background-poll wait mechanism for waits that
remain, especially CI waits; its earlier retrigger decision and the dead
`self_review_preference` field are closed as obviated by
`PROP-INVOCATION-AND-GATE-RESET`. Status: `proposed` / `not_started`.

[`proposed/taurscripts-hybrid-layout/`](proposed/taurscripts-hybrid-layout/)
— Proposes a hybrid Taurscripts layout that keeps `bin/` as the stable
installed tree while giving larger tools their own development areas, with
installation made explicit through a manifest-driven workflow. Status:
`proposed` / `not_started`.

[`proposed/workstream-execution-framework/`](proposed/workstream-execution-framework/)
— Proposes future bounded execution for already-approved executable
leaves: run packet → agent-owned branch → pull request → bounded
CI/review stabilization → final run report → human/policy merge and
closeout gate. Status: `proposed` (now staged through the `WS-EXECUTION-FRAMEWORK`
planning workstream, starting with readiness, dry-run packet, and report contracts before
automation). The updated umbrella is the current entry point; older layer documents remain retained
background for runtime, lifecycle, evidence, observability, and bridge concepts. Includes a Pass-B
worked-example appendix (`WS-LCATS-CORPORA-ANALYSIS`).

## Machine-readable proposal metadata

LRH validates Markdown files under this tree as design-proposal artifacts when
their YAML frontmatter declares either `type: design_proposal` or the
compatibility alias `kind: design_proposal`. `type: design_proposal` is the
canonical spelling for new documents. If both `type` and `kind` are present,
they must agree.

Proposal IDs may use the current LRH `PROP-...` form or downstream `DP-...`
forms. Lifecycle-aware proposal frontmatter supports:

```yaml
id: PROP-EXAMPLE
type: design_proposal
status: proposed | adopted | accepted | rejected | superseded
implementation_status: not_started | partial | implemented | deferred | obsolete
implemented_by:
  - WI-...
evidence:
  - EV-...
supersedes:
  - PROP-...
superseded_by: PROP-...
```

`adopted` is the preferred status for a governing design decision. `accepted`
is still accepted as a legacy spelling and is treated as equivalent to
`adopted` for validation and bucket checks. Implementation claims should be
traceable through `implemented_by` work-item IDs and/or `evidence` IDs.
`lrh snapshot project` reports a compact design-proposal lifecycle summary,
grouping adopted proposals by implementation status, showing superseded
replacements, and displaying concise work-item/evidence traceability for
partial or implemented designs.

Frontmatter `status` is authoritative. Lifecycle bucket directories
(`proposed/`, `adopted/`, `rejected/`, and `superseded/`) are derived
human-readable organization aids. Unbucketed proposal files and bucket/status
mismatches are reported as warnings by `lrh validate`.

Use the organizer to preview or apply lifecycle bucket moves without modifying
proposal contents:

```bash
lrh design organize
lrh design organize --apply
```

The organizer preserves filenames and proposal-set relative paths under the
derived lifecycle bucket, treats legacy `accepted` as equivalent to the
`adopted/` bucket, skips README/index and non-proposal Markdown files, and
refuses unsafe overwrites. Plain `index.md` files are ignored by both validation
and organization.

## Proposal-set conventions

A proposal set directory name should be a stable, descriptive slug
(`workstream-execution-framework/`, not `proposal-001/`).

The umbrella document is `00_proposal.md`. Sub-proposals are
numbered `01_*.md`, `02_*.md`, ... in reading order. Appendices
use the prefix `appendix_` (e.g., `appendix_b_lcats_corpora_\
analysis.md`).

Each proposal-set directory contains its own `README.md` with a
reading order, status summary, and links into the canonical
documents the proposal touches. See `workstream-execution-\
framework/README.md` for the worked example.

Proposals follow `STYLE.md` (Markdown line-wrapping, frozen
dataclasses in code samples, module-not-member imports, UTF-8) and
`AGENTS.md` (evidence-grounded reasoning, manual-mode parity where
applicable, repository-as-control-plane).

## Cross-references

Proposals must reference rather than duplicate canonical documents.
When a proposal would update `design.md` or `architecture.md`, it
states the diff in narrative form. Canonical document edits may land in
the same changeset that adopts the proposal, or later when
implementation work begins. The proposal `status:` remains the
authoritative decision lifecycle signal.

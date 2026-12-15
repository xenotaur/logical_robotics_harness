---
id: AUDIT-DOCS-2026-12-13
audit_type: docs
schema_version: 1
status: proposed
repo_root: .
project_root: .
docs_root: docs
control_root: project
package_roots:
  - src/lrh
framework: diataxis
recommended_next_prompt: organize_docs
recommended_phase: scaffold
---

# Documentation audit

## Summary

`docs/` is in good structural health. The Diataxis scaffold declared in
[`docs/reference/documentation-structure.md`](../../../docs/reference/documentation-structure.md)
is real and observed: `tutorials/`, `how-to/`, `reference/`, `explanations/`, and
`conversations/` all exist, each carries a navigation README with explicit
"what belongs here / what does not" placement rules, and migrated pages left
compatibility stubs rather than breaking links. A scan of all 90 Markdown files
checked 372 internal link targets and found **zero** broken.

The audit → organize loop is also demonstrably working. The prior audit in this
directory, `AUDIT-DOCS-2026-08-21`, was scoped narrowly to the `lrh memory` CLI
gap and named `lrh sessions` as the identical case. Both are now closed:
`docs/reference/cli/memory.md` and `docs/reference/cli/sessions.md` exist. That
prior artifact explicitly disclaimed being a full-repository pass, so this audit
is the first full Diataxis classification of the tree, not a re-run.

The defect this audit finds is **coverage of the skills surface**. LRH ships 32
Claude Code skills under `src/lrh/skills/`, and they are the primary way
practitioners operate this repository. One reference page,
`docs/reference/export-and-session-id-skills.md`, already covers 11 of them
properly — the export and session-ID families plus their deprecated stubs. The
remaining **21 skills have no reference page**, and **7 are named nowhere in
`docs/` at all**. A practitioner asking "which skill lands a PR, and may an agent
invoke it unprompted?" has no page to open.

Critically, the obvious catalog substitute is **not** drifting and must not be
reported as such. `CLAUDE.md`'s `## Skills` index lists 29 entries against 32
skills, and the 3 absent are *exactly* the 3 deprecated stubs, which are
deliberately documented as stubs in `export-and-session-id-skills.md`. That is a
deliberate editorial choice, not neglect. The gap is one of **venue and
completeness** — a bare one-line index in an agent-instruction file is not a
browsable reference doc — not one of synchronization.

Four secondary findings follow, all navigation-index staleness or CLI coverage.
No accuracy defects were found in page content.

## Scope and roots inspected

Scope argument: `docs/`. Per the skill's discovery checklist, top-level
documentation files were also inspected regardless of the scope argument.

| Root | Path | Inspected |
| --- | --- | --- |
| Repository root | `.` | yes |
| Docs root | `docs/` | yes — 82 Markdown files, full walk |
| Control root | `project/` | yes — classified Meta; searched for planned docs work |
| Package root | `src/lrh/` | yes — package READMEs and the skills corpus |
| Skills corpus | `src/lrh/skills/` | yes — 33 directories, all `SKILL.md` frontmatter parsed |
| Prior audit | `project/audits/docs/docs-audit-2026-08-21.md` | yes — treated as prior art |

Top-level files inspected: `README.md`, `CONTRIBUTING.md`, `CLAUDE.md`,
`AGENTS.md`, `PROMPTS.md`, `STYLE.md`, `REVIEWS.md`, `CODE_OF_CONDUCT.md`.
`CHANGELOG.md` and `SECURITY.md` are absent — noted, not flagged (guardrail 4:
no evidence the project intends to ship either).

Alternative docs directories checked and absent: `doc/`, `documentation/`,
`wiki/`, `pages/`, `examples/`, `notebooks/`, `demos/`, top-level `tutorials/`.

CLI surface enumerated via `lrh --help`: 29 top-level subcommands.

All findings in this artifact were verified against `origin/main` at commit
`29334da9`. The pull request that adds this artifact is based on the earlier
commit `f0fdd85a`; the counts below were refreshed to `29334da9` after review
showed that `main` had moved twice during the review period, adding
`docs/reference/cli/check-id.md` and the top-level `lrh proposals` subcommand.
Every count here is a measurement of one commit, not a standing fact: a consumer
acting on N1, N5, or N6 should re-derive them at its own base rather than trust
these figures, which go stale on the next merge to `main`.

## Current documentation inventory

**Totals:** 90 Markdown files scanned — 82 under `docs/`, 8 top-level.

`docs/` breaks down as 70 content pages, 9 navigation READMEs, and 3
compatibility stubs.

| Section | Files | Content pages |
| --- | --- | --- |
| `docs/tutorials/` | 4 | 3 |
| `docs/how-to/` | 24 | 22 |
| `docs/reference/` | 31 | 28 |
| `docs/explanations/` | 11 | 10 |
| `docs/conversations/` | 8 | 7 |
| `docs/` root (README + 3 stubs) | 4 | 0 |

### Navigation and stubs

Section indexes: `docs/README.md`, plus `README.md` in `tutorials/`, `how-to/`,
`how-to/project-setup/`, `reference/`, `reference/cli/`, `reference/schemas/`,
`explanations/`, `conversations/`.

Compatibility stubs: `docs/release.md` → `how-to/run-a-release.md`;
`docs/project-setup/README.md` and `docs/project-setup/ci.md` →
`how-to/project-setup/`. All three are deliberate, consistent with the migration
guidance in `documentation-structure.md`, and are not a finding.

### `docs/tutorials/` — 3

`first-lrh-project.md`, `first-prompt-driven-change.md`, `work-item-readiness.md`

### `docs/how-to/` — 22

`audit-project-docs.md`, `back-up-and-restore-project-memory.md`,
`generate-a-snapshot.md`, `inspect-workspace-state.md`,
`keep-skills-up-to-date.md`, `lrh-console-local-dogfood.md`,
`manage-work-item-lifecycle.md`, `move-memories-between-projects.md`,
`organize-project-docs.md`, `register-a-project-with-meta.md`,
`run-a-release.md`, `scan-and-purge-secrets.md`, `survey-a-source-tree.md`,
`use-lrh-with-agent-assistants.md`, `use-request-templates.md`,
`use-the-developer-sandbox.md`, `validate-a-project.md`, and five
`project-setup/` playbooks (`ci.md`, `claude-code-permissions.md`,
`conda-environment.md`, `desktop-toolchain.md`, `pii.md`).

### `docs/reference/` — 28

CLI (21 pages): `agent-skills.md`, `chain-defaults.md`, `check-id.md`,
`conversation.md`, `dependency-map.md`, `doctor.md`, `memory.md`, `meta.md`,
`pii.md`, `pr-brief.md`, `request.md`, `secrets.md`, `serve.md`, `sessions.md`,
`skills.md`, `snapshot.md`, `steward.md`, `survey.md`, `validate.md`,
`vcs.md`, `work-items.md`.

Schemas (2): `agent-skills-config.md`, `steward-snapshot.md`.

Other (5): `desktop-server-protocol.md`, `docs-audit-artifact-convention.md`,
`documentation-structure.md`, `export-and-session-id-skills.md`,
`vcs-backend.md`.

### `docs/explanations/` — 10

`control-plane-model.md`, `docs-audit-workflow.md`, `evidence-backed-status.md`,
`precedence-model.md`, `prompt-driven-workflow.md`,
`repository-state-vs-runtime-state.md`, `secrets-hygiene-safety-model.md`,
`why-lrh.md`, `work-item-lifecycle-boundaries.md`,
`workspace-and-meta-model.md`

### `docs/conversations/` — 7

`antigravity_export.md`, `chatgpt_pdf_import.md`, `claude_export.md`,
`codex_export.md`, `conversation-capture-options.md`,
`promote-conversation-to-project-artifact.md`, `session_deep_links.md`

### Top-level — 8

`README.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `AGENTS.md`, `PROMPTS.md`,
`STYLE.md`, `REVIEWS.md`, `CODE_OF_CONDUCT.md`

## Current project and package layout

```text
.
├── docs/                       human-facing docs (audit scope)
│   ├── tutorials/  how-to/  reference/  explanations/  conversations/
│   ├── project-setup/          compatibility stubs
│   └── release.md              compatibility stub
├── project/                    LRH control plane (Meta)
│   ├── audits/  audits/docs/   this artifact
│   ├── work_items/  workstreams/  design/  executions/  memory/
├── src/lrh/                    package root
│   ├── skills/                 33 dirs = 32 skills + _shared/
│   ├── assist/templates/       request/context prompt templates
│   └── templates/project_bootstrap/   scaffolding payloads, not docs
├── .claude/ .agents/ .gemini/ .jules/   installed skill targets
└── AGENTS.md CLAUDE.md PROMPTS.md STYLE.md REVIEWS.md CONTRIBUTING.md README.md
```

READMEs under `src/lrh/templates/project_bootstrap/` are scaffolding payloads
shipped into bootstrapped repositories, not documentation of this repository;
they are excluded from the inventory.

**Skills corpus — 32 skills** (33 directories less `_shared/`, which the
installer excludes as `_`-prefixed).

Invocation tier, read mechanically from `SKILL.md` frontmatter. The partition is
**three-valued, not two** — this matters for any catalog that renders it:

- `disable-model-invocation: true` — 3: `lrh-antigravity-export`,
  `lrh-codex-export`, `lrh-codex-session` (all three are the deprecated stubs)
- `when_to_use:` present — 25, of which two also carry an explicit
  `disable-model-invocation: false` (`lrh-config-gates`, `lrh-config-skills`)
- **neither key present** — 4: `lrh-session-id`, `lrh-session-id-antigravity`,
  `lrh-session-id-claude`, `lrh-session-id-codex`

`argument-hint:` is present on every skill except `lrh-work-remains`.

**CLI surface — 29 top-level subcommands.** 19 have a top-level reference page.
`doctor.md` documents `lrh project doctor` and `check-id.md` documents the
nested `check-id` subcommands, so both are correctly placed but neither covers a
top-level command. Undocumented (10): `confirm-fixes`, `design`, `github`,
`match`, `project`, `prompt`, `proposals`, `search`, `version`, `workstreams`.

## Diátaxis classification

| Quadrant | Count | Basis |
| --- | --- | --- |
| Tutorial | 3 | all of `docs/tutorials/` |
| How-to | 28 | 22 in `docs/how-to/` + 6 of 7 in `docs/conversations/` |
| Reference | 28 | all of `docs/reference/` content pages |
| Explanation | 11 | 10 in `docs/explanations/` + `conversation-capture-options.md` |
| Mixed | 3 | `conversation-capture-options.md`, `README.md`, `CONTRIBUTING.md` |
| Meta | 18 | 9 READMEs, 3 stubs, 6 top-level files |

`conversation-capture-options.md` is counted once under Explanation (its dominant
quadrant) and also flagged Mixed. `README.md` and `CONTRIBUTING.md` are counted
only under Mixed.

### Classification notes

**Tutorials are genuine tutorials.** All three state prerequisites and reach a
concrete working outcome. No command-catalog or schema content has leaked in.
The section is small but clean.

**How-to guides are largely uniform.** 18 of the 22 content pages open with an
identical `## Purpose` heading, indicating a deliberate house template. Four do
not: `manage-work-item-lifecycle.md` (`## End-to-end command sketch`, with the
prose opening "Use this guide when…"), `lrh-console-local-dogfood.md`
(`## Build and install`), `project-setup/claude-code-permissions.md`
(`## Why this exists`), and `project-setup/desktop-toolchain.md`
(`## How it fits the normal workflow`). All four are stylistic outliers, not
misclassifications.

**Conversations is a how-to section under a non-Diataxis name.** Six of its seven
pages are goal-oriented recipes. `session_deep_links.md` is unambiguous: "Use
this guide when an execution record names the agent session…". `docs/README.md`
presents `conversations/` as a peer of the four quadrants; this is a documented
deliberate choice in `documentation-structure.md`, recorded for awareness, not
flagged as drift.

**Reference pages hold the reference voice.** CLI pages use a consistent
`## Command purpose` / invocation / behavior skeleton, present tense, describing
rather than teaching. `export-and-session-id-skills.md` follows the same voice
and is the direct format precedent for the catalog proposed below.

**Two reference pages carry an explanatory shell.**
`docs-audit-artifact-convention.md` opens with "Purpose" and two "Relationship
to…" sections that argue rather than describe before delivering the normative
contract; `documentation-structure.md` blends an authority-boundary discussion
with normative placement rules. Both are dominant-Reference and correctly
placed; neither warrants splitting at this size.

**`conversation-capture-options.md` is Mixed.** It carries
`## Current implementation status` and `## Authority boundary` (Explanation)
alongside procedural capture/export options (How-to). Dominant quadrant is
Explanation. Not urgent; noted for a future split if it grows.

**`README.md` and `CONTRIBUTING.md` are Mixed by nature** — the standard
README-does-everything pattern, spanning quickstart, common tasks, and
configuration facts. Not proposed for splitting: the root README is the
repository's front door and any split carries link-breakage risk
disproportionate to the benefit.

**Control-plane files are Meta.** Everything under `project/` is control-plane
state, not documentation, and is not forced into a quadrant. `CLAUDE.md`,
`AGENTS.md`, `PROMPTS.md`, and `REVIEWS.md` are agent/contributor instruction
surfaces and classify as Meta.

## Navigation findings

### N1 — 21 of 32 skills have no reference page (primary gap)

`docs/reference/export-and-session-id-skills.md` covers 11 skills properly: the
export family (`/lrh-export`, `-claude`, `-codex`, `-antigravity`), the
session-ID family (`/lrh-session-id`, `-claude`, `-codex`, `-antigravity`), and
the 3 deprecated stubs, with each one's wrapped command, invocation rule, archive
default, confirm gate, and pointer format.

The other 21 have no reference page at all:

```text
lrh-closeout        lrh-config-gates    lrh-config-skills   lrh-confirm-fixes
lrh-create-skill    lrh-design          lrh-doc-audit       lrh-doc-organize
lrh-doc-work        lrh-execute         lrh-implement       lrh-land
lrh-pr-explain      lrh-pr-triage       lrh-proposal        lrh-readiness
lrh-review-response lrh-self-review     lrh-work-item       lrh-work-remains
lrh-workstream
```

Of those, **7 are named nowhere in `docs/`**: `lrh-create-skill`,
`lrh-doc-audit`, `lrh-doc-organize`, `lrh-doc-work`, `lrh-pr-triage`,
`lrh-readiness`, `lrh-review-response`. The rest appear only
incidentally, as examples inside backend-setup or conversation-capture guides.
`lrh-workstream` was an eighth until `docs/reference/cli/check-id.md` landed on
`main` and named it in passing — an incidental mention, not a reference page, so
it moves out of this list without reducing the 21-skill gap above.

The three nearest pages do not close the gap:

- [`docs/reference/cli/skills.md`](../../../docs/reference/cli/skills.md)
  documents the `lrh skills` command — subcommands, target and scope selection,
  install options, status values. It documents the installer, not the installed.
- [`docs/how-to/use-lrh-with-agent-assistants.md`](../../../docs/how-to/use-lrh-with-agent-assistants.md)
  is 372 lines organized by backend — Claude Code, Codex App, Antigravity,
  ChatGPT Online, cloud sessions, extending to others. It covers installation and
  session patterns per backend and never enumerates or describes individual
  skills; its skill mentions are examples (`lrh-design` 8 times, `lrh-work-item`
  6, `lrh-land` 6).
- [`docs/how-to/keep-skills-up-to-date.md`](../../../docs/how-to/keep-skills-up-to-date.md)
  covers status, diffs, and force-updating installed skills. Also installer-side.

### N2 — `CLAUDE.md`'s index is the only global list, but it is NOT drifting

`CLAUDE.md`'s `## Skills` section lists 29 entries against 32 skills. The delta
is exactly:

```text
lrh-antigravity-export
lrh-codex-export
lrh-codex-session
```

These are precisely the 3 skills documented under `## Deprecated stubs` in
`export-and-session-id-skills.md` ("Do not select them for new work"). Omitting
them from an in-editor discovery index is a deliberate editorial choice.

This finding is recorded to **prevent** a false drift report. The problem with
`CLAUDE.md` as the project's skills documentation is venue and depth, not
synchronization: it gives a name and one line each, with no invocation tier, no
argument shape, and no "when to use", and it lives in an agent-instruction file
that a human browsing `docs/` will not find. `WS-SKILLS-DOC`'s exit criteria
("CLAUDE.md `## Skills` index updated for all three skills") confirm the index is
the established registration surface for new skills — which is exactly why it is
not, and was never intended to be, the reference catalog.

### N3 — `docs/README.md`'s how-to index has drifted

`docs/README.md` "Current how-to guides" omits 4 guides that
`docs/how-to/README.md` does list:

```text
back-up-and-restore-project-memory.md
lrh-console-local-dogfood.md
move-memories-between-projects.md
scan-and-purge-secrets.md
```

The five `project-setup/` playbooks are *not* part of this finding: they are
correctly reached through `how-to/project-setup/README.md`, which links all five
and is itself linked from `docs/README.md`.

### N4 — `docs/how-to/README.md` omits `use-lrh-with-agent-assistants.md`

The reverse of N3. The guide is listed in `docs/README.md` but absent from its own
section index, so a reader entering through `how-to/README.md` cannot find it.

### N5 — `docs/README.md`'s CLI index lists 9 of 21 pages

It lists `conversation`, `memory`, `meta`, `request`, `serve`, `snapshot`,
`survey`, `validate`, `work-items`. Missing (12): `agent-skills`,
`chain-defaults`, `check-id`, `dependency-map`, `doctor`, `pii`, `pr-brief`,
`secrets`, `sessions`, `skills`, `steward`, `vcs`. By contrast
`docs/reference/cli/README.md` indexes all 21
exactly — verified by set comparison against the directory. The landing page, not
the subsection index, is what has fallen behind.

### N6 — Ten CLI subcommands have no reference page

`confirm-fixes`, `design`, `github`, `match`, `project`, `prompt`, `proposals`,
`search`, `version`, `workstreams`.

`docs/README.md` honestly acknowledges three — "Prompt workflow commands
(`lrh prompt`, `lrh match`, `lrh search`) are currently documented in
[Prompt workflow] and [PROMPTS.md]" — which is a pointer, not a gap. `version` is
trivial. The substantive gaps are **`project`, `workstreams`, `design`,
`proposals`, `github`, `confirm-fixes`**. `lrh project` is the bootstrap entry
point (and already has a page for its nested `doctor` subcommand but none for
itself), and `workstreams` / `design` / `proposals` maintain artifact types that
`docs/explanations/` discusses conceptually with no command-level counterpart.
`proposals` is the newest of these, added to `main` during this artifact's own
review period, which is why a consumer must re-derive this list rather than
treat it as fixed.

### N7 — `agent-skills-config.md` is listed as a peer of its own section index

[`docs/reference/README.md:27`](../../../docs/reference/README.md) links
`schemas/agent-skills-config.md` from the top-level "Reference subsections" list,
one line below the `schemas/README.md` link, rather than beneath it. Cosmetic;
both entry paths now agree on content, so this is a nit, not a defect.

## Accuracy findings

### A1 — no accuracy defects found in page content

Section READMEs' "what belongs here / what does not" rules were checked against
their directories' actual contents, and each section's contents match its stated
scope. `docs/reference/schemas/README.md` — flagged as stale in an earlier draft
of this audit — is **current**: its "Currently relevant docs" section correctly
lists both `agent-skills-config.md` and `steward-snapshot.md`.
`docs/reference/cli/README.md`'s index was verified to match its directory
exactly. CLI pages were spot-checked against `lrh --help`; no drift found.

### A2 — `doctor.md` is correctly placed, not misfiled

`docs/reference/cli/doctor.md` documents `lrh project doctor`. There is no
top-level `lrh doctor` command (`lrh doctor` exits with `invalid choice`). The
page's own title and first line scope it correctly to the nested command, so this
is accurate reference content, not a page for a nonexistent command. Recorded
because the filename invites the opposite conclusion.

### A3 — prior audit's gap is closed

`AUDIT-DOCS-2026-08-21` found `lrh memory` (10 subcommands) and `lrh sessions`
entirely absent from `docs/`. Both now have reference pages
(`docs/reference/cli/memory.md`, `docs/reference/cli/sessions.md`). No stale
claim remains in that artifact's own text; it is correctly still
`status: proposed` as a historical record.

## Stale or ambiguous links

**Zero broken internal links.**

All 90 Markdown files were scanned. Every `[text](path)` target was extracted,
`http://` / `https://` / `mailto:` and pure `#fragment` targets were skipped,
`#section` suffixes were stripped, and each remaining path was resolved relative
to the containing file's directory:

```text
files=90 link_targets_checked=372 broken=0
```

The three compatibility stubs resolve to their canonical targets. Deep relative
traversals such as `../../../project/` from `docs/reference/schemas/README.md`
resolve correctly.

No ambiguous links were identified. No inline link fixes are proposed by this
audit.

## Project-control-plane vs human-docs boundary

The boundary is explicitly stated and respected.

`docs/README.md` states it up front: the authoritative control plane remains in
`../project/`, and documentation "should teach, explain, and guide."
`documentation-structure.md` restates it normatively under "Authority boundary,"
and all five quadrant-section READMEs (`tutorials/`, `how-to/`, `reference/`,
`explanations/`, `conversations/`) carry a "what does not belong here" bullet
excluding duplicated control-plane state — four of the five link `../../project/`
explicitly, while `explanations/README.md` phrases it as "Duplicated
project-control records, evidence, or active status" without naming the path.
The rule is not universal across every README. Seven of the ten READMEs under
`docs/` carry the bullet; three do not — the two section indexes
`docs/README.md` and `docs/how-to/project-setup/README.md`, plus the
compatibility stub `docs/project-setup/README.md`, which carries no placement
rules at all by design. The boundary is therefore stated at the quadrant level
rather than in every index.

Observed compliance: `docs/explanations/` pages discuss control-plane *concepts*
(precedence, evidence-backed status, work-item lifecycle boundaries) without
copying live work-item, status, or evidence content. No page under `docs/`
reproduces a work item, workstream, or execution record.

One boundary observation bears directly on the primary gap:
`src/lrh/skills/*/SKILL.md` is neither control plane nor human docs — it is
**source**. The skills are shipped code and their frontmatter is a stable
contract (`name`, `description`, `when_to_use` / `disable-model-invocation`,
`argument-hint`). That places a skills catalog in `docs/reference/`, on the same
footing as `docs/reference/cli/*.md`, which documents the shipped CLI surface.
The precedent already exists in this repository:
`export-and-session-id-skills.md` was the deliberate reference-page deliverable
of `WI-EXPORT-SESSION-ID-DOCS`, whose acceptance criteria required "a reference
page covers every skill in both families." Describing skills in `docs/` creates
no second source of truth for control-plane state.

This artifact lives under `project/audits/docs/` — control plane — and is
correctly not part of `docs/`.

## Recommended target documentation structure

No restructuring is recommended. The five-section layout is sound, placement
rules are documented and followed, and the link graph is intact.

Recommended target state is the current structure **plus** these additive pages
and index repairs:

```text
docs/
  README.md                              (+4 how-to links, +12 CLI links, +catalog)
  tutorials/                             unchanged
  how-to/
    README.md                            (+ use-lrh-with-agent-assistants link)
    use-lrh-with-agent-assistants.md     (+ catalog cross-link)
    keep-skills-up-to-date.md            (+ catalog cross-link)
  reference/
    README.md                            (+ skills.md; nest agent-skills-config)
    skills.md                            <- NEW: complete catalog (phase 1)
    export-and-session-id-skills.md      unchanged; catalog links into it
    cli/
      project.md  workstreams.md  design.md  proposals.md
      github.md  confirm-fixes.md
                                         <- NEW (phase 3)
  explanations/                          unchanged
  conversations/                         unchanged
```

Reader need served by `docs/reference/skills.md`: a practitioner who already
knows LRH uses skills and needs to look up *which* one, *what it does*, and
*whether an agent may invoke it unprompted* — a lookup, not a lesson. That is
squarely Reference. The complementary Tutorial-quadrant need (a newcomer learning
to invoke a skill, work a confirm gate, and run a chain such as `/lrh-land`) is
separately under design and is **not** re-proposed here.

## Recommended phased PRs

### Phase 1 — Skills reference catalog (first PR; scoped in detail below)

Add `docs/reference/skills.md`; add three navigation links. Additive only.
Closes N1. Independent of every other phase.

### Phase 2 — Navigation index repairs

Three edits, no new pages:

1. `docs/README.md` — add the 4 missing how-to guides (N3).
2. `docs/how-to/README.md` — add `use-lrh-with-agent-assistants.md` (N4).
3. `docs/README.md` — add the 12 missing CLI reference links, or replace the
   hand-maintained list with a pointer to `reference/cli/README.md`, which is
   already complete and has stayed complete (N5).

Optionally fold in N7 (nest the `agent-skills-config.md` link under
`schemas/README.md`).

Replacing the list rather than extending it is the better fix: `docs/README.md`
duplicates two indexes that their own section READMEs already maintain
accurately, and that duplication is the mechanism of N3 and N5.

### Phase 3 — CLI reference coverage

Add pages for the six substantive gaps: `project`, `workstreams`, `design`,
`proposals`, `github`, `confirm-fixes` (N6). One page per PR or a small batch, following the
established `## Command purpose` skeleton. Leave `prompt` / `match` / `search` to
the existing `PROMPTS.md` pointer unless a separate decision moves them. Skip
`version`.

### Phase 4 — Optional Mixed-content split

Split `conversation-capture-options.md` into an Explanation page and a How-to
page if it grows further. Low priority; coherent at current size. The root
`README.md` is deliberately excluded.

Phases 1–3 are independent and may run in any order or in parallel.

## Proposed first PR scope

**Create `docs/reference/skills.md` — a complete, hand-maintained catalog of all
32 skills, seeded from `src/lrh/skills/*/SKILL.md` frontmatter.**

Additive only. No file moves, no deletions, no restructuring.

### 1. New file: `docs/reference/skills.md`

A Reference-quadrant register in the established `docs/reference/cli/*.md` and
`export-and-session-id-skills.md` voice — dense, present-tense, describes rather
than teaches, scannable rather than read linearly. Open with a short scope
paragraph, then one row per skill, alphabetical, with these columns:

| Column | Source | Notes |
| --- | --- | --- |
| Skill | directory name | rendered as `/lrh-name`, the invocation form |
| Purpose | `description:` | condensed to one line; do not paste the full block |
| When to use | `when_to_use:` | condensed; see item 2 for skills that have none |
| Invocation tier | frontmatter key | mechanical, not editorial — see item 2 |
| Argument | `argument-hint:` | verbatim; `lrh-work-remains` has none, render `—` |

Exclude `_shared/`: the installer skips `_`-prefixed directories, so it is not a
skill.

### 2. Invocation tier is sourced from frontmatter and is three-valued

The tier column must be derived from which frontmatter key each skill carries,
and the page must say so, so a reader knows it is a mechanical fact. A two-tier
"explicit vs model-invocable" table **would be wrong** — 4 skills have neither
key and would be silently misfiled:

- `disable-model-invocation: true` — 3: `lrh-antigravity-export`,
  `lrh-codex-export`, `lrh-codex-session`. All three are deprecated stubs; mark
  them as such and point to their replacements, matching
  `export-and-session-id-skills.md`.
- `when_to_use:` present — 25. Note that `lrh-config-gates` and
  `lrh-config-skills` additionally state `disable-model-invocation: false`
  explicitly.
- **Neither key** — 4: `lrh-session-id`, `lrh-session-id-antigravity`,
  `lrh-session-id-claude`, `lrh-session-id-codex`. Render this bucket honestly
  (frontmatter sets no invocation constraint) rather than inferring a tier.

### 3. Do not duplicate prior art

For the 11 export and session-ID skills, give the one-line catalog row and link
to [`export-and-session-id-skills.md`](../../../docs/reference/export-and-session-id-skills.md)
for depth. That page is the authoritative per-family reference, delivered by
resolved `WI-EXPORT-SESSION-ID-DOCS`, and must not be superseded or copied.

### 4. Scope-boundary block near the top

Route readers who land here for the wrong reason:

- this page — what each skill **is**
- [`use-lrh-with-agent-assistants.md`](../../../docs/how-to/use-lrh-with-agent-assistants.md) — **installing** skills per backend
- [`keep-skills-up-to-date.md`](../../../docs/how-to/keep-skills-up-to-date.md) — **updating** installed skills
- [`cli/skills.md`](../../../docs/reference/cli/skills.md) — the **`lrh skills` command**

### 5. Source-of-truth note

State that `src/lrh/skills/*/SKILL.md` frontmatter is canonical and this page is
a maintained projection of it. Hand-maintained for v1; generation deferred (see
Risks and cautions).

### 6. Navigation edits — three lines, no restructuring

- `docs/reference/README.md` — add `skills.md` to "Reference subsections"
- `docs/README.md` — add the catalog to the reference listing
- `docs/how-to/use-lrh-with-agent-assistants.md` "Related Documentation" — add it

### 7. Explicitly out of scope for this PR

- All navigation index repairs (phase 2)
- CLI reference coverage (phase 3)
- Any tutorial-quadrant skills content — separately under design
- Any generator or CI drift check (see Risks and cautions)
- Any change to `CLAUDE.md` — its index is correct as-is per N2

## Risks and cautions

**R1 — The catalog will drift.** A hand-maintained page listing 32 skills has no
forcing function, and the corpus changes often. Two mitigations, neither in the
phase-1 scope:

- *Generator:* render `docs/reference/skills.md` from `SKILL.md` frontmatter.
  Highest durability, largest scope.
- *CI drift check:* a test asserting the catalog's skill-name set matches
  `src/lrh/skills/lrh-*/` minus `_`-prefixed directories. Far cheaper, and
  catches the only class of defect that actually matters here.

**Recommendation:** ship phase 1 hand-maintained, and file a follow-up work item
for the CI drift check before considering a generator. Do not let the generator
question block the catalog. Note that the drift check must encode the deliberate
deprecated-stub policy, or it will reproduce the false-positive this audit
explicitly rejects in N2.

**R2 — Condensing `description:` risks dropping normative content.** Several
descriptions carry real constraints (`lrh-work-remains` "strictly read-only";
`lrh-confirm-fixes` verifies "against the current HEAD diff, never against the
execution record's claims"; `lrh-pr-triage` and `lrh-pr-explain` are
report-only). Where a description carries a safety property, keep the property
and cut the narrative instead.

**R3 — Tier labels are a new coinage.** The three buckets above are described by
their frontmatter keys in this artifact deliberately. If the implementing PR
introduces friendlier labels, it must keep the underlying key visible so the
mapping stays checkable.

**R4 — Artifact path diverges from the stated convention.** This artifact is at
`project/audits/docs/docs-audit-2026-12-13.md`, per the `/lrh-doc-audit` skill.
[`docs/reference/docs-audit-artifact-convention.md`](../../../docs/reference/docs-audit-artifact-convention.md)
specifies `<control-root>/audits/YYYY-MM-DD-docs-audit.md`, and seven of the ten
older audits directly under `project/audits/` use that flat, date-first pattern.
The remaining three (`chatgpt_pdf_dataset_conversion_audit.md`,
`coverage_survey_audit.md`, `planning_tree_implementation_audit.md`) follow
neither that pattern nor the skill's, which is itself relevant to settling the
conflict. The
sibling `docs-audit-2026-08-21.md` follows the skill, not the convention, so the
skill's pattern now has precedent in this directory. The two still disagree;
reconciling them is out of scope here but should be settled before the next
audit so `/lrh-doc-organize` knows where to look.

**R5 — No stale-link risk from phase 1.** The PR adds one file and three link
lines. Existing links are unaffected. Re-run the link scan anyway.

**R6 — Adjacent tutorial work.** Tutorial-quadrant content for skills is under
design in a parallel session. Phase 1 is Reference-quadrant and additive; the two
should cross-link once both land, but neither blocks the other. Avoid letting
catalog prose drift into teaching — that content belongs in the tutorial.

**R7 — This audit corrected three findings from its own earlier draft.** An
earlier pass, run against an older worktree, reported `CLAUDE.md` index drift, a
stale `schemas/README.md` sentence, and a five-skill
`disable-model-invocation` tier. All three were re-verified against the current
tree and **none hold**. Any follow-up that cites "the docs audit" should cite
this artifact by `id`, not a recollection of the earlier pass.

## Validation commands for follow-up PRs

```bash
lrh validate
```

```bash
python3 - <<'PY'
import os, re
pat = re.compile(r'\[([^\]]*)\]\(([^)]+)\)')
files = [os.path.join(d, f) for d, _, fs in os.walk('docs') for f in fs if f.endswith('.md')]
files += [f for f in ['README.md','CONTRIBUTING.md','CLAUDE.md','AGENTS.md',
                      'PROMPTS.md','STYLE.md','REVIEWS.md','CODE_OF_CONDUCT.md']
          if os.path.exists(f)]
bad, total = [], 0
for p in sorted(files):
    for i, line in enumerate(open(p, encoding='utf-8'), 1):
        for _, t in pat.findall(line):
            t = t.strip().split(' ')[0]
            if t.startswith(('http://', 'https://', 'mailto:', '#')):
                continue
            t = t.split('#')[0]
            if not t:
                continue
            total += 1
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), t))):
                bad.append(f'{p}:{i} -> {t}')
print(f'files={len(files)} link_targets_checked={total} broken={len(bad)}')
print('\n'.join(bad) if bad else 'NO BROKEN LINKS')
PY
```

```bash
diff <(ls -d src/lrh/skills/*/ | xargs -n1 basename | grep -v '^_' | sort) <(grep -oE '^\| `/(lrh-[a-z-]+)`' docs/reference/skills.md | grep -oE 'lrh-[a-z-]+' | sort)
```

```bash
scripts/test
```

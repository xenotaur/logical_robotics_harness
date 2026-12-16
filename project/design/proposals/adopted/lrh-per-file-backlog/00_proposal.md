---
id: PROP-LRH-PER-FILE-BACKLOG
type: design_proposal
title: "Per-File Backlog Entries — One Markdown File per Entry with Minimal Frontmatter"
status: adopted
created_on: 2026-11-12
updated_on: 2026-12-16
implementation_status: not_started
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - project/design/backlog.md
  - project/design/proposals/adopted/lrh-memory-command/00_proposal.md
  - project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md
  - project/design/proposals/adopted/lrh-skills-target-aware-install/backlog.md
  - project/memory/decision_log.md
  - src/lrh/skills/_shared/prior-art-check.md
---

# Per-File Backlog Entries — One Markdown File per Entry with Minimal Frontmatter

## Summary

Replace hand-maintained single-file backlogs (`project/design/backlog.md` and
its equivalents) with one Markdown file per backlog entry under
`project/backlog/{open,closed}/`, each carrying a small YAML frontmatter
block (slug `id`, `title`, `status`, `noted`, and a few optional fields) and a
free-prose body. LRH validates only the frontmatter and provides read-only
`lrh backlog list|search` views first; write-side commands follow once a
skill needs to write entries automatically. The format is designed so every
existing backlog in the LRH project family — LRH, Taurworks, LCATS, prosoc,
Taurcode, and ReplicationVector — can be hand-migrated to it.

## Background / Motivation

Backlogs across the LRH project family are hand-edited Markdown files in at
least three different shapes, with no shared, format-independent way for
tooling to add, update, close, or dedupe entries (LRH figures as of
2026-12-15; the others as of 2026-12-04):

- **LRH** `project/design/backlog.md` — 2,652 lines, 50 `## ` entries, zero
  table rows, fields `**Noted:**` (49×) / `**Status:**` (44×) /
  `**Related:**` (41×) / `**Idea:**` (39×) separated by `---` (first entry:
  `project/design/backlog.md:10-47`). `**Status:**` is free prose ("Not yet
  a…", "Tracked as…", "Resolved — 2026-07-30…"), so open entries cannot be
  listed mechanically. 98 commits have touched it; one required a merge
  resolution (`ce231039`, "resolve backlog.md conflict").
- **Taurworks** `project/design/backlog.md` — 2 entries, a verbatim copy of
  LRH's template, both derived by hand from an audit's follow-up
  recommendations (`project/audits/side_effects.md` #1 and #7).
- **Taurcode** and **ReplicationVector** `project/design/backlog.md` — one
  entry each in LRH's heading template (47 and 24 lines, as of 2026-12-15).
- **LCATS** `lcats/project/design/backlog.md` — 1,299 lines, about 30
  entries: 27 `### ` entries grouped under source-named `## ` sections, plus
  3 standalone `## ` entries (`:354`, `:845`, `:881`), with status and
  P0–P3 priority encoded in the heading suffix (LCATS `backlog.md:16-23`,
  `:178`). The same incident is recorded twice as separate entries
  (`:178` and `:845`, both the 2026-08-07 `*-0051` WI-numbering collision) —
  a dedupe failure. The header says promoted items are removed
  (`:7-9`), but resolved entries are retained in practice (`:40`, `:88`,
  `:262`, `:502`, struck through at `:704`, `:731`).
- **prosoc** `project/design/backlog.md` — 262 lines whose main content is
  four Markdown tables of one-line items (§§ at `:9`, `:82`, `:123`,
  `:159`). Its `## Tooling` note (`:185-199`) records that prosoc
  `WI-CARD-AUDIT-BACKLOG-SYNC` (prosoc PR #148, merged 2026-11-13) made the
  card-audit skills append rows to those tables, deduped against existing
  rows. This shows automated appends can work inside a table-shaped backlog,
  but the helper is project-local and format-specific, and every append
  still edits one shared file.

The common difficulty is that adding, updating, closing, or deduping an entry
means a precise range edit inside a large shared file: the edit must not
spill into neighbouring prose, a re-run must not duplicate an existing entry,
and concurrent branches that each append an entry conflict. Audit-producing
skills (`/lrh-doc-audit`, prosoc's card audits, ad-hoc audits under
`project/audits/`) generate exactly the kind of findings that should be
collated into a backlog, so the pressure to write entries by tool will grow.

A session assessment (2026-11-11) compared five candidate formats and found
that per-file entries are the only option that removes the precision-edit and
append-conflict problems by construction, and that they match patterns LRH
already uses: per-file work items (over 300 files bucketed by lifecycle under
`project/work_items/`), per-file decisions (`project/memory/decisions/`,
coexisting with the single-file `project/memory/decision_log.md`), and the
validated-writer approach of `PROP-LRH-MEMORY-COMMAND`.

## Prior Art Check

### Duplication search
- In-repo: No existing backlog tooling found (`src/lrh/` has no backlog
  module; `lrh search` covers only `executions`). Related precedents:
  `project/work_items/` lifecycle buckets and `lrh work-items organize`;
  `project/memory/decisions/`; `PROP-LRH-MEMORY-COMMAND`
  (`lrh memory write|list|search|validate`); the frontmatter reader
  `read_frontmatter_and_body` (`src/lrh/prompt_workflow_memory.py:187`).
  Two proposal-local backlogs exist
  (`project/design/proposals/adopted/lrh-skills-target-aware-install/backlog.md`,
  `type: design_backlog`; and
  `project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md`,
  a pointer kept deliberately thin because planning skills only search the
  canonical backlog).
- Sibling repos: prosoc `WI-CARD-AUDIT-BACKLOG-SYNC` (project-local
  table-append helper with row dedupe, merged in prosoc PR #148 on
  2026-11-13); LCATS and Taurworks have no backlog tooling.
- External libraries: Considered Backlog.md (`MrLesk/Backlog.md`, an npm CLI
  that stores each task as a Markdown file with YAML frontmatter). Not
  adopted: it models executable tasks (acceptance criteria, kanban status,
  assignees) rather than deferred ideas, uses sequential `TASK-N` IDs that
  required cross-branch ID tracking to avoid collisions, and would add a
  Node toolchain dependency. Its one-file-per-entry layout is borrowed.
- Recommendation: Proceed.

### Demand search
- Work items: None found.
- Proposals: None found.
- Backlog: No matching LRH entry. Related: prosoc `backlog.md` § "Tooling"
  (`:185-199`) records automatic backlog appends as implemented; LRH §
  "Programmatic
  planning-state transitions" requests lifecycle commands for other
  planning artifacts (adjacent, not satisfied by this proposal).
- Recommendation: Retarget prosoc's `WI-CARD-AUDIT-BACKLOG-SYNC` helper to
  this format during prosoc's migration.

## Design Decisions

### Decision 1: Storage model

Options considered:
- **Single file, strict heading entries** (LRH's current template with an
  enumerated status and explicit slug). Cheapest migration for LRH and
  Taurworks, but concurrent appends still conflict, and deduping or updating
  still requires parsing and range-editing a large file.
- **Single file with a metadata block per entry** (fenced YAML or HTML
  comments). Inherits both the conflict problem and visual noise.
- **One file per entry** with YAML frontmatter and a Markdown body.
- **Structured data file** (YAML or JSONL) rendered to Markdown. Easy to
  edit by machine, but LRH entries are 20–100 lines of cited prose, which is
  impractical inside YAML or JSON strings, and it conflicts with the lesson
  that "the project schema needs to be readable without the harness"
  (`project/memory/lessons_learned.md:3`).
- **GitHub Issues.** Built-in dedupe and status, but takes the backlog out of
  version control and makes prior-art checks depend on the network.

**Chosen: one file per entry.** Writes are scoped to a single file, dedupe is
an existence check on the ID, new entries never conflict because they are new
files, and the layout matches LRH's existing per-file planning artifacts.

### Decision 2: Location and lifecycle buckets

A survey of the nine LRH-family repositories with local checkouts (as of
2026-12-15) found six with backlogs, all at `project/design/backlog.md`
(LCATS under `lcats/`) and all titled "Design Backlog", inherited from LRH's
template. LRH also has two proposal-local `backlog.md` files, and LCATS keeps
a second, non-design register under `lcats/project/development/`. None uses
`project/backlog/`.

Options considered:
- `project/design/backlog/` — keeps the familiar "design backlog" name.
- `project/backlog/` — a peer of `project/work_items/`.
- A status field only, with no directory buckets.

**Chosen: `project/backlog/open/` and `project/backlog/closed/`.** Backlog
content is not mostly design: by a rough reading of LRH's 50 entry headings,
about 19 are defects or stale documentation and about 7 are operations or
dogfood notes, every prosoc entry is a card-content audit finding, and LCATS
already files one register outside `design/`. `project/design/backlog/`
would also sit beside the legacy `project/design/backlog.md`, so an agent
writing to "the backlog" by habit would land one character away from the
real location, and stray writes would be harder to detect (Decision 7).
Entries with `status: open` or `deferred` live in `open/`; all other
statuses live in `closed/`. A plain `ls project/backlog/open/` lists every
live entry without any tooling, mirroring work-item buckets. Closed entries
are retained rather than deleted, which resolves LCATS's remove-versus-retain
drift in favour of the observed practice in both LCATS and LRH; a future
release structure can cull them by `closed` date.

### Decision 3: Identity

Options considered:
- Sequential numbers (`BL-0001`).
- Slugs.

**Chosen: lowercase-kebab slugs, equal to the filename stem and never
renumbered.** Sequential numbering computed as "global max + 1" has already
collided across concurrent sessions in LCATS (`backlog.md:178`), and
Backlog.md needed cross-branch ID tracking for the same reason. LRH work
items already use slug IDs. A slug contains at least one letter, so every
entry can be referenced from `related:` (Decision 4 reads a digits-only
value as unrecognized), and should not be 7 to 40 hexadecimal characters
with no hyphen (`deadbeef`), which `related:` would read as a commit.

### Decision 4: Frontmatter schema

**Chosen: four required fields and eight optional ones; no required body
sections.**

```yaml
---
id: lrh-memory-command            # required; slug; equals filename stem
title: "lrh memory command for well-formed cross-agent writes"   # required
status: open                      # required; open | deferred | promoted | resolved | dropped
noted: 2026-08-17                 # required; ISO date first recorded
source: "rescue_claude_sessions memory audit"   # optional; session, PR, audit, or WI
priority: P2                      # optional; P0-P3 (LCATS convention)
kind: idea                        # optional; grouping, e.g. missing-forward-ref
subject: null                     # optional; what the entry is about
revisit_when: []                  # optional; trigger conditions (required when deferred)
promoted_to: null                 # optional; WI/WS/PROP ID when status is promoted
closed: null                      # optional; ISO date the entry left open/
related: []                       # optional; quoted references (see below)
---

Free prose: what was noticed, why it was deferred, the first concrete step.
```

The field set is drawn from the union of what the existing backlogs
already record, plus `revisit_when` (written as prose "Revisit if…" in LRH and
Taurworks) and `promoted_to` (which makes promotion explicit). The schema is
deliberately small so a backlog entry does not become a lightweight work item:
there are no owners, dependencies, acceptance criteria, or required sections.
An optional field set to `null`, an empty string, or an empty list counts as
absent, so the example's `subject: null`, `promoted_to: null`, and
`closed: null` are valid.

`deferred` marks an entry someone triaged and chose to wait on, as distinct
from an `open` entry nobody has assessed yet. Deferral is already common but
unmarked: about 15 of LRH's 50 entries say "deferred", "not yet warranted", or
"revisit" in their heading or status, and 5 LCATS headings say "decision
need". A `deferred` entry must name its trigger in `revisit_when`, so a
deferral cannot silently become "never"; it stays in `open/` because it is
still live, and `lrh backlog list` hides it by default (Decision 6).
`closed` records when an entry left `open/`, so entries closed since a given
release can be selected without walking git history. It is optional in the
schema so a hand-written entry can be moved before the date is known, but
`lrh validate` warns when an entry in `closed/` lacks it (Decision 7), and
migration fills it for every closed entry (Decision 9).

Each `related:` item is one bare reference; any note about it belongs in the
entry's body. Today's `**Related:**` fields mix the two: of 189 values in
LRH's `project/design/backlog.md` (as of 2026-12-14), 81 are annotated prose
(for example `` `src/lrh/skills/lrh-land/SKILL.md` (Step 4/Step 5) ``) and
many PR references carry notes ("harness PR #441 (round 6, Codex)", `:241`),
so no ordering of shapes can classify them as written.

Items are written as quoted YAML strings (`- "PR #441"`). Unquoted, YAML
reads ` #` as the start of a comment, so `- PR #441` loads as `PR` and
`[PR #441, src/a.py]` fails to parse; an all-digit commit loads as a number
(`0123456` as the octal integer 42798). `lrh validate` warns on any item
that is not a string, and the truncated `PR` is itself unrecognized, so an
unquoted pull request is flagged either way.

An item is bare when it contains no `;` and no whitespace, apart from the
single space in `PR #<n>`. That one check rejects both an annotation
(`a/b.py (Step 4)`) and several references joined into one item
(`a.py; b.py`); neither is classified further. A bare item is then read by
shape, first match wins, and each shape must match the whole item, not a
prefix of it. In the patterns below, `<kebab>` is `[a-z0-9]+(-[a-z0-9]+)*`,
`<seg>` is `\.?[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*` (one path segment: an
optional leading dot, as in `.github`, then dot-separated words, so `.`,
`..`, and a trailing `.` are excluded), and `<n>` is one or more digits:

1. **URL** — `[a-z][a-z0-9+.-]*://` followed by at least one character
   (`https://...`).
2. **Slash command** — `/<kebab>`, or `/<kebab>:<kebab>` for a
   plugin-namespaced command, for example `/lrh-work-remains` or
   `/lrh:lrh-land`. A one-segment absolute path such as `/tmp` has the same
   form and is read as a slash command; absolute paths are not valid
   references, and longer ones are unrecognized.
3. **Pull request** — exactly `PR #<n>` for this repository, or
   `<seg>/<seg>#<n>` (`<owner>/<repo>#<n>`) for another.
4. **Repository path** — `./<seg>(/<seg>)*` or `<seg>(/<seg>)+`,
   optionally followed by `/` for a directory or by `:<line>` or
   `:<start>-<end>` for a file. Paths are repo-relative, so a path never
   starts with `/`; a root-level name always carries the `./` prefix
   (`./README.md`, `./docs/`), and a deeper path may carry it
   (`./src/lrh/cli/main.py`). A path in another repository cannot be told
   apart from one in this repository, so it is written as a URL instead
   (Decision 9). A `#anchor` is
   not part of the shape: heading anchors drift the same way heading text
   does (Decision 9), so a section is named in the body instead. A path
   containing whitespace or a character outside `<seg>` cannot be
   referenced.
5. **LRH artifact ID** — `[A-Z][A-Z0-9]*(-[A-Z0-9]+)+`: two or more
   uppercase segments joined by hyphens, digits allowed, such as `WI-...`,
   `WS-...`, `PROP-...`, `DEC-...`, `FOCUS-...`, `ROADMAP-...`, `EV-0001`, or
   `D-002`. A single segment (`LICENSE`) is not an artifact ID.
6. **Commit** — 7 to 40 lowercase hexadecimal characters, for example
   `ce231039`. Only a one-word, all-hex entry ID of that length (such as
   `deadbeef`) could be mistaken for a commit; Decision 3 slugs should avoid
   that form.
7. **Backlog entry ID** — `<kebab>` containing at least one letter
   (Decision 3). A single word such as `docs` is read as an entry ID, which
   is why root-level paths need the `./` prefix; a digits-only value such as
   `441` is unrecognized.
8. **Unrecognized** — any item that is not bare or matches no shape above;
   kept, but `lrh validate` warns (Decision 7).

Because every shape is whole-value, a value wrapped in backticks, a
comma-joined value (`a.py,b.py`), and a value with a trailing comma are all
unrecognized.

`lrh validate` checks only the shape, not that a reference resolves.

### Decision 5: One-line items (prosoc's tables)

Options considered:
- Keep tables inside a single entry file (reintroduces range edits).
- One file per table row.

**Chosen: one file per row, frontmatter-only bodies allowed.** A prosoc row
becomes, for example, `kind: missing-forward-ref`, `subject:
environment.dense_crowd`. Among entries whose `status` is `open` or
`deferred` (an audit re-raising a deferred finding is still a duplicate),
`(kind, subject)` is unique when both are set, which gives
prosoc's audit skills the dedupe key they need. `lrh backlog list --kind
missing-forward-ref --format table` regenerates today's table as a view.

### Decision 6: Views and indexing

Options considered:
- A committed, generated `INDEX.md`, regenerated on every change.
- A committed index generated only on `main` at closeout.
- An index rendered in CI and published, never committed.
- On-demand views only.

**Chosen: on-demand views; no committed index.** A committed index changes
on every add, close, or retitle, on every branch that makes one. Entries
sorted by ID merge cleanly unless two new IDs sort next to each other, but
any summary line (counts by status) conflicts on every pair of concurrent
changes, and an append-at-end index conflicts always. LRH already pays this
cost for `project/sessions/index.jsonl`: closeouts pushed by concurrent
sessions conflicted on it repeatedly, and the fix each time was to take
`main`'s copy and regenerate rather than merge. A committed index also goes
stale silently unless `lrh validate` enforces freshness, and enforcing it
makes every entry edit touch the index, reintroducing the per-edit conflicts
the per-file layout removes. What a committed index would buy, a listing
readable on GitHub or by agents without a current `lrh`, is partly covered by
the `open/` filenames. If that need proves real, prefer generating on `main`
at closeout only, with a regenerate-don't-merge conflict policy and a
staleness warning rather than an error; avoid a `merge=union` attribute,
which duplicates lines on updates and removals.

`lrh backlog list` (filters: `--status`, `--kind`, `--priority`, `--all`;
formats: text, table, JSON) selects by the `status` field, not by bucket: by
default it shows entries with `status: open` and hides `deferred` and closed
statuses unless asked, so a file left in the wrong bucket (a warning under
Decision 7) is still listed by what it says it is. `lrh backlog search`
(deterministic substring search over frontmatter and body, matching
`lrh memory search`) also searches legacy backlog files: the Decision 7
candidate files that fail the stub test, including exempt ones, labelling
those matches `legacy`. When `project/backlog/` does not exist yet, it
searches legacy files only. A repository mid-migration therefore loses
nothing; the prior-art check does the same.

### Decision 7: Validation

**Chosen: `lrh validate` checks backlog frontmatter only, and only when
`project/backlog/` exists.** Each check is either an error or a warning.

Errors (the entry is malformed or breaks a uniqueness rule):
- `id` present, lowercase-kebab with at least one letter (Decision 3), and
  equal to the filename stem;
- `id` unique across both `open/` and `closed/`, so an entry's identity
  stays unambiguous when it moves between buckets;
- `title` present and non-empty;
- `status` in the enumerated set;
- `noted` parses as a date;
- `promoted_to` set when `status` is `promoted`;
- `revisit_when` non-empty when `status` is `deferred`;
- `closed`, when set, parses as a date;
- `(kind, subject)` unique among entries whose `status` is `open` or
  `deferred`, when both are set (the dedupe key, Decision 5).

Warnings (the entry is usable but something is likely wrong):
- `status`/bucket disagreement, as for proposals;
- an entry in `closed/` without `closed` set;
- `priority`, when set, not one of `P0`, `P1`, `P2`, `P3`, so it would
  silently fall out of `lrh backlog list --priority`;
- an `id` of 7 to 40 hexadecimal characters with no hyphen (Decision 3);
- a `related:` item that is not a string, not bare, or matches no
  Decision 4 shape, so an unquoted, annotated, combined, or unrecognized
  value is flagged without blocking;
- any `.md` file under `project/backlog/` that is not directly inside
  `open/` or `closed/`, since it gets none of these checks;
- stray legacy backlog files (below).

Optional fields set to `null`, `""`, or `[]` count as absent throughout.
These checks apply from the first phase, because agents create entry files
directly until the write side exists (Decision 8). Bodies are not
validated. This makes backlog entries a lightly formal LRH artifact, a
change from today's explicitly informal `backlog.md`.

Once `project/backlog/` exists, `lrh validate` also warns about stray
legacy backlog files. It looks only inside the project directory it is
validating (`project/`, or `lcats/project/` in LCATS), by walking that
directory rather than asking git, so it behaves the same in a fixture
directory and needs no repository root. Outside `project/backlog/` itself, a
candidate is any `.md` file whose basename matches `*backlog*.md`
(case-sensitive, so execution records named `..._BACKLOG_...` are not
matched) or that sits under a directory named `backlog` (which catches an
entry written to `project/design/backlog/<id>.md` by mistake). Repository
documentation outside the project directory, such as
`docs/reference/cli/backlog.md`, is never a candidate.

A candidate is left alone if it is a pointer stub or is exempt. A pointer
stub has frontmatter `type: backlog_pointer` and a body (everything after
the frontmatter) that is prose only: at most one heading, which must be the
first non-blank line and start with `# `; no other line starting with `#`;
no table rows or list items (lines that, after any leading whitespace,
start with `|`, `- `, `* `, `+ `, or `<n>. `); and at most 20 non-blank
lines in total. An agent
appending to the legacy file out of habit leaves the frontmatter intact, so
the body test is what catches it: a new entry brings a heading, a field
list, or length, and a helper such as prosoc's that was not retargeted
brings table rows. A file kept on purpose, such as the LCATS Gettenberg
register (see Non-Goals), is exempted with frontmatter
`backlog_exempt: "<reason>"`. The same candidate set and stub test decide
which legacy files `lrh backlog search` reads (Decision 6).

### Decision 8: Read side before write side

**Chosen: ship `list`/`search` and validation first; add `lrh backlog add`
(with ID and `(kind, subject)` dedupe), `close`, and `organize` when a skill
needs to write entries automatically.** Read-only views cannot damage any
repository's content, and they address the observed dedupe failure by making
search-before-add cheap. Until the write side exists, agents create entry
files directly and `lrh validate` catches schema errors.

### Decision 9: Migration and legacy files

**Chosen: hand-migrate each repository separately; replace each legacy file
with a short pointer stub.** The stub carries `type: backlog_pointer` in its
frontmatter and keeps within Decision 7's stub test. It follows the existing
precedent of
`project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md`,
which keeps a thin pointer to the canonical location; that file is itself
longer than the stub test allows (31 lines with `## ` sections), so it is
rewritten as a stub too. LRH's two proposal-local backlogs fold into
`project/backlog/` with `related:` pointing at their proposals. Skill
references that name a backlog entry by its heading text (for example, as of
2026-12-15, `src/lrh/skills/_shared/chain-defaults.md:7`,
`src/lrh/skills/lrh-work-item/SKILL.md:249`,
`src/lrh/skills/lrh-review-response/SKILL.md:198`, and
`src/lrh/skills/lrh-implement/references/execution-session-reference.md:310`)
are repointed to entry file paths, which are more stable than heading text.
References to the backlog file as a whole (for example
`src/lrh/skills/_shared/prior-art-check.md:6` and
`src/lrh/skills/_shared/lifecycle-chain.md:6`) and the prior-art check's
backlog step (`src/lrh/skills/_shared/prior-art-check.md:99`) are updated to
name `project/backlog/`. Migration also rewrites `**Related:**` fields into
Decision 4 references, each quoted: multi-reference values are split,
backticks are stripped, notes move into the entry body, a pull request in this
repository ("harness PR #441") becomes `"PR #441"` and one in another
repository ("prosoc PR #148") becomes `"xenotaur/prosoc#148"`, a file in
another repository (`prosoc/packet/assemble.py`, `backlog.md:1342`) becomes
its GitHub URL or moves into the body, root-level files and directories gain
a `./` prefix, and cross-references to other
entries by title become their backlog entry IDs. Already-resolved and obsolete
entries migrate to `closed/` with the matching status and a `closed` date (the
resolution date the entry records, or else the date of the commit that
recorded it) rather than being dropped, so their history stays searchable
until a release structure culls them.

Content that later lands in a legacy file anyway is cleaned up by a sweep:
a propose-then-confirm skill (`/lrh-backlog-sweep`) that turns stray legacy
content into entry files and restores the stub. Because agents create entry
files directly until the write side exists, the skill does not wait for
`lrh backlog add`; a command form can join the write side later.

## Non-Goals

- Does not replace work items, workstreams, or proposals — backlog entries
  remain pre-planning notes, and promotion to a work item is unchanged.
- Does not define required body sections or validate entry prose.
- Does not add ranking, scheduling, a board view, or any GitHub Issues sync.
- Does not migrate the LCATS Gettenberg post-adoption register
  (`lcats/project/development/gettenberg-post-adoption-backlog.md`) entry by
  entry; it is a single-topic dossier with pinned evidence and is expected to
  become one backlog entry that links to it, with the dossier itself marked
  `backlog_exempt` (Decision 7).
- Does not set timing for downstream migrations (Taurworks, LCATS, prosoc,
  Taurcode, ReplicationVector); each repository schedules its own.
- Does not supersede prosoc's `WI-CARD-AUDIT-BACKLOG-SYNC`; that helper can
  be retargeted during prosoc's migration.

## Open Questions

None remain. Resolved in review (2026-12-15):

- Location: `project/backlog/`, not `project/design/backlog/` (Decision 2).
- A separate `deferred` status: yes, requiring `revisit_when` and hidden by
  default in `lrh backlog list` (Decisions 4, 6, and 7).
- Reading legacy files during the transition: yes; `lrh backlog search` and
  the prior-art check read legacy content labelled `legacy`, `lrh validate`
  warns about non-stub legacy files, and `/lrh-backlog-sweep` cleans them up
  (Decisions 6, 7, and 9).
- Resolved or obsolete LRH entries: migrate to `closed/` (Decision 9).
- A committed index: no, for now; revisit generation on `main` at closeout
  only if readers without `lrh` need it (Decision 6).

## Implementation Plan

Medium scope (multiple PRs), best tracked by a workstream:

1. **Schema, validation, and read-only views** — define the frontmatter
   schema, add backlog checks to `lrh validate`, implement
   `lrh backlog list|search`.
2. **Migrate LRH** — convert the entries in `project/design/backlog.md` (50
   as of 2026-12-15) and the two proposal-local backlogs; replace each with a
   pointer stub; repoint skill references and the prior-art check's backlog
   step.
3. **Write side** — `lrh backlog add` (ID and `(kind, subject)` dedupe),
   `close`, and `organize`, once an automated writer exists (for example,
   audit-skill collation).
4. **Downstream migrations** — Taurworks (2 entries), LCATS (about 30
   entries plus one register pointer), prosoc (about 43 table rows plus
   prose sections), Taurcode (1 entry), and ReplicationVector (1 entry),
   each as a work item in its own repository.
5. **Legacy sweep** — the `/lrh-backlog-sweep` skill (Decision 9), after
   item 1.

## Cross-References

- Current LRH backlog: `project/design/backlog.md`
- Validated-writer precedent: `project/design/proposals/adopted/lrh-memory-command/00_proposal.md`
- Single-file log with per-file promotion precedent: `project/memory/decision_log.md`, `project/memory/decisions/`
- Proposal-local backlogs: `project/design/proposals/adopted/lrh-skills-target-aware-install/backlog.md`, `project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md`
- Prior-art check backlog step: `src/lrh/skills/_shared/prior-art-check.md:99`
- Sibling backlogs: Taurworks `project/design/backlog.md`; LCATS `lcats/project/design/backlog.md`; prosoc `project/design/backlog.md`; Taurcode `project/design/backlog.md`; ReplicationVector `project/design/backlog.md`
- External prior art: Backlog.md (`MrLesk/Backlog.md`)

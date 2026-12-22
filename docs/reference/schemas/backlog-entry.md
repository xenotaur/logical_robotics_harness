# Backlog Entry

A backlog entry records one deferred idea, defect, or follow-up as its own
Markdown file with YAML frontmatter. Entries are read by
[`lrh backlog list` and `lrh backlog search`](../cli/backlog.md) and checked
by [`lrh validate`](../cli/validate.md). The format comes from the adopted
proposal
[`PROP-LRH-PER-FILE-BACKLOG`](../../../project/design/proposals/adopted/lrh-per-file-backlog/00_proposal.md)
(Decisions 2 to 7).

Nothing in LRH writes entries yet; agents and people create the files
directly. The legacy single-file `project/design/backlog.md` is still
supported for reading (see [Legacy backlog files](#legacy-backlog-files)).

## Location and buckets

```text
project/backlog/
  open/<id>.md      # status: open or deferred
  closed/<id>.md    # status: promoted, resolved, or dropped
```

An entry with `status: open` or `status: deferred` lives in `open/`; every
other status lives in `closed/`. Closed entries are kept, not deleted. An
entry in the wrong bucket is a warning, not an error, and `lrh backlog list`
selects by the `status` field, so the entry is still listed by what it says
it is.

Every `.md` file under `project/backlog/` must sit directly inside `open/`
or `closed/`. Any other file there, including a `README.md`, gets none of
these checks and is reported as a warning. Symbolic links under
`project/backlog/`, to files or to directories, are ignored without a
warning.

## Identity

The `id` is a lowercase-kebab slug (`[a-z0-9]+(-[a-z0-9]+)*`) with at least
one letter, equal to the filename stem and never renumbered. Avoid an `id`
of 7 to 40 hexadecimal characters with no hyphen, such as `deadbeef`: a
`related:` reference to it reads as a commit.

## Frontmatter

```yaml
---
id: lrh-memory-command            # required; slug; equals filename stem
title: "lrh memory command for well-formed cross-agent writes"   # required
status: open                      # required; see Statuses
noted: 2026-08-17                 # required; ISO date first recorded
source: "rescue_claude_sessions memory audit"   # optional; session, PR, audit, or WI
priority: P2                      # optional; P0, P1, P2, or P3
kind: idea                        # optional; grouping, e.g. missing-forward-ref
subject: null                     # optional; what the entry is about
revisit_when: []                  # optional; trigger conditions (required when deferred)
promoted_to: null                 # optional; WI/WS/PROP ID (required when promoted)
closed: null                      # optional; ISO date the entry left open/
related: []                       # optional; quoted references (see below)
---

Free prose: what was noticed, why it was deferred, the first concrete step.
```

| Field | Required | Value |
|---|---|---|
| `id` | yes | Slug equal to the filename stem; unique across `open/` and `closed/`. |
| `title` | yes | Non-empty string. |
| `status` | yes | One of the statuses below. |
| `noted` | yes | ISO date (`YYYY-MM-DD`) the entry was first recorded. |
| `source` | no | Where the entry came from. |
| `priority` | no | `P0`, `P1`, `P2`, or `P3`. Any other value is a warning, since `lrh backlog list --priority` will not select it. |
| `kind` | no | Grouping label. |
| `subject` | no | What the entry is about. |
| `revisit_when` | when deferred | The trigger that should reopen the entry. |
| `promoted_to` | when promoted | The work item, workstream, or proposal ID it became. |
| `closed` | no | ISO date the entry left `open/`. An entry in `closed/` without it is a warning. |
| `related` | no | List of quoted references; see [The `related:` rule](#the-related-rule). |

An optional field set to `null`, an empty string, or an empty list counts
as absent. Bodies are free prose and are not validated.

### Statuses

| Status | Bucket | Meaning |
|---|---|---|
| `open` | `open/` | Live; nobody has assessed it yet. |
| `deferred` | `open/` | Triaged and deliberately waiting; `revisit_when` names the trigger. Hidden by default in `lrh backlog list`. |
| `promoted` | `closed/` | Became planned work; `promoted_to` names it. |
| `resolved` | `closed/` | Addressed. |
| `dropped` | `closed/` | Closed without being acted on. |

### One-line items and the dedupe key

An entry may have a frontmatter-only body, so a row from a table-style
backlog becomes one file with `kind` and `subject`. Among entries whose
`status` is `open` or `deferred`, the pair `(kind, subject)` must be unique
when both are set. Closed entries do not count.

## The `related:` rule

Each `related:` item is one bare reference, written as a quoted YAML string.
Any note about a reference belongs in the body.

Quote every item. Unquoted, YAML reads ` #` as the start of a comment, so
`- PR #441` loads as `PR`, and an all-digit commit loads as a number
(`0123456` as the octal integer 42798). Both are then flagged.

```yaml
related:
  - "PR #441"
  - "xenotaur/prosoc#148"
  - "./src/lrh/cli/main.py"
  - "WI-LRH-BACKLOG-SCHEMA-AND-VIEWS"
```

An item is **bare** when it contains no `;` and no whitespace, apart from
the single space in `PR #<n>`. An item that is not bare is not classified
further. A bare item is read by shape; the first match wins, and each
shape must match the whole item, not a prefix of it. In the patterns,
`<kebab>` is `[a-z0-9]+(-[a-z0-9]+)*`, `<seg>` is
`\.?[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*` (one path segment: an optional
leading dot, then dot-separated words, so `.`, `..`, and a trailing `.` are
excluded), and `<n>` is one or more digits.

| Order | Shape | Pattern | Examples |
|---|---|---|---|
| 1 | URL | `[a-z][a-z0-9+.-]*://` and at least one more character | `https://github.com/o/r/pull/7` |
| 2 | Slash command | `/<kebab>` or `/<kebab>:<kebab>` | `/lrh-work-remains`, `/lrh:lrh-land` |
| 3 | Pull request | `PR #<n>` for this repository, or `<seg>/<seg>#<n>` | `PR #441`, `xenotaur/prosoc#148` |
| 4 | Repository path | `./<seg>(/<seg>)*` or `<seg>(/<seg>)+`, then optionally `/`, `:<line>`, or `:<start>-<end>` | `./README.md`, `./docs/`, `src/lrh/cli/main.py:269` |
| 5 | LRH artifact ID | `[A-Z][A-Z0-9]*(-[A-Z0-9]+)+` | `WI-...`, `PROP-...`, `EV-0001` |
| 6 | Commit | 7 to 40 lowercase hexadecimal characters | `ce231039`, `"0123456"` |
| 7 | Backlog entry ID | `<kebab>` with at least one letter | `lrh-memory-command`, `docs` |
| 8 | Unrecognized | not bare, or no shape above | |

Consequences of the order and whole-value matching:

- A one-segment absolute path such as `/tmp` has the slash-command form and
  is read as one. Absolute paths are not valid references, and longer ones
  are unrecognized.
- Paths are repo-relative. A root-level name needs the `./` prefix
  (`./README.md`); a bare `docs` reads as a backlog entry ID and a bare
  `README.md` is unrecognized. A path in another repository is written as
  a URL.
- A `#anchor` is not part of the path shape; name the section in the body.
- A value wrapped in backticks, a comma-joined value (`a.py,b.py`), a value
  with a trailing comma or full stop, a path with a `..` segment, and a
  digits-only value such as `441` are all unrecognized.

`lrh validate` checks only the shape, not whether a reference resolves.
`lrh backlog list` and `search` treat `related:` values as opaque strings.

## Legacy backlog files

Once `project/backlog/` exists, `lrh validate` warns about legacy backlog
files left elsewhere, so an agent appending to the old file out of habit is
noticed. It walks the project directory it is validating (not git), and
treats as a candidate any `.md` file outside `project/backlog/` whose
basename matches `*backlog*.md` (case-sensitive, so an execution record
named `..._BACKLOG_...` is not one) or that sits under a directory named
`backlog`, such as `project/design/backlog/<id>.md`. Repository docs outside
the project directory are never candidates.

A candidate is left alone if it is a pointer stub or is exempt.

A **pointer stub** has frontmatter `type: backlog_pointer` and a prose-only
body:

- at most one heading, which must be the first non-blank line and start
  with `# `;
- no other line starting with `#`, after any leading whitespace (so an
  indented heading also counts);
- no table rows or list items: no line that, after leading whitespace,
  starts with `|`, `- `, `* `, `+ `, or `<n>. `;
- at most 20 non-blank lines.

```markdown
---
type: backlog_pointer
---

# Design Backlog

Entries now live one per file in project/backlog/open/ and closed/.
Use lrh backlog list and lrh backlog search to read them.
```

A file kept on purpose is **exempt** when its frontmatter has
`backlog_exempt: "<reason>"`, a non-empty string.

`lrh backlog search` reads every candidate that is not a pointer stub,
exempt ones included, and labels those matches `legacy`. Before
`project/backlog/` exists, it searches legacy files only.

## Validation

`lrh validate` runs these checks only when `project/backlog/` exists.

Errors:

| Code | Check |
|---|---|
| `BACKLOG_ID_MISSING` | `id` is present. |
| `BACKLOG_ID_INVALID` | `id` is a lowercase-kebab slug with at least one letter. |
| `BACKLOG_ID_FILENAME_MISMATCH` | `id` equals the filename stem. |
| `BACKLOG_DUPLICATE_ID` | `id` is unique across `open/` and `closed/`. |
| `BACKLOG_TITLE_MISSING` | `title` is a non-empty string. |
| `BACKLOG_STATUS_INVALID` | `status` is one of the five statuses. |
| `BACKLOG_NOTED_INVALID` | `noted` is present and parses as a date. |
| `BACKLOG_PROMOTED_TO_MISSING` | `promoted_to` is set when `status` is `promoted`. |
| `BACKLOG_REVISIT_WHEN_MISSING` | `revisit_when` is non-empty when `status` is `deferred`. |
| `BACKLOG_CLOSED_INVALID` | `closed`, when set, parses as a date. |
| `BACKLOG_DUPLICATE_KIND_SUBJECT` | `(kind, subject)` is unique among `open` and `deferred` entries when both are set. |

An entry with missing or unparseable frontmatter is reported with the
standard `MISSING_FRONTMATTER`, `MALFORMED_FRONTMATTER`, or
`YAML_PARSE_ERROR` error.

Warnings:

| Code | Check |
|---|---|
| `BACKLOG_STATUS_BUCKET_MISMATCH` | The entry is in the bucket its `status` belongs in. |
| `BACKLOG_CLOSED_DATE_MISSING` | An entry in `closed/` has `closed` set. |
| `BACKLOG_PRIORITY_INVALID` | `priority`, when set, is `P0` to `P3`. |
| `BACKLOG_ID_HEX_LIKE` | `id` is not 7 to 40 hexadecimal characters with no hyphen. |
| `BACKLOG_RELATED_NOT_LIST` | `related`, when set, is a list. |
| `BACKLOG_RELATED_NOT_STRING` | Each `related:` item loaded as a string (it was quoted). |
| `BACKLOG_RELATED_NOT_BARE` | Each `related:` item is one bare reference. |
| `BACKLOG_RELATED_UNRECOGNIZED` | Each bare `related:` item matches a shape. |
| `BACKLOG_MISPLACED_FILE` | Every `.md` under `project/backlog/` is directly inside `open/` or `closed/`. |
| `BACKLOG_STRAY_LEGACY_FILE` | Every legacy candidate is a pointer stub or exempt. |

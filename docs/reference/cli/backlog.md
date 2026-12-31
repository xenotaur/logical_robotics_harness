# `lrh backlog`

## Command purpose

`lrh backlog` gives read-only views of per-file backlog entries in
`<project-dir>/backlog/open/` and `<project-dir>/backlog/closed/`. The
entry format is documented in
[Backlog Entry](../schemas/backlog-entry.md). There is no committed index:
every view is computed from the entry files when the command runs. Nothing
in this command writes files.

## Organization

```bash
lrh backlog list
lrh backlog search <query>
```

Both subcommands accept `--project-dir PROJECT_DIR`, the project control
directory, defaulting to `project` (the same as `lrh validate`). A missing
project directory exits `2`.

## `lrh backlog list`

List entries, selected by each entry's `status` field rather than by the
bucket the file sits in. By default only `status: open` entries are shown;
`deferred` and closed entries are hidden unless asked for.

```bash
lrh backlog list
lrh backlog list --status deferred
lrh backlog list --status resolved --status dropped
lrh backlog list --all
lrh backlog list --kind missing-forward-ref --format table
lrh backlog list --priority P1 --format json
```

- `--status STATUS`: show entries with this status (`open`, `deferred`,
  `promoted`, `resolved`, or `dropped`). Repeat for several.
- `--all`: show entries of every status, including entries whose status is
  missing or invalid. Cannot be combined with `--status`.
- `--kind KIND`: select entries whose `kind` is exactly `KIND`.
- `--priority PRIORITY`: select entries whose `priority` is exactly
  `PRIORITY`, such as `P2`.
- `--format text|table|json`: output format (default `text`).

Output is sorted by `id`.

- `text` prints one line per entry: id, status, priority (`-` when unset),
  and title, in aligned columns. Line breaks in a value become spaces.
- `table` prints a Markdown table with ID, Status, Priority, Kind, Subject,
  and Title columns, so `--kind ... --format table` regenerates a
  table-style backlog as a view.
- `json` prints a list of objects with `id`, `title`, `status`,
  `priority`, `kind`, `subject` (empty strings when unset), `bucket`,
  `path`, and the entry's full `frontmatter`. Dates are written as ISO
  strings, and mapping keys that are not strings are written as strings.

Only files directly inside `open/` or `closed/` are listed. Symbolic links
under `backlog/`, to files or to directories, are not followed: `list`,
`search`, and `lrh validate` all ignore them without a warning. An entry whose
frontmatter cannot be parsed is skipped with a `warning: skipped ...` line
on stderr; `lrh validate` reports the parse error. When `backlog/` does not
exist, `list` exits `0`: text and table output say so, and JSON output is
an empty list.

## `lrh backlog search`

Deterministic substring search, case-folded by default, over entry
frontmatter and bodies, and over legacy backlog files. There is no
semantic ranking; this matches `lrh memory search` and `lrh search`.

```bash
lrh backlog search "memory"
lrh backlog search "PR #441" --case-sensitive
lrh backlog search "dense_crowd" --format json
```

- `--case-sensitive`: match case exactly.
- `--format text|json`: output format (default `text`).

Every entry in `open/` and `closed/` is searched, whatever its status. Each
frontmatter field is matched as one line (`frontmatter.<field>`), and each
body line separately (`body:<n>`). Lists are joined with commas and nested
mappings are written as `key: value`, so
`lrh backlog search "2027-01-15: after the release"` finds that item under
`revisit_when`. Frontmatter is matched as YAML loaded it, so text YAML
dropped (such as a comment after an unquoted ` #`) is not searchable. An
entry with unparseable frontmatter is still searched as plain lines. A file,
entry or legacy, that cannot be read as UTF-8 text is not searched; `search`
prints a `warning: skipped ...` line for it on stderr, and the exit code
still reports only whether anything matched.

Legacy backlog files are searched too: the files outside `backlog/` whose
name matches `*backlog*.md` or that sit under a directory named `backlog`,
except pointer stubs. Files marked `backlog_exempt` are included. Their
matches are labelled `legacy` and identified by their path relative to the
project directory, with line contexts (`line:<n>`). When `backlog/` does
not exist yet, only legacy files are searched, so a repository part-way
through migration loses nothing. See
[Legacy backlog files](../schemas/backlog-entry.md#legacy-backlog-files)
for the exact candidate and stub rules.

Each match shows up to 3 contexts for an entry and up to 10 for a legacy
file; when there are more, text output reports the total as `hits`. JSON
output includes `query`, `case_sensitive`, `backlog_present`,
`match_count`, `mode`, and `matches`, each with `source` (`entry` or
`legacy`), `id`, `path`, `status`, `title`, `hits`, and `contexts`.

Exit codes: `0` when something matched, `1` when nothing matched, and `2`
for an empty query or a missing project directory.

## Related references

- [Backlog Entry](../schemas/backlog-entry.md): the entry schema and the
  checks `lrh validate` runs on it.
- [`lrh validate`](validate.md)
- [`lrh memory search`](memory.md), the model for `search`.

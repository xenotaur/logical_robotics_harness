# `lrh steward`

`lrh steward` owns the session steward's store: its run records, their
leases, and the run-tagged rows in the shared inbox and close log. The
steward skills read and write the store only through these commands, so
nothing in it is hand-edited. See `PROP-LRH-SESSION-STEWARD` for the design
and `WS-LRH-SESSION-STEWARD` for the build order.

The CLI only reads and writes files. It never calls the Claude desktop app's
session tools; the skills do that.

## Subcommands

```bash
lrh steward init [options]
lrh steward start --scope KIND:VALUE [--scope ...] --steward-session ID [options]
lrh steward status [--session ID] [--folder PATH] [--repository NAME] [options]
lrh steward renew RUN_ID [options]
lrh steward handover RUN_ID --handoff-file PATH [--successor RUN_ID] [options]
lrh steward inbox add --run RUN_ID --destination D --summary TEXT --source TEXT [options]
lrh steward log append --run RUN_ID --session TEXT [options]
lrh steward snapshot validate PATH [--format text|json]
lrh steward threads validate PATH [--format text|json]
```

| Subcommand | Behavior |
|---|---|
| `init` | Creates the store, or adopts an existing one without changing any file in it. |
| `start` | Opens a run over one or more scopes. Refuses an equal-specificity overlap with an active run unless `--allow-overlap` is given. |
| `status` | Read-only. Lists active, stale and closed runs and, given a target, which run owns it. |
| `renew` | Renews an open run's lease by setting `heartbeat_at` to now. |
| `handover` | Closes a run, writes its handoff section, and links the successor both ways. |
| `inbox add` | Allocates the next `INBOX-NNN` from `next_id` and appends a run-tagged row. |
| `log append` | Appends one run-tagged row to the append-only close log. |
| `snapshot validate` | Read-only. Checks a steward snapshot JSON file against schema v1. |
| `threads validate` | Read-only. Checks a `threads.yaml` thread map. |

Every subcommand except `snapshot validate` and `threads validate` takes
these options (the two validators take a path and `--format` only):

| Option | Behavior |
|---|---|
| `--archive-root` | Session archive root. The store is `<archive-root>/claude/triage/`. Default: `$LRH_SESSION_ARCHIVE_ROOT`, else `~/.local/share/lrh/session-archive` (the same resolution as `lrh sessions`). Tests and dry runs should point this at a temporary directory. |
| `--format` | `text` (default) or `json`. JSON goes to stdout; errors go to stderr only. |

Exit codes: `0` on success, `1` when `start` refuses an overlap or `renew`
refuses a run whose scope was taken over, `2` for any other error (no store,
unknown or closed run, bad scope, non-positive `--stale-hours`, malformed
file, missing subcommand).

## Store layout

```text
<archive-root>/claude/triage/
  runs/<run-id>.md        one record per run (CLI-owned frontmatter)
  inbox.md                shared inbox; frontmatter holds next_id
  session-close-log.md    append-only close log
  snapshots/  digests/  rescued/
```

Other files already in the store, such as a pilot `controller.md`, `tools/`
or dated folders, are left untouched and reported by `init` under
`left untouched` (`other` in JSON).

Commands that write to the store (`init`, `start`, `renew`, `handover`,
`inbox add`, `log append`) hold an advisory lock on `.steward.lock` in the
store where the platform supports one, and every write is atomic. `init`
holds it while it checks for and creates `inbox.md` and
`session-close-log.md`, so two `init` runs, or an `init` racing an append,
can't replace a file that already has rows. Filesystem and decoding errors
(an unwritable archive root, a file that isn't UTF-8) are reported as
`error: ...` with exit `2`.

## `init`

Creates `claude/triage/`, `runs/`, `snapshots/`, `digests/`, `rescued/`,
`inbox.md` (with `next_id: INBOX-001`) and `session-close-log.md`, each only
if missing. An existing file is never rewritten or reformatted. It is
reported as adopted. Running `init` twice is safe; the second run creates
nothing.

JSON fields: `store`, `created`, `adopted`, `other`.

## `start`

| Option | Behavior |
|---|---|
| `--scope KIND:VALUE` | Repeatable. `KIND` is `session`, `folder`, `repository` or `machine`. Folder values are made absolute and normalized. |
| `--steward-session` | Id of the session running this steward run. |
| `--predecessor RUN_ID` | The run this one continues. Refused if that run already has a successor or another run already continues it. If it is closed, it gets this run as its successor; if it is still open, `handover` links this run when it closes it. |
| `--allow-overlap` | Open the run even when an active run already holds one of the same scopes. A warning goes to stderr. |
| `--stale-hours` | Lease age after which a run stops counting as active when checking overlaps (default `24`). |

The run id is the UTC start time plus a random suffix, such as
`20261205T120000Z-3fa9`, so ids sort by start time. The record's
frontmatter holds `run_id`, `steward_session`, `scope` (a list of
`{kind, value}`), `status` (`active` or `closed`), `started_at`,
`heartbeat_at`, `closed_at`, `predecessor` and `successor`, all as UTC
timestamps or ids. The body has `## Notes` (free for the steward) and
`## Handoff` (written by `handover`).

An overlap means an active run already has a scope entry of the same kind
and value. All `machine` entries count as the same target whatever their
value, since the store belongs to one machine. A more specific scope inside
a broader one, such as a session inside a folder run, is not an overlap.

## `status`

| Option | Behavior |
|---|---|
| `--session`, `--folder`, `--repository` | Describe a session to resolve ownership for. Give any combination. |
| `--stale-hours` | Lease age after which an open run is reported as `stale` (default `24`). |

Each run is reported as `active`, `stale` (open, but its `heartbeat_at` is
older than the threshold) or `closed`. Stale and closed runs own nothing.

**Ownership.** Among active runs whose scope matches the target, the most
specific one owns it:

1. `session` (the exact session id),
2. `folder` (the target folder, or any folder under it; a deeper folder
   beats a shallower one),
3. `repository` (the exact repository name),
4. `machine` (covers every session on the machine).

If two or more runs tie at the most specific level, no run owns the target
and the tie is reported as a conflict. Matching runs at a broader level are
listed as delegating: they must leave that session to the owner.

JSON fields: `store`, `now`, `stale_hours`, `counts` (`active`, `stale`,
`closed`), `runs` (each with its frontmatter plus `state` and `path`), and
`resolution` (`target`, `owner`, `owner_scope`, `conflict`, `delegating`),
which is `null` when no target was given.

## `renew`

Sets an open run's `heartbeat_at` to now. A steward renews its lease while
it works; a run that stops renewing goes stale after `--stale-hours`
(default `24`) and another steward can take over its scope. A closed run
can't be renewed. A stale run can't be renewed once an active run has taken
over one of its scopes (exit `1`), since reviving it would tie with that
run.

## `handover`

| Option | Behavior |
|---|---|
| `--handoff-file` | Markdown for the handoff: what's in flight, linked sessions, last questions asked. |
| `--successor RUN_ID` | The run taking over. Its `predecessor` is set to this run. It is refused if that run already has a different predecessor, if another run was already started with `--predecessor` pointing at this run, if it is closed, or if it comes earlier in this run's handover chain (which would make a cycle). Without it, that run, if any, is linked as the successor. |

Sets `status: closed` and `closed_at`, replaces the `## Handoff` section with
the file's contents, and records the successor. Handing over an already
closed run is an error.

## `inbox add`

| Option | Behavior |
|---|---|
| `--run` | Run id the row is tagged with. The run must exist and be open. |
| `--destination` | Where the item should end up, such as `lrh-wi`, `cleanup` or `decision`. |
| `--summary` | The item and its evidence. |
| `--source` | Where it came from, such as a session. |
| `--where` | Optional pointer (default empty). |
| `--status` | Item status (default `open`). |

Reads `next_id: INBOX-NNN` from the frontmatter, uses it as the new item's
id, and increments it, keeping its zero padding. The row is appended to the
end of the first table whose first column is `ID`. Columns are matched by
header name (`ID`, `Status`, `Destination`, `Item...`, `Source`, `Where`,
`Run`). If the table has no `Run` column, the run tag `` (run `<id>`) `` is
added to the `Source` cell instead; the header is never rewritten. Only the
`next_id` line and the new row change. The file keeps its permission bits
and its line endings (LF or CRLF).

JSON fields: `inbox_id`, `next_id`, `path`.

## `log append`

| Option | Behavior |
|---|---|
| `--run` | Run id the row is tagged with. The run must exist and be open. |
| `--session` | The session's title and id. |
| `--date` | Row date (default: today, UTC). |
| `--verdict`, `--inbox-items`, `--export`, `--worktree-removed`, `--archived` | The other columns (default empty). |

Appends one row to the end of the first table whose first column is `Date`,
matching columns by header name. If the table has no `Run` column, the run
tag goes in the `Session` cell. Earlier rows are never edited.

JSON fields: `path`, `row`.

## `snapshot validate`

```bash
lrh steward snapshot validate PATH [--format text|json]
```

Checks one steward snapshot JSON file against schema v1, documented in
[Steward Snapshot](../schemas/steward-snapshot.md). It reads only the file at
`PATH`: it never opens the store, the app's sessions or GitHub, so it works
on a hand-written snapshot as well as on one a command wrote.

| Exit code | Meaning |
|---|---|
| `0` | Valid. Warnings may still be reported. |
| `1` | Invalid: at least one error. |
| `2` | Usage error, or the file could not be read or is not valid JSON. The message goes to stderr and nothing goes to stdout. |

Text output is a verdict line, then one line per finding:

```text
snapshots/latest.json: invalid (1 error(s), 1 warning(s))
error [unknown_lock_pr] sessions[1].ask.locks[0].pr: example-org/alpha#99 has no entry in prs
warning [missing_pr] sessions[0].prs[0]: example-org/alpha#40 has no entry in prs
```

JSON fields: `path`, `valid`, `errors`, `warnings`. Each finding is
`{code, location, message}`; the codes are listed in the schema reference's
[Validation rules](../schemas/steward-snapshot.md#validation-rules).

## `threads validate`

```bash
lrh steward threads validate PATH [--format text|json]
```

Checks one `threads.yaml` thread map: thread ids, titles, parents, match keys
and pins. Exit codes, text output and JSON fields are the same as for
`snapshot validate`; `2` covers a file that is not valid YAML.

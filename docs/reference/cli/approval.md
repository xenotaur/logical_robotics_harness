# `lrh approval`

`lrh approval` writes and lists gate question records: what an LRH gate asked,
with the full plan it showed. The format is defined in
[Gate Question Record](../schemas/gate-question-record.md). These commands do
not sign or verify answers, and no gate accepts signed answers yet.

```bash
lrh approval publish --input FILE [--ttl-minutes N] [--format text|json]
lrh approval list [--format text|json]
```

Records live in `~/.local/state/lrh/gates/`, or `$XDG_STATE_HOME/lrh/gates/`.

## `publish`

Validates a [publish request](../schemas/gate-question-record.md#publish-request),
writes the record atomically and prints its id.

| Option | Behavior |
|---|---|
| `--input` | Request JSON file, or `-` for standard input. Required. |
| `--ttl-minutes` | Minutes until the record expires, from 1 to 1440. Default: 120. |
| `--format` | `text` (default) prints the id alone. `json` prints `id`, `plan_hash`, `valid_replies`, `created_at`, `expires_at` and `path`. |

| Exit code | Meaning |
|---|---|
| `0` | The record was written. |
| `1` | The gate still has an [unsettled input](../schemas/gate-question-record.md#when-no-record-is-published). Nothing was written; ask live. |
| `2` | The request is invalid or unreadable, or the record could not be written. |

## `list`

Shows the unexpired records, oldest first: id, repository, pull request, gate,
creation time and expiry. It is read-only and never creates the directory.

A record file that fails validation, or whose `created_at` is in the future, is
not listed; it is reported on standard
error, or under `invalid` with `--format json`. JSON output also gives the
number of `expired` records left out. The exit code is `0` even when some
records are invalid, and `2` when the directory cannot be read.

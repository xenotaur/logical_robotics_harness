# Rescue Codex Exports

Stopgap tooling for `/lrh-export-codex` captures left in OS temporary
storage.

## Why this exists

`/lrh-export-codex` (then named `/lrh-codex-export`) used to write each routine
capture under `${TMPDIR:-/tmp}/lrh-codex-export-*`, which the operating system
can reclaim at any time. This directory was added to find and relocate those
exports before they vanished.

The real fix has since shipped: `WI-CODEX-EXPORT-DURABLE-ARCHIVE-DEFAULT`
(resolved, PR #579) makes routine captures go to LRH's durable session archive
(`~/.local/share/lrh/session-archive`, or `LRH_SESSION_ARCHIVE_ROOT`). To bring
existing export directories into that archive, use the production importer,
`lrh conversation import-codex-exports`. These scripts are needed only, if at
all, to find or relocate exports still stranded in OS temporary storage.

## Ownership boundary

This layer is a **recovery layer**, not an archive: it gets exports out of temporary storage and does
not own the durable archive.

| Layer | Owns | Hard invariant |
| :--- | :--- | :--- |
| LRH session archive (`codex/exports/`, `codex/imports/`) | The durable archive itself | Written by `archive-codex-thread` and `import-codex-exports`, with `attempt.json` for each attempt |
| `lrh conversation import-codex-exports` | Consolidating existing export directories into that archive | Copies; never deletes the source |
| `~/.lrh/private/codex/` | A holding area filled by `move_exports.py`; not the durable archive | `MIGRATION_LOG.md` records every arrival |
| `rescue_codex_exports/` | Finding and relocating exports stranded in OS temporary storage | Never deletes an original before the copy is re-verified by SHA-256; never overwrites a same-name collision with different content |

## Scripts

- **`find_exports.py`** — read-only. Recursively scans `--source` (default
  `${TMPDIR:-/tmp}`) for `lrh-codex-export-*` directories and reports each as
  valid, missing a required file, or empty. Writes nothing.
- **`move_exports.py`** — copies the valid directories `find_exports.py` would
  report into `--dest` (default `~/.lrh/private/codex`, a holding area;
  import from it afterwards, as below). Dry-run by
  default; `--apply` to write. Copy → re-hash every file against the source →
  only then delete the original. A same-name collision at the destination
  with different content is refused, never merged or overwritten. Appends one
  row per moved directory to `<dest>/MIGRATION_LOG.md`.
- **`codexexportlib.py`** — shared scan/classify/hash/safety helpers. No
  dependency on `src/lrh/` — self-contained, same as `bucketlib.py`.

## Usage

Rescue stray exports from OS temp storage:

```bash
python3 find_exports.py
python3 move_exports.py            # dry run
python3 move_exports.py --apply
```

Then bring the result, or any other folder that directly contains export
directories (the importer does not search nested folders), into the durable
archive (dry run first; the sources are left in place):

```bash
lrh conversation import-codex-exports ~/.lrh/private/codex --dry-run
lrh conversation import-codex-exports ~/.lrh/private/codex
```

`move_exports.py` refuses outright if `--source` and `--dest` overlap (equal,
or one nested inside the other) — see `codexexportlib.is_unsafe_pair`.

## Provenance

`experimental/save_codex_threads/` is a separate, already-closed-out spike
(its findings became `src/lrh/conversations/codex_app_server_export.py` via
`WI-CODEX-CONVERSATION-EXPORT-APP-SERVER`) — not the home for this tool. This
directory is new, active, and not a duplicate of that one.

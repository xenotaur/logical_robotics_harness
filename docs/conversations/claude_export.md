# Export Claude Code conversations

Use this guide when a Claude Code session has context worth keeping as a
private, non-authoritative transcript for later review, or when a closeout or
execution record needs the session's `session_transcript:` pointer.

Start from the dispatchers. They detect that the session is a Claude Code
session and run the Claude variant inline:

- `/lrh-session-id` runs `/lrh-session-id-claude`. It reports a pointer and
  writes nothing.
- `/lrh-export` runs `/lrh-export-claude`. It writes a durable private archive
  copy.

Call the variant directly when you already know the vendor or need its own
arguments. For every skill in both families, see the
[export and session-ID skills reference](../reference/export-and-session-id-skills.md).

## When to use this

Export a session only when you need a durable private capture of it, for
example:

- a design or implementation session whose reasoning may matter later;
- a review-response or closeout session with useful command and validation
  context;
- a dogfood session that demonstrates an LRH workflow.

Do not export conversations just because they exist. Raw exports can contain
private text, credentials, local paths, unpublished design details, and stale AI
claims. Treat them as private context until selected content is reviewed and
promoted into a separate LRH artifact.

## Report the session pointer without exporting

If you only need the pointer for an execution record or closeout, run:

```text
/lrh-session-id
```

or, naming the vendor:

```text
/lrh-session-id-claude
```

The Claude variant wraps `lrh conversation current-claude-session-id` and the
Claude desktop app's session tools. It reports:

```yaml
session_transcript: claude-app:<host-uuid-stem>
```

It also reports the session title, branch, PR, and whether a child-id alias can
be recorded with `lrh prompt record-session-alias`. It never exports, reads, or
prints transcript content, so `/lrh-closeout`, `/lrh-land`, and
`/lrh-implement` call it on their own. You can pass a host session id, PR
number, PR URL, or branch to resolve a session other than the current one.

## Archive the current session

Run:

```text
/lrh-export
```

or, naming the vendor:

```text
/lrh-export-claude
```

With no discovery flag, the skill exports the session it is running in. To
pick another session, supply exactly one of `--transcript-path PATH`,
`--session-id ID`, or `--latest` (the most recent transcript for this project).

The skill wraps `lrh conversation export-claude-session`. The exporter prints
the export's destination and a `Source transcript: <path>` line; the skill then
verifies the export against that source transcript, which also checks the
recorded SHA-256:

```bash
lrh conversation inspect-export "$EXPORT_PATH" --source "$SOURCE_TRANSCRIPT"
```

It reports metadata only: paths, privacy, sensitivity, warnings, and
statistics. It does not print transcript body text.

### Where the export goes

When `--out` is omitted, the export is written to the durable private session
archive at `<archive_root>/claude/exports/YYYY/MM/<session-id>.md`. The archive
root resolves as `--archive-root`, then `LRH_SESSION_ARCHIVE_ROOT`, then
`~/.local/share/lrh/session-archive`. The archive is permanent, not a
self-cleaning temporary file.

### Confirm gate

Because the archive is permanent, the skill decides whether to ask before
writing:

- **You typed the command** (`/lrh-export` or `/lrh-export-claude`): the skill
  states the session and destination, then proceeds without waiting.
- **The agent offered it, or another skill chained it:** the skill waits for
  your explicit confirmation.
- **`--force`** (overwrite an existing export): the skill always waits for
  confirmation, however the command arrived.

If the signal is unclear, the skill treats the call as model-initiated and
waits.

## Use the CLI directly

Choose the export path yourself so the inspector can find it, and keep it
outside the Git worktree:

```bash
umask 077
PRIVATE_DIR="<a private directory outside the Git worktree>"
mkdir -p "$PRIVATE_DIR"
EXPORT_PATH="$PRIVATE_DIR/claude-export.md"
lrh conversation export-claude-session --current --out "$EXPORT_PATH"
```

Copy the path from the exporter's `Source transcript:` line, then inspect the
export against it:

```bash
SOURCE_TRANSCRIPT="<path from the Source transcript: line>"
lrh conversation inspect-export "$EXPORT_PATH" --source "$SOURCE_TRANSCRIPT" --format text
```

See the [`lrh conversation` CLI reference](../reference/cli/conversation.md)
for exact options, defaults, and exit behavior.

## Keep exports private

Keep exports outside the project Git worktree unless a separate reviewed
workflow has produced a sanitized committed artifact. Before sharing or
promoting any content from an export:

1. Review for secrets, tokens, private URLs, customer data, personal data, and
   proprietary text.
2. Preserve the distinction between human instructions, AI output, and verified
   evidence.
3. Promote only the reviewed claim or excerpt into the target LRH artifact.

Use `lrh conversation inspect-export` for routine checks. Avoid `cat`, `head`,
`tail`, `sed`, and pagers on export files: transcript text can begin right
after the frontmatter.

## Related docs

- [Export and session-ID skills reference](../reference/export-and-session-id-skills.md)
- [Export Codex conversations](codex_export.md)
- [Export Antigravity conversations](antigravity_export.md)
- [Open an agent session from a pointer](session_deep_links.md)
- [Conversation capture options](conversation-capture-options.md)

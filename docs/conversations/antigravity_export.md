# Export Antigravity conversations

Use this guide when a Google Antigravity conversation has context worth keeping
as a private, non-authoritative transcript for later review, or when a closeout
or execution record needs the conversation's `session_transcript:` pointer.

Start from the dispatchers. They detect that the session is an Antigravity
conversation and run the Antigravity variant inline:

- `/lrh-session-id` runs `/lrh-session-id-antigravity`. It reports a pointer
  and writes nothing.
- `/lrh-export` runs `/lrh-export-antigravity`. It writes a durable private
  archive copy.

Call the variant directly when you already know the vendor or need its own
arguments. For every skill in both families, see the
[export and session-ID skills reference](../reference/export-and-session-id-skills.md).

## When to use this

Export a conversation only when you need a durable private capture of it, such
as a design, review-response, closeout, or dogfood session whose reasoning may
matter later.

Do not export conversations just because they exist. Raw exports can contain
private text, credentials, local paths, unpublished design details, and stale AI
claims. Treat them as private context until selected content is reviewed and
promoted into a separate LRH artifact.

## Report the conversation pointer without exporting

If you only need the pointer for an execution record or closeout, run:

```text
/lrh-session-id
```

or, naming the vendor:

```text
/lrh-session-id-antigravity [CONVERSATION_ID]
```

The Antigravity variant wraps
`lrh conversation current-antigravity-conversation-id`. It resolves the
conversation from an explicit argument, then from the
`ANTIGRAVITY_CONVERSATION_ID` environment variable. It reports:

```yaml
session_transcript: antigravity-app:<id>
```

The id is the Antigravity conversation id. It is not an export attempt id,
archive directory, transcript path, or timestamp. When the conversation cannot
be determined, the skill reports `session_transcript: pending` instead of
guessing; you can then pass an id, or ask it to discover the most recent
conversation with `--latest`. It never exports, reads, or prints transcript
content.

## Archive a conversation

Run:

```text
/lrh-export antigravity --latest
```

or, naming the vendor:

```text
/lrh-export-antigravity --latest
```

Supply exactly one discovery flag:

- `--conversation-id ID` — a specific conversation;
- `--transcript-path PATH` — an explicit transcript JSONL file, usually under
  `~/.gemini/antigravity/brain/<id>/.system_generated/logs/`;
- `--latest` — the most recently modified transcript.

The skill wraps `lrh conversation export-antigravity-session`, then verifies
the result with `lrh conversation inspect-export`, passing the source
transcript as `--source` so the recorded SHA-256 is checked too. It reports
metadata only and does not print transcript body text.

### Where the export goes

When `--out` is omitted, the export is written to the durable private session
archive at `<archive_root>/antigravity/exports/YYYY/MM/<session-id>.md`. The
archive root resolves as `--archive-root`, then `LRH_SESSION_ARCHIVE_ROOT`,
then `~/.local/share/lrh/session-archive`. The archive is permanent, not a
self-cleaning temporary file.

### Confirm gate

The Antigravity export uses the same rule as the Claude export:

- **You typed the command** (`/lrh-export`, `/lrh-export-antigravity`, or the
  deprecated alias `/lrh-antigravity-export`): the skill states the transcript
  and destination, then proceeds without waiting.
- **The agent offered it, or another skill chained it:** the skill waits for
  your explicit confirmation.
- **`--force`** (overwrite an existing export): the skill always waits for
  confirmation, however the command arrived.

If the signal is unclear, the skill treats the call as model-initiated and
waits.

## Use the CLI directly

Name both the transcript and the export path yourself, so the inspector can
find the export and verify it against its source. Keep the export outside the
Git worktree:

```bash
umask 077
PRIVATE_DIR="<a private directory outside the Git worktree>"
mkdir -p "$PRIVATE_DIR"
TRANSCRIPT_PATH="$HOME/.gemini/antigravity/brain/<conversation-id>/.system_generated/logs/transcript.jsonl"
EXPORT_PATH="$PRIVATE_DIR/antigravity-export.md"
lrh conversation export-antigravity-session \
  --transcript-path "$TRANSCRIPT_PATH" \
  --out "$EXPORT_PATH"
lrh conversation inspect-export "$EXPORT_PATH" --source "$TRANSCRIPT_PATH" --format text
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
- [Export Claude Code conversations](claude_export.md)
- [Export Codex conversations](codex_export.md)
- [Conversation capture options](conversation-capture-options.md)

# Export and session-ID skills

This page lists every LRH skill in the export and session-ID families: the two
dispatchers, their per-vendor variants, and the deprecated stubs. The design is
recorded in
[`PROP-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES`](../../project/design/proposals/proposed/lrh-export-session-id-skill-families/00_proposal.md).

For step-by-step use, see the how-tos:

- [Export Claude Code conversations](../conversations/claude_export.md)
- [Export Codex conversations](../conversations/codex_export.md)
- [Export Antigravity conversations](../conversations/antigravity_export.md)

## How the families fit together

- **Session-ID skills** report an LRH `session_transcript:` pointer for a
  session. They are metadata-only: they never export, read, or print
  transcript content, and they write nothing, so other skills may call them
  without asking. Today `/lrh-closeout`, `/lrh-land`, and `/lrh-implement`
  call `/lrh-session-id-claude`.
- **Export skills** write a durable private Markdown copy of a transcript,
  verify it with `lrh conversation inspect-export`, and report metadata only.
  They run only on an explicit user request, never proactively.
- **Dispatchers** (`/lrh-session-id`, `/lrh-export`) detect the vendor and run
  the matching variant's steps inline. A leading `claude`, `codex`, or
  `antigravity` argument names the vendor; any further arguments pass through
  to the variant. A dispatcher adds no write step, archive default, or confirm
  gate of its own: the variant's rules apply unchanged.

## Session-ID skills

| Skill | Kind | Wraps | Invocation rule | Writes | Pointer format |
| --- | --- | --- | --- | --- | --- |
| `/lrh-session-id` | Dispatcher | The matching `/lrh-session-id-<vendor>` variant | User, or another skill | Nothing | The variant's format |
| `/lrh-session-id-claude` | Claude variant | `lrh conversation current-claude-session-id`, plus the Claude desktop app's session tools | User, or another skill; `/lrh-closeout`, `/lrh-land`, and `/lrh-implement` call it | Nothing | `claude-app:<host-uuid-stem>` |
| `/lrh-session-id-codex` | Codex variant | `lrh conversation current-codex-thread-id` | User, or another skill | Nothing | `codex-app:<thread-id>` |
| `/lrh-session-id-antigravity` | Antigravity variant | `lrh conversation current-antigravity-conversation-id` | User, or another skill | Nothing | `antigravity-app:<conversation-id>` |

When the session cannot be determined, the Claude and Antigravity variants
report `session_transcript: pending` instead of guessing. The Codex variant
stops and asks the user for the thread id.

`/lrh-session-id-claude` also reports the session title, branch, PR, and
whether a child-id alias can be recorded with
`lrh prompt record-session-alias`.

## Export skills

All export variants default to LRH's durable private session archive. The
archive root resolves as `--archive-root`, then `LRH_SESSION_ARCHIVE_ROOT`, then
`~/.local/share/lrh/session-archive`.

| Skill | Kind | Wraps | Invocation rule | Archive default | Confirm gate | Session pointer |
| --- | --- | --- | --- | --- | --- | --- |
| `/lrh-export` | Dispatcher | The matching `/lrh-export-<vendor>` variant | Explicit user request only | The variant's default | The variant's gate. A typed `/lrh-export` counts as a typed invocation of the variant. | Not reported; use `/lrh-session-id` |
| `/lrh-export-claude` | Claude variant | `lrh conversation export-claude-session` | Explicit user request only | `<archive_root>/claude/exports/YYYY/MM/<session-id>.md`, or `--out` | Typed: proceeds after stating source and destination. Model-initiated or unclear: waits. `--force`: always waits. | Not reported; use `/lrh-session-id-claude` |
| `/lrh-export-codex` | Codex variant | `lrh conversation archive-codex-thread` | Explicit user request only | `<archive_root>/codex/exports/YYYY/MM/<export-dir>/export.md` (a fresh directory per run, with `raw.json` and `attempt.json`), or `--scratch` for an ephemeral capture | Waits unless the user's own message this turn explicitly requested this export. An ambient `CODEX_THREAD_ID` is not enough. No `--force`; never overwrites. | Not reported; use `/lrh-session-id-codex` |
| `/lrh-export-antigravity` | Antigravity variant | `lrh conversation export-antigravity-session` | Explicit user request only | `<archive_root>/antigravity/exports/YYYY/MM/<session-id>.md`, or `--out` | Same as Claude: typed proceeds, model-initiated or unclear waits, `--force` always waits. | Not reported; use `/lrh-session-id-antigravity` |

Every export variant verifies its artifact with
`lrh conversation inspect-export`, which inspects Claude, Codex, and
Antigravity exports without printing transcript content. Export skills do not
report a `session_transcript:` pointer; run the matching session-ID skill when
a record needs one.

## Deprecated stubs

These names still install so that existing habits keep working. Each one runs
its replacement with the same arguments; if the replacement is not installed,
it tells the user to run `lrh skills install`. Do not select them for new work.

| Skill | Replacement | Notes |
| --- | --- | --- |
| `/lrh-codex-session` | `/lrh-session-id-codex` | Stub only; hands off with the same arguments. |
| `/lrh-codex-export` | `/lrh-export-codex` | Stub only; hands off with the same arguments. |
| `/lrh-antigravity-export` | `/lrh-export-antigravity` | Stub only; hands off with the same arguments. A typed `/lrh-antigravity-export` still counts as a typed invocation for the Antigravity confirm gate. |

## Related reference

- [`lrh conversation` CLI reference](cli/conversation.md) — exact options,
  defaults, and exit behavior for the commands these skills wrap.
- [Open an agent session from a pointer](../conversations/session_deep_links.md)
  — turn a `claude-app:` or `codex-app:` pointer into a deep link.

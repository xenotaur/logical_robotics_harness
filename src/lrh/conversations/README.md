# LRH conversations

This package contains small, reusable helpers for conversation import and
analysis workflows.

## Sensitivity scanner

`lrh.conversations.sensitivity` provides a local deterministic heuristic scanner
for flagging potential sensitive content in conversation transcripts. It is a
safety rail only: it does not certify that content is safe to publish, does not
redact source text, and public export should still require human review.

## ChatGPT PDF import

`lrh.conversations.pdf_import` provides the first local, dependency-free
ChatGPT browser-PDF transcript conversion helper and backs the
`lrh conversation convert-pdf INPUT.pdf --out OUTPUT.md` CLI command. It
preflights local PDF files,
rejects trailer-declared encryption, extracts simple text-layer `Tj` and `TJ`
operands with PDF string-escape handling, writes private-by-default Markdown
frontmatter, and runs the local sensitivity scanner unless disabled. The
extractor is not OCR and reports warnings when page count or turn boundaries are
uncertain.

## Codex file export

`lrh.conversations.codex_file_export` converts an explicit local Codex
transcript/source text file into a private, non-authoritative Markdown artifact
with `ConversationExportManifest` frontmatter. It backs the
`lrh conversation convert-codex-file INPUT --out OUTPUT.md` CLI command. The
adapter is intentionally file-based: callers provide the source and output
paths, output is rejected if it collides with the source even under `--force`,
and no undocumented Codex app storage internals are inspected.

## Codex export inspection

`lrh.conversations.export_inspector` inspects those Markdown export artifacts
without promoting transcript text into LRH project state. It validates
`ConversationExportManifest` frontmatter, recomputes artifact body statistics,
optionally checks an explicit source file's SHA-256 digest, and formats
metadata-only text or JSON reports. Default output is designed for terminal and
CI use: it reports statuses, counts, hashes, warnings, and diagnostics without
printing raw transcript body, snippets, or message text.

## Session deep links

`lrh.conversations.deeplink` turns a session pointer (`claude-app:`,
`codex-app:`) into a vendor-app link with the pure function `link_for(pointer)`,
which returns `None` for any pointer without a known route. It backs
`lrh sessions deeplink POINTER`. Every route lives in `session_links.json`, the
single definition that also carries the accept and reject test examples and that
the LRH Console shell allowlist (Rust) embeds at compile time. Both sides share
one set of route shapes and test vectors; they are separate implementations, so
edge handling can still differ (the Rust side compares a case-normalized scheme,
its URL parser drops leading and trailing spaces and C0 controls, and embedded
tab, CR or LF, before the check, and it validates the definition more strictly).

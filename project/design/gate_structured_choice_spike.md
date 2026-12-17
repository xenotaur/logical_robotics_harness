# Spike: structured-choice input in Codex and Antigravity

Status: spike note for `WI-GATE-CONFIRM-RENDERING` (Required Change 3),
2026-12-17. It answers one question and implements nothing.

## Question

Do Codex and Antigravity give the *agent* a structured multiple-choice or
button input it can call, so an LRH render adapter could map a gate's declared
valid replies onto it, the way Claude Code offers `AskUserQuestion` and the
Claude desktop app offers its closing next-step box?

Three kinds of input were kept apart:

- (a) a tool the model calls with a question and fixed options, returning the
  user's choice;
- (b) a permission or approval prompt the client shows for a tool call, which
  the model does not control;
- (c) nothing.

Only (a) can carry a gate's replies.

## Findings

### Codex: yes, but only in Plan mode by default

- **Tool:** `request_user_input`, kind (a). It takes one to three questions.
  Each question has a short `header`, the `question` text, and `options`, a
  list of `{label, description}`. Options are required: the handler rejects a
  question with no options. Every question also gets a free-text "Other"
  answer.
  - Source: `openai/codex`, `codex-rs/core/src/tools/handlers/request_user_input_spec.rs`.
- **Mode limit:** the tool is available only in Plan mode.
  `allows_request_user_input()` is `matches!(self, Self::Plan)`.
  - Source: `codex-rs/protocol/src/config_types.rs`.
  - Verified directly against `master` on 2026-12-17. The latest release was
    `rust-v0.178.0` (2026-12-15).
  - A feature flag, `default_mode_request_user_input`, would enable the tool
    in Default mode, but it is marked under development and off by default.
    Source: `codex-rs/features/src/lib.rs`.
  - The tool does not appear in the published Codex docs, so this is
    source-level behavior, not a documented contract.
- **MCP elicitation:** supported. An MCP server can request form input with a
  schema, and the TUI shows single-choice enum fields as a select list.
  - Gated by `approval_policy.granular.mcp_elicitations`.
  - Sources: the Codex docs ("MCP server elicitation requests") and
    `codex-rs/tui/src/bottom_pane/mcp_server_elicitation.rs`.
  - The server controls this, not the model. A skill could use it only through
    an LRH-owned MCP server.

### Antigravity: documented, not re-verified here

- **Tool:** `ask_question`, described as "Ask multiple-choice questions",
  kind (a).
  - Arguments: `questions`, each with `question`, `options` and
    `is_multi_select`.
  - Source: antigravity.google docs, `hooks.md`, "Supported tools >
    Interaction and media", which lists it as a hook-matchable tool.
- **Where it works:**
  - The `/grill-me` page lists it on the App, CLI, IDE extensions and the
    Antigravity IDE. The App shows a card with options, an "Other" field and
    Skip and Submit buttons; the CLI shows a numbered list with a write-in
    choice.
  - The `/plan` page describes "interactive question prompts and structured
    options".
- **Not established:**
  - No page says a skill can direct the agent to call `ask_question` outside
    `/grill-me` and `/plan`. Its listing as an ordinary agent tool suggests
    it can, but that is unverified.
  - No page documents MCP elicitation for Antigravity.
- **Verification:** these Antigravity findings come from the spike's
  documentation read and were not re-run in this session. Re-check them before
  building on them.

## Verdict

Codex has a model-callable choice primitive close in shape to
`AskUserQuestion`, verified in source; Antigravity documents one, pending
re-check:

- each takes a question and a few labelled options;
- each always allows a free-text answer;
- that answer is the "stop and ask for guidance" path the gate-presentation
  rule requires.

So a render adapter is viable for Codex, and likely for Antigravity once the
re-check holds. Two limits shape it:

1. **Codex's tool only works in Plan mode** unless the user enables an
   under-development flag. A gate reached in Default mode still needs the
   listed-replies fallback in the closing text.
2. **Each platform has its own tool name.** The render adapters do not
   rewrite tool names inside prose, which is why
   `_shared/gate-presentation.md` names no platform tool beyond
   `AskUserQuestion` as an example. An adapter would add one sentence per
   target naming that target's tool, in each skill's Gate presentation
   section.

MCP elicitation is not a cross-platform route today: Antigravity's docs don't
mention it, and on Codex the server drives it, not the model.

## Follow-up

Drafted, not implemented: `WI-GATE-CHOICE-RENDER-ADAPTER`
(`project/work_items/proposed/`). It proposes per-target wording in the
installer's render adapters, with the Codex Plan-mode limit and the
unverified Antigravity points as open questions.

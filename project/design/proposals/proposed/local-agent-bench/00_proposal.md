---
id: "PROP-LOCAL-AGENT-BENCH"
type: "design_proposal"
title: "Local-agent bench: T1 toys with a browser UI and follow-up chat"
status: "proposed"
created_on: "2026-10-12"
updated_on: "2026-12-14"
implementation_status: "not_started"
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - "project/design/proposals/proposed/local-agent-dogfood/00_proposal.md"
  - "project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md"
  - "docs/reference/desktop-server-protocol.md"
---

# Local-agent bench: T1 toys with a browser UI and follow-up chat

## Summary

Give the owner a small local web UI, the **local-agent bench**, to run the T1
`brief` toy on a work item and ask follow-up questions about the same sources.
It runs as a separate, experimental loopback server with its own authentication,
not as routes in `lrh serve`, and keeps T1's authority unchanged: no tools, no
repository writes, local inference only. LRH Console work-item pages point to it.
This proposal is design only. Implementation waits for the owner's next
proceed/revise/stop decision on `WI-LOCAL-AGENT-001`, because the bench builds
on the toys that item is evaluating.

## Background / Motivation

The owner wants LRH Console to become a project browser that can (a) show the
planning tree, (b) run the local-model toys on a work item, and (c) support
follow-up chat, on a local model first and a pluggable backend later. Part (a)
fits the console's read-only charter and is captured as
`WI-LRH-CONSOLE-WORK-ITEM-BROWSER`. Parts (b) and (c) need a surface that can
start model calls, which the console deliberately cannot:

- `lrh serve` is read-only. Its request handler's `do_POST`, `do_PUT`,
  `do_DELETE`, `do_PATCH` and `do_OPTIONS` all return 405, and
  `_safe_capabilities` reports `agent_dispatch: False` and
  `external_network_calls: False` (both in `src/lrh/serve.py`; cited by name
  because the file changes often).
- It has no HTTP authentication and does not check the Host header
  (`docs/reference/desktop-server-protocol.md:334-345`), and standalone it uses a
  fixed port, 8765 (`DEFAULT_PORT` in `serve.py`).
- The console proposal requires "a separate authorization/CSRF design" for any
  mutation interface (`lrh-console-local-dogfood/00_proposal.md:222-223`) and
  forbids secret tokens in URLs (`:218`).
- `experimental/` code must not be imported into `src/lrh/`
  (`experimental/README.md:11`).

On the toy side, the local-agent proposal names a T6 "Local workbench", says "a
local web workbench can precede a Mac app wrapper", and requires fresh design
review for later toys (`local-agent-dogfood/00_proposal.md:119,127-129`). The
bench is narrower than T6: T1's read-only authority with a UI and multi-turn
follow-ups, not T6's session, permission, and approval management.

Follow-up chat is cheap enough to be worth having. The toys' prompts put the
sources before the question (`ask_v2`, `brief_v2`), so later turns reuse
Ollama's prefix cache. A 2026-10-11 timing check measured about 130 s for a cold
call against 1-3 s for follow-ups (a 17.7k-token prompt, with the model kept
loaded).

## Prior Art Check

### Duplication search
- In-repo: No bench, chat, or authenticated local UI exists. Related: serve's
  `/workbench` (prompt/packet/report previews, no model calls), and the
  `experimental/local_agent/` CLI (`ask`, `brief`, single-prompt, with
  `run_ask` at `ask.py:368` and `run_brief` at `brief.py:174`).
- Sibling repos: None identified.
- External libraries: Open WebUI provides chat over Ollama, but it would bypass
  the T1 adapter's local-only checks (pinned model digest, loopback endpoint, no
  proxies or cloud models), LRH's tracked-file source packing and exclusions,
  and the private run records. Jupyter Server is prior art for the auth model,
  not a component.
- Recommendation: Proceed with a small purpose-built server that reuses the
  toys' modules.

### Demand search
- Work items: `WI-LRH-CONSOLE-WORK-ITEM-BROWSER` (resolved, PR #851) provides the
  page the bench is linked from. `WI-LRH-CONSOLE-DEEPLINK-HANDOFF` (resolved) is a
  complementary handoff to vendor agent apps, not a substitute.
- Proposals: `PROP-LOCAL-AGENT-DOGFOOD` T6 "Local workbench" (a broader rung;
  this proposal covers a narrower T1-authority slice of it).
- Backlog: No matching entries.
- Recommendation: No action; cross-reference both.

## Design Decisions

### 1. A separate experimental server, not routes in `lrh serve` or Tauri IPC

| Option | Verdict |
|---|---|
| Action routes in `lrh serve` | Rejected. Without authentication or a Host check, any web page could use CSRF or DNS rebinding to make it send repository content to a model. It also breaks the console's read-only charter and the no-import rule. |
| Actions over Tauri IPC to the supervisor's stdio pipe | Rejected for now. The channel can't be forged, but it works only in the app, its control messages are capped at 64 KiB and don't stream, each action needs Rust plumbing, and it loosens the pinned main-window `permissions: []` boundary (`apps/desktop/src-tauri/tests/capability_boundaries_test.rs`). |
| Separate loopback server | **Chosen.** All existing console boundaries stay as they are. It follows the local-agent proposal's "local web workbench" path, and its authority stays in experimental code. |

The bench lives in a new sibling directory, `experimental/local_bench/`. It
imports `experimental/local_agent/` modules and never edits them. It is named
"bench" because serve already owns `/workbench`.

### 2. Local-only authentication: Host allowlist and a per-launch secret sent as a header

- **Bind and Host:** bind `127.0.0.1` on an ephemeral port by default. Reject
  any request whose `Host` header is not `127.0.0.1:<port>` or
  `localhost:<port>` with 403. This defends against DNS rebinding; the 2018
  Transmission RPC flaw (CVE-2018-5702) is the canonical loopback example. The
  two names are two origins: the Origin check accepts both, and because
  `sessionStorage` does not cross origins or tabs, the secret is entered in
  each new tab, for whichever origin that tab uses.
- **No cookie.** Browser cookies are scoped to a host, not a port (RFC 6265).
  A cookie set by `127.0.0.1:<bench-port>` would also be sent to any other local
  server on `127.0.0.1`, which could capture it and replay it with forged
  headers. `SameSite=Strict` does not isolate loopback ports. The bench
  therefore never uses cookies for authentication.
- **Secret delivery:** generate a per-launch random secret and print it only on
  the bench's interactive terminal. The bench page asks for it once per tab and
  keeps it in `sessionStorage`. Web storage is scoped to the full origin, port
  included, so no other localhost origin can read it, and it ends with the tab.
  Every new tab therefore asks again, including each one opened from the
  console link. Whether to trade that friction for longer-lived storage is an
  open question.
  The secret never appears in a URL, a log file, a record, or an export. That
  rules out Jupyter's `?token=` links.
- **Console-rule exception:** the console proposal says no secret tokens in
  URLs, stdout logs, or exports (`lrh-console-local-dogfood/00_proposal.md:218`).
  Printing the secret once to the terminal that started the bench is a
  deliberate exception, so the owner can copy it. The bench does not log it,
  write it to its records, or print it again. If its stdout is redirected to a
  file or not attached to a terminal, it does not print the secret at all; it
  writes it to a user-only (mode 0600) file under its private store and prints
  that path instead.
- **Request checks:** the bench's own script sends the secret in a custom
  request header (for example `X-LRH-Bench-Secret`) on every API call, GET and
  POST alike, and every POST needs an `Origin` matching an allowed bench origin.
  On the API routes and `/auth/check`, a request carrying `Sec-Fetch-Site` (W3C
  Fetch Metadata) with any value other than `same-origin` is rejected. A request
  without that header is not rejected for its absence, following OWASP's
  fallback advice; it still needs the secret header and, for a POST, a matching
  `Origin`. The static page shell is exempt from this check, whatever the
  value: a typed URL arrives as `none`, and the link from `lrh serve` arrives
  as `same-site`, or as `cross-site` when the two servers use different
  loopback names (`localhost` vs `127.0.0.1`). The shell holds no repository
  content. A custom header cannot be added to a cross-origin request without a
  CORS preflight, and the bench answers
  none, so another loopback port (same-site but cross-origin) cannot call the
  API. These are the layered defenses in OWASP's CSRF Prevention Cheat Sheet.
- **Threat model limit:** the Host, Origin and Fetch Metadata checks defend
  against browsers. A non-browser process running as the same local user can
  forge all three headers, so against it the per-launch secret is the only
  defence. That secret is high-entropy, and it exists only on the bench's
  interactive terminal or, when stdout is not a terminal, in the mode-0600
  file in the bench's private store. A same-user process can read that file;
  OS-level isolation from same-user processes is out of scope, as it is for
  the toys.
- **Bootstrap:** `POST /auth/check` validates a pasted secret, with the same
  Host, Origin and Fetch Metadata checks and a constant-time comparison. It
  returns 204 or 403 and sets nothing. It is the only check a page makes before
  storing the secret; there is no session state to create.
- **Unauthenticated content:** none. The only unauthenticated responses are the
  static page shell and its script and styles, which hold no repository content.
  Work-item text, sources, and answers load only through authenticated API
  calls.
- **Page policy:** strict CSP (`default-src 'self'`, no inline script),
  `X-Frame-Options: DENY`, no CORS headers.

### 3. T1 authority, unchanged

Each model call keeps the toys' boundaries: tracked files read at a pinned
commit, the toys' exclusions and sensitivity handling, the toys' egress checks
(loopback endpoint, no proxies or redirects, pinned local model digest, refusal
of remote or cloud-tagged models), no tools, no repository or project writes, and
`think: false`. The bench adds UI and turn management, not capabilities.

### 4. Sessions with sources frozen at a commit; follow-ups append

- `GET /wi/<ID>` serves the static page shell; its data comes from the
  authenticated API below.
- `POST /wi/<ID>/brief` starts a session. It builds the source block once from
  the commit at session start, runs `brief`, and returns a session id.
- `POST /s/<sid>/ask` appends a turn. The prompt is the same system text and
  source block, then the prior turns, then the new question. That keeps the
  prefix byte-stable for the cache and needs no change to `ModelAdapter`, whose
  `ModelRequest` takes one prompt string (`model.py:42-51`).
- **One chat instruction header for every turn.** `brief_v2` puts its briefing
  rules and its required final `READINESS:` line before `{{CONTEXT}}`. Reusing
  it would tell every follow-up to produce a full briefing, and switching
  headers after the first turn would break the shared prefix. So the bench uses
  its own versioned header (for example `bench_chat_v1`) for every turn,
  including the opening brief: the header, then the source block, then the turn
  log, with the brief request as the first turn. The bench's first turn
  therefore shares no cache with CLI `brief` runs, but every later turn in a
  session reuses that session's prefix. Brief quality from this header is part
  of the bench's evaluation, not a claim about `brief_v2`.
- If the checkout moves, the page says the sources are stale and offers "Start a
  new session". It never refreshes sources silently inside a session.
- Per-session token budgets come from the toys' `settings.Budgets`. When the
  next turn would exceed the context budget, the bench says so and stops; it
  does not truncate silently.

### 5. Separate records so the WI-LOCAL-AGENT-001 evidence stays clean

Bench sessions are written to their own private store
(`~/.local/share/lrh/local-bench/` by default, outside Git), with the same
record shape, recovery, and pruning, but never into the T0/T1 store whose logs
inform the `WI-LOCAL-AGENT-001` decision. The bench has its own override
variable (for example `LRH_LOCAL_BENCH_STORE`) and never reads the toys'
`LRH_LOCAL_AGENT_STORE` (`settings.STORE_ENV_VAR`). If it reuses the recorder,
it passes its own root explicitly rather than calling the toys' default-root
helper. Records mark each turn's role and
prompt version (for example `bench_chat_v1`).

### 6. Console integration adds no authority

When a bench URL is configured, work-item pages from
`WI-LRH-CONSOLE-WORK-ITEM-BROWSER` (landed in PR #851) point to `/wi/<ID>`. The
pointer carries no secret.

- **In a browser** (`lrh serve` open in Chrome or Safari), it is an ordinary
  link that opens the bench in a new tab.
- **In LRH Console**, a link would do nothing. The shell treats loopback and
  `*.localhost` URLs as never external (`is_external_link`,
  `apps/desktop/src-tauri/src/shell.rs:487-512`), and `LinkHandoff::offer`
  (`shell.rs:545-555`) silently drops them, by design. Inside the app, the page
  therefore shows the bench URL as copyable text with a short note, not as a
  link.

A narrowly allowlisted loopback handoff in the shell (only the configured bench
origin, rate-limited, with shell tests) is possible later. It changes the
desktop boundary, so it needs its own design and work item. `_safe_capabilities`
and the desktop capability files do not change here.

## Non-Goals

- Do not modify `experimental/local_agent/`, `WI-LOCAL-AGENT-001`,
  `WS-LOCAL-AGENT-DOGFOOD`, or `PROP-LOCAL-AGENT-DOGFOOD`.
- Do not add tools, file reads beyond the toys' source packing, patches,
  repository writes, or command execution (T2+ authority).
- Do not add cloud or vendor backends. A backend registry and cloud adapters need
  their own design with a stricter egress policy: no medium-sensitivity
  findings, explicit opt-in per provider, and key handling. Vendor agent apps are
  agents, not completion endpoints; `WI-LRH-CONSOLE-DEEPLINK-HANDOFF` covers
  handing off to them.
- Do not have the desktop app supervise, embed, or authenticate the bench.
- Do not add routes, capabilities, or imports of `experimental/` to `lrh serve`
  or `src/lrh/`.
- Do not provide remote, multi-user, or public access.

## Implementation Plan

Design only until the gate below is met. After that, roughly one or two PRs, so
a single work item under `WS-LOCAL-AGENT-DOGFOOD` or a new small workstream,
chosen at that point.

| Step | Deliverable | Gate |
|---|---|---|
| 0 | This proposal reviewed. | Owner review of this PR. |
| 1 | `WI-LRH-CONSOLE-WORK-ITEM-BROWSER` landed (the link anchor). Done: PR #851. | Its own acceptance criteria. |
| 2 | Bench work item: server, auth, `brief` + follow-up sessions, separate store, tests (Host, Origin and API-route Fetch Metadata rejection; page-shell navigations with any `Sec-Fetch-Site` value still load; missing or wrong secret header on every API route; `/auth/check` sets no state; no cookie set anywhere; no repository content in unauthenticated responses; no secret in URLs, log files, records or exports, and none printed when stdout is not a terminal; egress checks still run on every call; stale-source detection). | The owner's next proceed decision on `WI-LOCAL-AGENT-001`, and an explicit owner go-ahead for the bench. |
| 3 | Config-gated bench pointer on the work-item browser: a link in a browser, copyable text in LRH Console. | Step 2 used on real work items. |
| Later | Backend registry and cloud adapters; desktop supervision; an allowlisted loopback handoff in the LRH Console shell. | Separate proposals or work items. |

## Open Questions

- Should the bench also run T0 `ask` on free questions, or only `brief`-rooted
  sessions on a work item?
- How should the console learn the bench URL: a serve flag, Meta settings, or a
  fixed documented default port?
- Does a follow-up turn get rated with the same one-key rating as toy runs, and
  should bench ratings feed any later toy decision?
- Secret re-entry: asking in every new tab is the safe default, since
  `sessionStorage` dies with the tab. Would `localStorage`, which is still
  origin-scoped and so still isolated from other ports, be acceptable for
  convenience? It outlives the tab and the bench process unless the bench
  rotates the secret on every launch, which it does.
- Context budget: cap total turns, or summarize earlier turns? The toys' budgets
  allow about 24k input tokens in a 32k context (`settings.Budgets`). With a
  roughly 17.7k-token source prompt, only a few follow-ups fit before the stop
  rule triggers, which limits how useful chat is. The current answer is to stop
  and start a new session. Revisit with usage evidence: a bench-specific budget,
  a larger `num_ctx`, or smaller source packs.

## Cross-References

- `project/design/proposals/proposed/local-agent-dogfood/00_proposal.md` (toy ladder, T6, Decision 3 egress)
- `project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md` (read-only charter, CSRF requirement, no secrets in URLs)
- `project/work_items/resolved/WI-LRH-CONSOLE-WORK-ITEM-BROWSER.md`
- `project/work_items/resolved/WI-LRH-CONSOLE-DEEPLINK-HANDOFF.md`
- `docs/reference/desktop-server-protocol.md` (no HTTP auth, no Host check)
- `experimental/local_agent/README.md` (Boundaries)
- External: OWASP CSRF Prevention Cheat Sheet; W3C Fetch Metadata Request Headers; CVE-2018-5702 (Transmission DNS rebinding); Jupyter Server security documentation.

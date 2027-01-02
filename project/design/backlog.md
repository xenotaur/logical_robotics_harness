# Design Backlog

Lightweight list of deferred ideas that are not yet ready for a formal
proposal or work item. Each entry should record what was noted, why it was
deferred, and where it came from so a future reader can act on it without
re-deriving context.

---

## Historical Meta CLI MVP gap: implement `lrh meta register`

**Noted:** 2026-08-23, while reconciling an earlier user-reported
`lrh meta register` "invalid choice" failure against the current
repository state. The historical gap was that the Meta CLI MVP's control
artifacts, docs, and acceptance criteria all described `lrh meta register`
as part of the first workspace-registry slice, but an earlier CLI snapshot
had only wired `meta init` and `meta list`. That created a design-to-code
mismatch at exactly the point where the workspace registry needed its first
write path.

**Idea:** Implement `lrh meta register` as the explicit registry write
surface for the meta-control-plane MVP. The command should create a durable
`projects/<directory_name>/project.toml` record with a stable `project_id`,
normalized locator fields, duplicate detection with `--force`, and
setup-state capture that distinguishes LRH-compatible repositories from
catalog-only entries. The implementation should stay aligned with the
workspace model in `project/design/meta_control_plane_mvp_spec.md`: the
workspace registry is authoritative for catalog metadata, while each
repository's own `project/` directory remains authoritative for project
state. Tests should cover CLI wiring, registration writes, duplicate
handling, URL/path normalization, and compatibility with the shared
workspace-resolution layer used by `meta init`, `meta list`, and `meta where`.

**Status:** Closed. This gap was resolved by the Meta CLI MVP work:
`project/work_items/resolved/WI-META-CLI-MVP.md` records the 2026-04-22
implementation of `lrh meta register` end-to-end and the 2026-04-23 follow-on
refinements for deterministic locator inference, GitHub tree URL handling,
and shared workspace resolution. Current docs and roadmap material now treat
`lrh meta register` as implemented behavior rather than deferred design.

**Related:** `project/design/meta_control_plane_mvp_spec.md`;
`project/roadmap/phase_02_runtime_and_workspace.md`;
`project/work_items/resolved/WI-META-CLI-MVP.md`;
`docs/reference/cli/meta.md`;
`docs/how-to/register-a-project-with-meta.md`;
`README.md`.

---

## Generalize conversation export manifests beyond Codex before `/lrh-export`

**Noted:** 2026-08-07, while reviewing Antigravity's draft conversation
exporter plan in PR #514 after landing the Codex app-server export design in
PR #510. The Antigravity plan correctly wants exported artifacts to identify
`source_tool: antigravity`, but LRH's current
`ConversationExportManifest` implementation is still Codex-specific: the module
describes private Codex exports, sets `KIND =
"lrh_codex_conversation_export"` and `SOURCE_TOOL_CODEX = "codex"`, and
validates `source_tool` as exactly Codex. That is fine for
`WI-CODEX-CONVERSATION-EXPORT-APP-SERVER`, whose immediate acceptance criteria
remain Codex-specific, but it becomes a design blocker for non-Codex exporters
and the later target-aware `/lrh-export` wrapper.

**Idea:** Add a follow-on design/work item after the Codex app-server exporter
lands and dogfoods: generalize the conversation export manifest and inspector
contract for multiple source tools. Decide whether the manifest `kind` stays
backward-compatible, becomes a more general `lrh_conversation_export`, or uses
schema-versioned compatibility rules. The resulting contract should support
`source_tool` values such as `codex`, `antigravity`, and future agent targets
without weakening the existing private-by-default,
`authority: non_authoritative_context`, sensitivity-scan, source-hash,
metadata-only inspection, and archive-viewer safety boundaries.

**Status:** Resolved — 2026-12-03, recorded by `WI-EXPORT-SESSION-ID-DOCS`.
The manifest precondition is met: `ConversationExportManifest` now accepts
every value in `SUPPORTED_SOURCE_TOOLS` (Codex, Antigravity, and Claude), with
a per-vendor `kind` (`lrh_codex_conversation_export`,
`lrh_antigravity_conversation_export`, `lrh_claude_conversation_export`), and
`lrh conversation inspect-export` inspects all three. The umbrella was designed
in
[`PROP-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES`](proposals/adopted/lrh-export-session-id-skill-families/00_proposal.md),
which shipped the `/lrh-export` and `/lrh-session-id` dispatchers and renamed
the per-vendor skills to the `lrh-export-<vendor>` and
`lrh-session-id-<vendor>` scheme (`WI-EXPORT-SKILL-FAMILY-RENAME`,
`WI-LRH-EXPORT-DISPATCHER`). User-facing docs are in
`docs/reference/export-and-session-id-skills.md`.

**Original status (2026-08-07):** Tracked, not yet designed. Do not block the
Codex-specific `export-codex-thread` implementation on this, but do not
implement umbrella `/lrh-export` or non-Codex export adapters on top of a
Codex-only manifest contract.

**Naming (added 2026-09-09, during `PROP-LRH-CLAUDE-CONVERSATION-EXPORTER`
design):** when this umbrella is finally designed, its own work should also
rename the shipped per-vendor skills to share its `/lrh-export` prefix —
`lrh-antigravity-export` → `lrh-export-antigravity` and
`lrh-codex-export` → `lrh-export-codex` — so the whole family reads as one
command with variants (`/lrh-export`, `/lrh-export-antigravity`,
`/lrh-export-codex`, `/lrh-export-claude`), matching the `export-<vendor>-*`
prefix the `lrh conversation` CLI subcommands already use
(`export-antigravity-session`, `export-codex-thread`, `export-claude-session`).
Do not do this rename as a standalone cosmetic PR before the umbrella itself
is designed — both already-shipped names are quoted verbatim in multiple
`status: resolved`/`adopted` documents, so the rename should land together
with the umbrella's own functional work, not ahead of it. The not-yet-shipped
Claude exporter skill already adopted the prefix name (`lrh-export-claude`)
up front, since nothing there was live yet to break.

**Related:** PR #510; PR #514; `src/lrh/conversations/export_manifest.py`;
`docs/reference/cli/conversation.md`;
`project/design/proposals/adopted/lrh-claude-conversation-exporter/00_proposal.md`;
`project/design/proposals/adopted/lrh-codex-app-server-conversation-export/00_proposal.md`;
`project/design/proposals/adopted/lrh-export-session-id-skill-families/00_proposal.md`;
`project/work_items/resolved/WI-CODEX-CONVERSATION-EXPORT-APP-SERVER.md`.

---

## `lrh request review_response` cannot surface a specific outdated-but-unresolved thread

**Noted:** 2026-08-01, during PR #453's confirm-fixes round (fixing
`/lrh-land` Step 4's loop-exit condition). Codex flagged (P2, thread
`PRRT_kwDOR7l1D86VlgLc`) that the PR's own fix — "loop back to Step 4 for
that thread" when `/lrh-confirm-fixes` surfaces a not-Clear-satisfied
outdated thread — doesn't actually work mechanically: Step 4 drives
through `lrh request review_response`, whose unresolved filter excludes
outdated threads (`src/lrh/integrations/github/formatters.py:31-40`,
`_matches_state`'s default branch requires `not is_resolved and not
is_outdated`). Re-invoking that command returns the same incomplete list
and cannot progress — the operator has to manually carry the thread's
content from Step 5's classification into the review-response triage
protocol by hand instead of relying on Step 4's automated fetch.

**Idea:** Give `lrh request review_response` a way to include one or more
specific outdated-but-unresolved threads explicitly — e.g. a
`--include-thread <thread-id>` flag, or a mode that accepts the
authoritative thread list — `lrh github threads --state all`, filtered
client-side to `isResolved == false` per `/lrh-confirm-fixes/SKILL.md`
Step 2 (the command itself does not filter) — as input instead of
re-deriving its own narrower list — so `/lrh-land` Step 4 can handle this
case mechanically instead of requiring a documented manual workaround.

**Status:** Closed 2026-08-07. Designed via `/lrh-design` on 2026-08-01
and filed as `PROP-OUTDATED-THREAD-RECOVERY`
(`project/design/proposals/proposed/outdated-thread-recovery/00_proposal.md`),
with two work items: `WI-REVIEW-RESPONSE-INCLUDE-THREAD` (the mechanical
`lrh request review_response` fix, PR #497) and
`WI-LRH-LAND-OUTDATED-THREAD-RECOVERY` (the governed `/lrh-land` Step 4/5
recovery flow, PR #511). Both are now `resolved/`, satisfying this
entry's own close condition. The governed recovery path — precondition
check against the run's stop-work condition, hard bucket-scoping to
Unaddressed/Partial/Problematic resolution, `--include-thread`
propagation into `/lrh-review-response`'s Step 2, and a same-run
continuation carve-out in that skill's Step 3 idempotence check — is
live in `/lrh-land` Step 5 and `/lrh-review-response` Step 3.

An earlier revision of this PR tried to solve the recovery path in prose
instead — a `/lrh-land` Step 5 exception letting the operator fix the
diff by hand and loop back without a hard stop. Seven Codex/Copilot
review rounds against that exception (2026-08-01) each found a genuine,
distinct problem with it, none of them noise:

- It could silently override the human's own Step-2-approved stop-work
  condition for the run (e.g. "any reviewer finding") — a P1 finding,
  since the exception declared itself "not a hard stop" without checking
  what the human had already asked to halt on.
- It lumped Ambiguous and Problematic-comment buckets in with the
  actionable ones, when `/lrh-confirm-fixes` Step 3's own taxonomy
  treats those two as non-actionable and reviewer-comment-may-be-wrong,
  respectively — auto-driving a code change to satisfy either risked an
  unnecessary or harmful edit.
- It didn't allow `/lrh-review-response`'s own feasibility check to
  reject the fix as inappropriate for the change.
- It told the operator to run `/lrh-review-response`'s "full protocol"
  for safeguards (confirm gate, validation, execution record), but that
  protocol's own Step 2 exits immediately on `Nothing to resolve:` for
  exactly this thread class — so following it literally would stop
  before ever reaching the safeguards the exception said to preserve.
- It required carrying `rerun_of` and treating a same-run invocation as
  implicitly pre-authorized against `/lrh-review-response` Step 3's own
  idempotence gate, which the exception's first draft didn't address.

Each fix was individually correct and narrowly scoped, but the pattern —
a mechanism needing a sixth and seventh patch, each surfacing a new edge
case — is itself the signal: this needs a proper design pass (explicit
governance-check ordering, taxonomy scoping, protocol integration) rather
than incremental prose patches under review pressure. The exception was
reverted rather than patched an eighth time; a future implementation of
this idea should design the full recovery path (not just the
`lrh request review_response` fetch gap above) before it reaches
`/lrh-land`'s `SKILL.md` again — ideally via `/lrh-design` given the
number of interacting constraints (stop-work-condition governance,
confirm-fixes' taxonomy, review-response's own gates) a purely prose fix
kept failing to get right in one pass.

**Related:**
`src/lrh/skills/lrh-land/SKILL.md` (Step 4/Step 5);
`src/lrh/skills/lrh-review-response/SKILL.md`;
`src/lrh/skills/lrh-confirm-fixes/SKILL.md` (Step 3 taxonomy, Step 5's
"offer `/lrh-review-response`" note);
`src/lrh/integrations/github/formatters.py` (`_matches_state`);
`src/lrh/assist/request_service.py` (`review_response` template branch);
PR #453 review threads `PRRT_kwDOR7l1D86Vl6Hq` (P1, stop-work condition),
`PRRT_kwDOR7l1D86Vl6Hs` (feasibility rejection), and the suppressed
Copilot comment on `src/lrh/skills/lrh-land/SKILL.md:188` (Step 2
short-circuit).

---

## Idempotence cross-PR discovery doesn't fail closed on fetch errors

**Noted:** 2026-07-30, during PR #441 review (round 6), while hardening
the idempotence-check's cross-PR discovery logic in `lrh-proposal`,
`lrh-work-item`, and `lrh-workstream`.

**Idea:** The cross-PR search's `gh pr list` and `git fetch` calls all
suppress stderr (`2>/dev/null`) and never check exit status. This is
deliberate for the common case — a nonzero exit with no output legitimately
means "no prior record" — but it can't currently distinguish that from a
genuine failure: an auth problem, a network blip, or a missing/unreachable
ref. If `gh pr list` fails outright, the loop silently processes zero PRs
(as if none were open) rather than reporting the failure. If a `git fetch`
into `refs/remotes/pr/<N>` fails (e.g. transient network issue) after a
previous successful fetch already populated that ref, the subsequent
`ls-tree` silently scans the **stale** cached ref instead of the current
PR state — the same kind of staleness the round-2 fix already addressed
for force-pushes, but from a different cause (fetch failure vs. rejected
non-fast-forward). Either failure mode can make the skill wrongly report
"no prior record" (creating a duplicate) or act on outdated information.

**Status:** Deferred — properly fixing this means adding explicit exit-status
checks and distinct error handling to `gh pr list` and each `git fetch` in
the pipeline, then deciding what "abort and report" looks like inside a
pipeline that's currently written as a single composed shell block (not
just one command) — a real design question, not a one-line patch, and this
PR (round 6) already fixed a correctness bug (PR-inheritance false-tagging),
a staleness bug (force-push), and a chronology bug (local-time filenames)
in the same pipeline. Revisit alongside, or as part of, item 4 already
covering incomplete failure semantics in this same discovery logic (see
"Idempotence-check refinements deferred from PR #438" below).

**Related:** harness PR #441 (round 6, Codex);
`src/lrh/skills/lrh-proposal/SKILL.md`,
`src/lrh/skills/lrh-work-item/SKILL.md`,
`src/lrh/skills/lrh-workstream/SKILL.md` (Step 4, cross-PR discovery) and
their `references/execution-record.md` mirrors.

---

## Execution-record filename timestamps use local time, not UTC

**Noted:** 2026-07-30, during PR #441 review (round 5), while fixing the
idempotence-check's cross-PR/rerun-detection logic in `lrh-proposal`,
`lrh-work-item`, and `lrh-workstream`.

**Idea:** `src/lrh/prompt_workflow.py:299` generates the timestamp prefix
used in execution-record filenames (and in minted `PROMPT(...)[<timestamp>]`
IDs) via `datetime.datetime.now(datetime.timezone.utc).astimezone()` —
this converts to the **local system timezone** before formatting with
`strftime`. Two machines (or one machine across a DST change) in
different UTC offsets can therefore produce filenames whose lexicographic
order does not match true chronological order: a record created at local
`09:00-04:00` (`13:00 UTC`) sorts *before* one created at local
`12:00+00:00` (`12:00 UTC`), even though the first is chronologically
later. Every place in this codebase that relies on "sort filenames, take
the last line, that's the most recent record" (PR #438's and PR #441's
idempotence checks in `lrh-proposal`/`lrh-work-item`/`lrh-workstream`/
`lrh-review-response`, at minimum) inherits this gap.

PR #441 worked around this locally by reading each surviving match's
`created_at:` frontmatter field and comparing actual timestamps instead
of trusting filename order, rather than fixing the root cause. The root
fix is in `src/lrh/prompt_workflow.py`: generate the timestamp prefix from
UTC (`datetime.datetime.now(datetime.timezone.utc)`, no `.astimezone()`)
instead of local time, so filenames — and therefore simple lexicographic
sort — are chronologically correct again everywhere they're relied on.

**Status:** Deferred — this is real Python source code in the CLI
(`lrh prompt label` / `record-execution`), not skill documentation, with
its own test suite and behavior-change implications (existing execution
records already carry local-time-based filenames and IDs; a UTC change
would only affect newly-created ones, but worth confirming no code
assumes the two are always in the same timezone). Out of scope for a
skills-only follow-up PR. Revisit as its own work item.

**Related:** `src/lrh/prompt_workflow.py:299` (and `:64`, the
`timestamp_for_file` sibling); harness PR #441 (round 5, Codex);
`src/lrh/skills/lrh-proposal/SKILL.md`,
`src/lrh/skills/lrh-work-item/SKILL.md`,
`src/lrh/skills/lrh-workstream/SKILL.md`,
`src/lrh/skills/lrh-review-response/SKILL.md` (all rely on filename order
for "most recent match" selection; PR #441 patched the `created_at`
comparison locally in the first three but the root cause remains).

---

## Idempotence-check refinements deferred from PR #438 (follow-up PR)

**Noted:** 2026-07-30, during PR #438's 6th automated review round, after
5 prior rounds had already narrowed the same `find`-by-slug idempotence
check in `lrh-proposal`/`lrh-work-item`/`lrh-workstream` (Step 4 +
`references/execution-record.md`, 6 locations) through several genuine
edge-case fixes (undefined placeholder, substring-match false positive,
missing-directory error, status-blind blocking, missing `--rerun-of`
propagation, ambiguous match selection).

**Idea — two remaining known gaps, deferred by explicit user decision
rather than fixed inline to avoid further scope creep on PR #438:**

1. **Cross-status `rerun_of` precedence (Codex, round 6).** When matches
   span mixed statuses — e.g. an older `landed` record plus a newer
   `failed` rerun of the same slug — the current logic blocks correctly
   (any `landed`/`in_progress` match blocks) but then retains *that*
   blocking match's `execution_id` for `--rerun-of`, not necessarily the
   most recent attempt overall. The new record's `rerun_of` can end up
   pointing at an older run instead of the immediately preceding one.
   Properly fixing this means restructuring the two-bucket
   (blocking-status vs. non-blocking-status) logic into a single
   most-recent-by-timestamp selection that then determines block/no-block
   from that record's status — a real redesign, not a one-line patch,
   replicated across 6 locations.

2. **`find` exit status on a missing `AD_HOC/` directory (Copilot,
   recurring low-confidence, rounds 4, 6, and 7).** `2>/dev/null`
   suppresses the error message but not `find`'s non-zero exit status when
   `project/executions/AD_HOC/` doesn't exist yet; an error-stopping
   runner could treat that as a failure. Copilot also suggested sorting
   the `find` output so "most recent match" selection (used throughout
   this idempotence check) is deterministic rather than relying on
   filesystem iteration order.

3. **Explicit-rerun branch-name collision (Codex, round 7).** When a user
   explicitly reruns a matched `in_progress` record that's still on its
   original feature branch, Step 6's `git checkout -b
   <username>/<type>/<slug>` uses the same deterministic branch name as
   the original attempt and fails with `fatal: a branch named ... already
   exists`, blocking the rerun before it reaches Step 10. Needs a decision
   on whether reruns reuse the existing branch or create a suffixed one
   that still carries the prior record forward for `rerun_of`.

4. **`find` only searches the current working tree (Codex, round 8).** If
   a prior `in_progress` record exists only on its own open PR branch and
   a new invocation starts from `main` or a fresh checkout, the `find`
   search reports no match — it never looks at other local or remote
   branches. The workflow then mints an unlinked duplicate record, which
   can later collide with the same deterministic branch name (item 3) or
   push conflict. Needs a decision on whether to query relevant PR/remote
   branches, or require checking out the active branch first, before
   concluding no prior run exists.

5. **`lrh-review-response` and `lrh-confirm-fixes` predate the invariant
   and don't meet it (Codex, PR #440 review).** Both use the same idea
   (filename-slug search before minting, to catch a rerun `check-execution`
   alone can't) with the same earlier, less complete glob: a broader
   substring match (`find ... -name "*<UPPER_SLUG>*.md"`) instead of the
   trailing-segment anchor `DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT` makes
   authoritative. `src/lrh/skills/lrh-review-response/SKILL.md:122-131` additionally has
   no per-match `status:` inspection before blocking — it stops on *any*
   match unconditionally, including `failed`/`reverted`/`superseded` ones
   that shouldn't block; `lrh-confirm-fixes/SKILL.md:180-181`'s
   status-handling deviation itself is fine and deliberate (Decision 12 —
   see the decision record), only its glob needs anchoring. Bring both up
   to the invariant: anchor the glob in each; add the status-handling
   branch to `lrh-review-response` (matching
   `lrh-proposal`/`lrh-work-item`/`lrh-workstream`, not `lrh-confirm-fixes`'s
   deliberately different warning-only behavior); and (once item 1 is
   resolved) the same `rerun_of` precedence logic where applicable.

**Status:** Resolved — 2026-07-30, all five items fixed in the follow-up
PR this entry called for. Items 1–4 resolved together in `lrh-proposal`,
`lrh-work-item`, and `lrh-workstream`: replaced the two-bucket
blocking-vs-non-blocking logic with a single most-recent-by-timestamp
match selection (resolves item 1's precedence question and removes the
need to ask the user to disambiguate multiple matches); added `| sort` to
every glob plus an explicit note that a nonzero exit with no output means
no prior record (item 2); added a branch-existence check + reuse at
branch-creation time for explicit reruns (item 3); added a second search
over open PRs' remote branches alongside the current-checkout `find`
(item 4). Item 5: anchored the glob in both `lrh-review-response` and
`lrh-confirm-fixes`; added the missing per-match status-handling branch to
`lrh-review-response` (it previously blocked on any match
unconditionally); left `lrh-confirm-fixes`'s status-handling untouched
(Decision 12 — correct and deliberate, only its glob needed anchoring).
Neither skill needed items 3/4's branch-reuse or cross-PR search — both
operate on an already-checked-out PR branch rather than creating a new
one.

**Noticed but not fixed:** `lrh-review-response/SKILL.md` Step 7 has a
separate unanchored substring `find` used for `rerun_of` *attribution*
(finding the primary record to link back to) — a different search than
the Step 3 idempotence check this entry covers, lower risk
(misattribution, not a false block), and not part of this entry's
original five items. Flagged in the resolving PR's execution record
rather than fixed inline.

**Related:** harness PR #438 (rounds 4, 6, and 7); harness PR #440 (item 5);
`src/lrh/skills/lrh-proposal/SKILL.md`,
`src/lrh/skills/lrh-work-item/SKILL.md`,
`src/lrh/skills/lrh-workstream/SKILL.md` (Step 4, idempotence check) and
their `references/execution-record.md` mirrors;
`src/lrh/skills/lrh-review-response/SKILL.md` Step 3 and
`src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 3 (item 5's targets);
"Filename-slug idempotence search drives blocking, contrary to
`PROMPTS.md`" entry below.

---

## Filename-slug idempotence search drives blocking, contrary to `PROMPTS.md`

**Noted:** 2026-07-29, during PR #438 review (fixing bugs in `lrh-closeout`,
`lrh-proposal`, `lrh-work-item`, `lrh-workstream` surfaced by Taurcode's
downstream resync of these skills).

**Idea:** `PROMPTS.md`'s "Soft idempotence before execution" section is
explicit: "Exploratory search results can provide useful context for
discovery, auditing, and debugging, but they should not by themselves drive
blocking or rerun decisions" — only an exact structured `prompt_id` lookup
(`lrh prompt check-execution`) is authoritative for blocking. But
`lrh-proposal`, `lrh-work-item`, and `lrh-workstream` (added in PR #438,
addressing a Codex finding that `lrh prompt label` always mints a fresh
timestamped ID so `check-execution` alone can't catch a rerun) search
`project/executions/AD_HOC/` by filename-slug match *before* minting, and
that filename match itself drives a stop-and-report block on
`in_progress`/`landed` records. This is not a new pattern invented for PR
#438 — it was copied from the pre-existing, already-merged
`lrh-review-response/SKILL.md:122-131`, which does the identical
"find by filename slug → stop and report" thing and was cited as the
precedent to follow. So either that existing skill already violates the
`PROMPTS.md` rule and it's gone unnoticed, or there's an implicit accepted
exception for this specific pre-mint case that the general rule doesn't
anticipate.

Resolving this properly means deciding, then applying consistently across
all four skills (`lrh-review-response` included): should filename-slug
discovery ever be blocking, or should it always be presented as
context/confirmation-request only (per the literal `PROMPTS.md` rule)? That
is a design decision bigger than a single-PR bug fix, and touching
`lrh-review-response` was out of scope for PR #438.

**Status:** Resolved — 2026-07-30, promoted to
`DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT`
(`project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md`).
Revisited three options: (1) codify the exception in `PROMPTS.md` — the
exact-ID lookup mechanism genuinely cannot answer "has this slug run
before" since no ID exists yet to look up, so filename-slug search isn't
the same kind of thing as the fuzzy/heuristic discovery the original rule
was warning about; (2) make slug discovery non-blocking everywhere,
literally complying with the old wording, at the cost of turning every
rerun path interactive; (3) build a real CLI mechanism (e.g.
`check-execution --slug`) so slug-based duplicate detection becomes
genuinely authoritative tooling, not a hand-rolled `find` in prose —
touches the CLI, its tests, `PROMPTS.md`, and all 4 skills.

Went with **option 1**, but not as a single pass: an initial attempt to
write one universal status-handling matrix into `PROMPTS.md` was refined
across several PR #440 review rounds (undefined placeholder, substring
false positive, missing-directory error, status-blind blocking, missing
`rerun_of` propagation, ambiguous-match handling, a missed third copy of
the rule in `project/executions/README.md`) until review surfaced two
*structural* gaps rather than typos: `lrh-confirm-fixes` already
documents a deliberate deviation from this exact pattern (Decision 12 —
prior `_CONFIRM` records are warning-only, never blocking, since live
review-thread state changes between rounds), which the universal matrix
contradicted; and the `planned` status exists but fits none of the
matrix's buckets. Rather than keep expanding the matrix, `PROMPTS.md` now
states only an **invariant** (filename-slug-by-bucket search, matched to
the complete trailing segment, is authoritative for this narrow question)
and a **default** (explicitly labeled as such, not a mandate) — a skill
that deviates, or hits a status the default doesn't cover, documents its
own reason locally, the way `lrh-confirm-fixes` already does. Full
rationale, alternatives, and consequences are in the promoted decision
record, not restated here or in `PROMPTS.md` itself. No skill code
changed — `lrh-proposal`/`lrh-work-item`/`lrh-workstream` follow the
default, `lrh-confirm-fixes` deviates deliberately and needs no change,
`lrh-review-response` predates the default and is tracked as item 5 in
the "Idempotence-check refinements deferred from PR #438" entry above.

**Not done — revisit if this resurfaces:** option 3 (real CLI tooling for
slug-based duplicate detection) remains the more complete long-term fix.
See the decision record's "Revisit conditions" for the specific triggers.

**Related:** `PROMPTS.md` "Soft idempotence before execution" section
(now includes the "Pre-mint duplicate detection by slug" subsection);
`project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md`;
`src/lrh/skills/lrh-review-response/SKILL.md` Step 3;
`src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 3 (Decision 12);
`src/lrh/skills/lrh-proposal/SKILL.md`,
`src/lrh/skills/lrh-work-item/SKILL.md`,
`src/lrh/skills/lrh-workstream/SKILL.md` (Step 4, idempotence check);
harness PR #438; harness PR #440 (this resolution).

---

## Validator drift-check for synced skill references

**Noted:** 2026-06-30, during `WS-PRIOR-ART-CHECK` design session.

**Idea:** Extend `lrh validate` (or a small standalone script) to diff each
consuming skill's copy of a shared reference doc against the `_shared/`
master and fail on drift — replacing the comment-only sync convention
currently used for `prior-art-check.md` copies.

**Status:** Deferred — not in scope for `WS-PRIOR-ART-CHECK`. The current
approach is a header comment in each copy naming the master file. Revisit
if copies are observed drifting in practice.

Re-examined 2026-07-22 during a design review of the "Agent-specific
publication guidance" entry below, which initially cited section-header
wording differences between `review_response.md` and `review_protocol.md`
(`## 1) Triage` vs `## 1) Triage each reported comment/issue`, and
similarly for sections 4 and 5) as evidence this trigger had fired. A PR
#406 reviewer correctly flagged that this was a false premise: `git show
2300612:.../review_response.md` and `.../review_protocol.md` show those
exact header differences already present when the two files were first
introduced, well before PR #405 — and PR #405's diff (`9b3010b`) never
touched the headings. That is a preexisting, apparently intentional
stylistic difference, not post-sync drift; the trigger has not fired.

What PR #405 *did* demonstrate is duplicate-edit toil: the same two
generic-correctness fixes (`headRefOid` identity check; head-repo-derived
remote) had to be applied by hand, identically, to both files — without
producing drift. That is a real cost of the manual-sync convention, but it
is a different problem than this entry addresses (this entry is about
detecting divergence once introduced, not about eliminating the need to
edit two files). It does not by itself satisfy "copies observed drifting
in practice." Continue to defer until an actual post-sync divergence is
observed, or revisit this entry's scope to also address duplicate-edit
toil (e.g. via a de-duplication mechanism) rather than drift detection
alone.

For the `review_response.md`/`review_protocol.md` pair specifically, the
duplicate-edit-toil path (de-duplication / single-sourcing) is now captured
as Option 4 in
`project/design/proposals/proposed/agent-targeted-review-response-templates/00_proposal.md`;
that proposal is the resolution path for this pair. This entry remains open
only for the `prior-art-check.md` fan-out, where a `_shared/` master plus 5
skill copies genuinely exists and drift detection would still apply if drift
is observed there.

**Related:** `project/workstreams/proposed/WS-PRIOR-ART-CHECK.md` Non-Goals;
`src/lrh/assist/templates/request/review_response.md`;
`src/lrh/assist/templates/request/review_protocol.md` (candidate second
copy pair, see entry below — not yet an observed-drift instance);
`project/design/proposals/proposed/agent-targeted-review-response-templates/00_proposal.md`.

---

## `/lrh-decision` skill for authoring `project/memory/decisions/*.md` files

**Noted:** 2026-07-05, during design and implementation of
`WI-DECISION-RECORD-CONVENTIONS`.

**Idea:** A skill (parallel to `/lrh-work-item` and `/lrh-proposal`) that
interviews the user and writes a new `project/memory/decisions/<slug>.md`
file — following the `Context` / `Options considered` / `Decision` /
`Invariants` / `Consequences` shape and the `DEC-*` id convention — for a
decision that resolves an ambiguity or contradiction in existing docs or
implementation. Distinct from `/lrh-proposal`, which proposes new design
direction under a proposed/adopted lifecycle; `/lrh-decision` would record a
decision that's already effectively made, promoted out of
`project/memory/decision_log.md` because other documents need to cite it
independently and repeatedly.

**Status:** Trigger fired, user wants to build it — not yet scoped. This
entry's own revisit trigger fired without anyone circling back: written
2026-07-05 when only one promoted decision file existed
(`project/memory/decisions/precedence_semantics.md`); two more were
promoted since without this entry being updated —
`project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md` (2026-07-24)
and `project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md`
(2026-07-30, this entry's own author noticing the staleness while
cross-linking). That's three real, hand-written instances of the
promotion pattern now — the "single instance proves nothing" objection no
longer holds. 2026-07-30: confirmed with the user that `/lrh-decision` is
wanted; not yet scoped or built. Next step when picked up: derive the
interview questions and body-section shape from the three existing
promoted files' actual structure (they don't all use identical section
names — compare `Context`/`Options considered`/`Decision`/`Rationale`/
`Alternatives considered`/`Consequences`/`Revisit conditions` across all
three before finalizing a template), following the same pattern
`/lrh-work-item` and `/lrh-proposal` already establish for interview-driven
planning-artifact skills.

**Related:** `project/work_items/resolved/WI-DECISION-RECORD-CONVENTIONS.md`
Non-Goals; `project/design/design.md` §14 "Decision-record tiers";
`project/memory/decisions/precedence_semantics.md`,
`project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md`,
`project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md`.

---

## Agent-specific publication guidance for `review_response`/`review_protocol`

**Noted:** 2026-07-21, while dogfooding the `review-response` prompt against
Codex Cloud on an external repo (`xenotaur/LCATS#140`).

**Idea:** `review_response.md`/`review_protocol.md` were made agent-neutral
about *how* fixes reach a PR — a three-way outcome (pushed directly /
submitted via platform / local only) instead of assuming `git push` always
works — because different agent sandboxes publish PR fixes through
different mechanisms (direct git push, a platform "Update PR" action with
no working git push inside the container, etc.) and the prompt can't know
in advance which one a given execution environment provides. That generic
framing is deliberately vague about the concrete idiom for any one agent
(e.g. it can't say "click Update PR" because it doesn't know the agent is
Codex).

A sharper version would let `lrh request review-response` accept a target
agent (the `--target-agent`/`REQUEST_TARGET_AGENT` plumbing already exists
for `audit_docs`/`organize_docs`, see `request_cli.py` and
`request_service.py`, but isn't wired into `review_response`) and inject a
short, Python-selected "publication guidance" string naming the concrete
mechanism for known agents, while leaving the rest of the prompt
(triage/validation/evidence, which is agent-independent) single-sourced —
not a full per-agent template file, which would duplicate the ~90% of the
prompt that has nothing to do with publication and re-create the
maintenance burden the `review_response.md`/`review_protocol.md` manual
sync note already causes with just two copies.

**Status:** Deferred — reviewed again 2026-07-22 after PR #405's own review
round grew the precondition/output sections twice more (tightening
`headRefOid` identity verification; deriving the "Local only" remote from
the PR's head repository, not the base repository). Both changes were
generic-correctness fixes applied identically to both `review_response.md`
and `review_protocol.md` — not an instance of a specific agent's
publication idiom needing to be spelled out. This entry's trigger — "a
specific agent's publication idiom repeatedly needs spelling out beyond
what the generic three-way vocabulary can convey" — has still not fired;
generic-correctness churn on the shared prose does not count toward it and
should not be mistaken for it in a future review. That churn is a
different problem (duplicate-edit toil from the manual-sync convention,
distinct from drift detection); see the "Validator drift-check for synced
skill references" entry above for the current state of that thread (its
own trigger also has not fired — an initial claim of observed drift
between these two files did not hold up to scrutiny). Continue to defer
this entry until an agent's own idiom is what's driving a change.

The full design space for this thread — general-only vs additive per-agent
guidance vs subtractive targeted template vs de-duplication — is now
captured in
`project/design/proposals/proposed/agent-targeted-review-response-templates/00_proposal.md`
(recommended direction: defer building; when triggered, prefer additive
guidance validated by dogfooding). That proposal is the resolution path for
this entry; this backlog line remains as the lightweight open-thread
pointer and its revisit trigger.

**Related:**
`project/design/proposals/proposed/agent-targeted-review-response-templates/00_proposal.md`;
`src/lrh/assist/templates/request/review_response.md`;
`src/lrh/assist/templates/request/review_protocol.md`;
`src/lrh/assist/request_cli.py` (`--target-agent`);
`src/lrh/assist/request_service.py` (`REQUEST_TARGET_AGENT`);
"Validator drift-check for synced skill references" entry above.

---

## `WorkItem.blocked`/`blocked_reason` not populated by every builder

**Noted:** 2026-08-01, Copilot review (suppressed comment) on PR #455,
which added typed `blocked: bool` / `blocked_reason: str | None` fields to
`control_models.WorkItem` and wired them through `control/loader.py`'s
`_load_work_items()` so `core_state.py`'s `WorkItemState` and `serve.py`'s
blocked-count logic stop dropping the frontmatter fields.

**Idea:** Two other `WorkItem` builders were not updated to set these
fields, so instances they construct keep the `blocked: bool = False` /
`blocked_reason: str | None = None` defaults regardless of the source
frontmatter: `src/lrh/control/validator.py`'s
`_work_item_model_from_artifact()` and `src/lrh/assist/snapshot_cli.py`'s
`_load_snapshot_work_items()`. This is a real typed-model consistency gap
— a future reader could reasonably assume every `WorkItem` instance
reflects its frontmatter's `blocked` state.

**Status:** Deferred — traced both current consumers and neither is
actually broken by the gap. `validator.py`'s typed `WorkItem` here only
feeds `build_planning_tree_from_artifacts()` for parent/child/cycle
diagnostics; that function recomputes `blocked`/`blocked_reason` on its
own `PlanningArtifact` output directly from `artifact.frontmatter`
(`src/lrh/control/planning_tree.py:256-257`), not from `WorkItem.blocked`.
`snapshot_cli.py`'s readiness-hint feature (`_active_leaf_readiness_hint`,
line 329) reads `PlanningArtifact.blocked`, the same frontmatter-derived
value — also unaffected. Revisit if a future consumer starts reading
`.blocked`/`.blocked_reason` directly off either builder's `WorkItem`
output rather than through `PlanningArtifact`.

**Related:** harness PR #455 (Copilot review, suppressed comment);
`src/lrh/control/models.py` (`WorkItem.blocked`/`blocked_reason`);
`src/lrh/control/loader.py` (`_load_work_items`);
`src/lrh/control/validator.py` (`_work_item_model_from_artifact`);
`src/lrh/assist/snapshot_cli.py` (`_load_snapshot_work_items`);
`src/lrh/control/planning_tree.py` (`build_planning_tree_from_artifacts`).

---

## Promote stalled-reviewer-session detection from skill prose to a tested LRH primitive

**Noted:** 2026-07-31, while adding stalled-reviewer-session detection
(check-run + issue-timeline heuristic, for distinguishing "reviewer never
invoked" from "reviewer's own session started and stalled," e.g. GitHub
Copilot code review running out of included credits) to
`lrh-confirm-fixes/SKILL.md` Step 8.3 and
`references/round-cap-gate.md`.

**Idea:** The detection landed as skill-embedded bash/`gh api` prose,
callable only from inside an already-running `/lrh-confirm-fixes`
invocation that is actively waiting on a reviewer — it cannot fire
proactively (e.g. overnight, with no session open). `round-cap-gate.md`'s
own "Risk Notes — deferred hardening" section already documents that this
skill-prose approach is expensive to get right and hard to verify: the
round-cap mechanism it lives alongside took 8 review rounds to reach its
current state, each round finding a genuinely different category of
correctness bug, and remains untested in practice.
`WI-BOUNDED-STABILIZATION-LOOP-DESIGN.md`'s Risk Notes independently
recommend promoting this class of logic to "a shared, unit-tested LRH
primitive (real code, not skill prose)" that both an assisted mode (a
human-driven skill invocation) and a future bounded-auto mode (e.g. a
scheduled poller) could call, rather than duplicating hand-rolled
`gh api`/`jq` logic at each call site. A real primitive (e.g. `lrh
pr-health check`) would also get `scripts/test` unit coverage, unlike the
current prose, which is verified only by manual reasoning.

**Status:** Obsolete — `WI-RETRIGGER-REMOVAL-STAGE1` removes the hosted
reviewer retrigger path and the skill-prose stalled-reviewer-session
diagnostic this entry targeted. The replacement path uses a synchronous
fresh self-review subagent plus a provisional no-progress cap, so the old
GitHub check-run/timeline heuristic no longer has an active call site. A
dispatched subagent can also stall, but that would need a separate
subagent-lifecycle heuristic rather than promotion of the retired hosted
reviewer detector.

**Cross-reference (2026-08-01):** This entry's own landing PR (#452) is
cited as supporting evidence for the self-review-first tier problem —
now promoted to its own dedicated entry, "Self-review-first tier for
reducing GitHub bot-review credit consumption" below, since it outgrew a
cross-reference paragraph here. Not itself a reason to revisit this
entry's own status above — orthogonal concern (this entry is about
promoting *this* heuristic to tested code; the cross-referenced entry is
about the review-credit model generally).

**Related:** `src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 8.3;
`src/lrh/skills/lrh-confirm-fixes/references/round-cap-gate.md`
"Detecting a stalled reviewer session" and "Risk Notes — deferred
hardening"; `project/work_items/proposed/WI-BOUNDED-STABILIZATION-LOOP-DESIGN.md`;
harness PR #452 (execution records) and PR #453 (the proposal's original
motivating example).

---

## Stalled-reviewer-session detection is Copilot-specific but reads as reviewer-generic

**Noted:** 2026-08-01, during PR #452 review round 7 (Copilot,
`copilot-pull-request-reviewer`), landing the stalled-reviewer-session
detection heuristic in `lrh-confirm-fixes/SKILL.md` Step 8.3 and
`references/round-cap-gate.md`.

**Idea — two remaining items, deferred by explicit decision rather than
fixed inline to stop an 8-round retrigger loop (rounds 1–7 each found a
real, distinct, low-risk issue: a cross-product timeline-correlation bug,
three wording/grammar fixes, a stale cross-reference direction, an
unpaginated `gh api` call, a `gh --jq`-runs-per-page-not-merged
correctness bug, and a misleading null-object edge case — see this PR's
`_CONFIRM` execution record for the full round-by-round account):**

1. **Reviewer-generic framing, Copilot-specific signals.** `SKILL.md`
   Step 8.3 says "first check whether that reviewer's own session
   actually started and stalled" for *any* retriggered reviewer that
   hasn't responded, but the only heuristic this cross-references
   (`round-cap-gate.md`'s "Detecting a stalled reviewer session") is
   built entirely from Copilot-specific signals: the
   `copilot-pull-request-reviewer` check-run name and `copilot_work_*`
   timeline events. Codex (comment-driven, no equivalent check-run or
   timeline signal) would just get an empty result and correctly fall
   through to the "No stall detected" question — not a correctness bug,
   since the fallback is safe, but the prose doesn't make that scope
   explicit, and a future reviewer added to `REVIEWS.md` might wrongly
   assume this heuristic applies to them too.
2. **`backlog.md`'s own entry above quotes stale wording.** The
   "Promote stalled-reviewer-session detection..." entry's **Noted**
   section quotes "reviewer never invoked" — the phrasing this same PR's
   round 3 replaced with "no evidence the reviewer was invoked this
   round" specifically to avoid implying the heuristic can determine
   configuration state. Purely a documentation-consistency echo, not a
   behavioral issue.

**Status:** Obsolete — `WI-RETRIGGER-REMOVAL-STAGE1` removes the hosted
reviewer retrigger path and the stalled-reviewer-session diagnostic this
entry wanted to clarify. The remaining Step 8 path no longer tries to
distinguish Copilot-specific hosted-reviewer stalls from absent reviewer
responses; it waits for any automatic response already in flight, then uses
a fresh self-review substitute subject to the provisional no-progress cap.
A dispatched subagent can also stall, but that is a new subagent-lifecycle
problem rather than a reason to preserve this Copilot-specific wording fix.

**Related:** `src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 8.3;
`src/lrh/skills/lrh-confirm-fixes/references/round-cap-gate.md`
"Detecting a stalled reviewer session"; harness PR #452 (rounds 1–7);
"Promote stalled-reviewer-session detection..." entry above.

---

## `/lrh-implement` Step 9 never populates the execution record's `pr:` field

**Noted:** 2026-08-02, during PR #459's automatic on-open review (Codex,
P1), while implementing `/lrh-execute` (`WI-SKILLS-LRH-EXECUTE`) by
inlining `/lrh-implement`'s own procedure to bootstrap it.

**Idea:** `src/lrh/skills/lrh-implement/SKILL.md` Step 9 creates the
execution record via `lrh prompt record-execution` and its own
"immediately edit" instruction populates `agent`, `instruction_source`,
and `session_transcript` — but never `pr:`, even though Step 8 (which
runs first) already opened the PR, so the URL is available. `lrh prompt
record-execution` already supports `--pr <url>` (confirmed: `lrh prompt
record-execution --help` lists it) — this is a missing instruction, not a
missing CLI capability.

The consequence is structural, not cosmetic: `/lrh-land`'s Step 1
primary-record selection searches `project/executions/` for a record
whose `pr:` field matches the target PR URL. A record created by
`/lrh-implement` Step 9 with `pr:` blank is invisible to that search —
`/lrh-land` falls back to an `AD_HOC` backfill record, and closeout's
own found-or-backfill matrix does not resolve a WI for the `AD_HOC`
bucket. Any chain that inlines `/lrh-implement` then `/lrh-land` in
sequence (exactly what `/lrh-execute` does) can therefore merge the PR
while leaving the target work item silently stuck `proposed` and its
real execution record silently stuck `in_progress` — the opposite of
what an "implement and land it end-to-end" skill advertises.

**Status:** Closed 2026-10-10 (UTC). Fixed at the root by PR #808
(`WI-IMPLEMENT-SELFREVIEW-PR-BACKFILL`):

- `/lrh-implement` Step 9 now passes `--pr <pr-url-from-step-8>` to its own
  `record-execution` call.
- It also backfills `pr:` and `rerun_of:` on the Step 7.5 diff-mode
  `_SELFREVIEW` record.
- All tracked install copies were updated.

`/lrh-execute`'s Step 3 workaround was reduced to a verification check in
PR #816, the follow-up PR that closed this entry.

Historical background: before PR #808, `/lrh-execute`'s Step 3 populated
`pr:` itself as a defensive fix scoped to its own correctness, and every
other `/lrh-implement` caller left `pr:` blank.

**Related:** `src/lrh/skills/lrh-implement/SKILL.md` Step 8–9;
`src/lrh/skills/lrh-land/SKILL.md` Step 1 (primary-record selection) and
`references/land-workflow.md` (found-or-backfill matrix); `src/lrh/skills/lrh-execute/SKILL.md`
Step 3 (the defensive workaround); harness PR #459.

---

## `/lrh-closeout` never refreshes a skill-touching PR's global install — deferred pending more real-world usage

**Noted:** 2026-08-01, closing out `WI-CLOSEOUT-SKILLS-INSTALL-SYNC`.
`~/.claude/skills/<name>` silently drifts from the canonical
`src/lrh/skills/<name>` source after a PR edits an existing skill,
because nothing in the LRH workflow ever re-runs an install after merge
(root-caused live during a `/lrh-land` run on PR #452, where
`lrh-confirm-fixes`'s installed copy was missing an entire mechanism a
prior PR had added).

**Idea:** PR #454 filed the WI; PR #456 attempted a full implementation —
a new `/lrh-closeout` step detecting a skill-touching merge and
force-refreshing exactly the touched skill names, bypassing the ordinary
`USER_MODIFIED` safety check for those names only. That design required
proving a live, mutable local git checkout matches a specific verified
commit before trusting a live filesystem read
(`PYTHONPATH`/`importlib.resources`), and went through 14 review rounds,
each finding a further real gap in that proof (repo/branch/identity
scoping, base-SHA sourcing, shallow-clone object availability, ancestry
vs. exact tree-hash, working-tree dirtiness, `.gitignore`d files,
per-skill vs. package-root scoping, verifying the installer code's own
state). A fresh-context go/no-go self-review concluded the mechanism was
architecturally unsound — disproportionate complexity for the problem,
symptomatic of the wrong foundational choice (live filesystem read
instead of a git-object-database read pinned to a verified SHA), and
still had an open TOCTOU gap between the confirm gate and execution. The
`/lrh-closeout` wiring was reverted; only the underlying primitive,
`install_named_skills()` in `src/lrh/skills/installer.py`, shipped (not
wired into any CLI command or caller).

**Status:** Deferred, not merely to a narrower follow-up PR. Explicit
user judgment: this problem currently has one real user/repo, and a
more robust design (e.g. a small tested CLI command reading from git's
object database at a SHA pinned once at a confirm gate, rather than
agent-followed prose re-establishing checkout trust from scratch every
invocation — sketched in the self-review, recorded in PR #456's
description and in `WI-CLOSEOUT-SKILLS-INSTALL-SYNC`'s "Outcome"
section) would be overfitting to that single use case before there's
enough real-world usage across more users/repos to inform the right
trade-offs (how often skills actually change, how tolerant users are of
a manual `lrh skills install`, whether the CLI-command shape holds up).
Revisit once there's a broader user base to design against, not on a
fixed timeline.

**Related:** `WI-CLOSEOUT-SKILLS-INSTALL-SYNC` (resolved as
partial/pivoted, in `project/work_items/resolved/`); PR #454 (WI
creation); PR #456 (attempted implementation + revert); memory
`project_live_checkout_verification_smell.md` and
`feedback_review_pattern_over_round_count.md`.

---

## Self-review-first tier for reducing GitHub bot-review credit consumption

**Noted:** 2026-08-01 (raised in another session, motivated by PR #453's
9 retrigger batches); promoted from a cross-reference paragraph to its
own entry 2026-08-02 while auditing outstanding review-credit work, as
the first consolidation of what was known ahead of a formal proposal.

**Idea:** Every external bot-review retrigger (GitHub Copilot, Codex)
draws on a metered, billable AI-credit resource — not merely session
time. The `round-cap-gate.md` mechanism (`WI-REVIEW-ROUND-ESCALATION-GATE`,
PR #445/#452) bounds *how many* retriggers happen and requires live
human reauthorization past a ceiling, but does not reduce *how often a
retrigger is actually necessary* in the first place. A self-review-first
tier would insert an independent, cold-context subagent review pass
before some or all bot retriggers, on the theory that (a) it costs
session compute/agent-turns but not the metered bot-credit resource, and
(b) it can catch a category of bug bot review keeps missing.

**Evidence for the idea**, all real, in-repo, cited data points (not
speculative):

- **PR #452** (this session, `round-cap-gate.md` implementation): the
  round-cap-gate.md state ledger
  (`project/executions/round_state/xenotaur-logical_robotics_harness-pr452.json`
  on the `lrh-round-state` branch) shows `completed_count: 10, ceiling:
  10` — 10 completed bot-retrigger batches, ceiling escalated 3→10 via
  human reauthorization. After exhausting the authorized ceiling, the
  session substituted 3 independent cold-subagent review passes for
  further bot retriggers instead of asking for a further escalation. Only
  the *first* pass found a bug bot review had genuinely missed across its
  prior rounds — a harness-level discovery that shell variables don't
  survive across separate tool calls, which "no bot-review round had
  caught in 8 prior rounds" per the landed CHAIN-NOTE
  (`project/executions/AD_HOC/2026_08_01_01_07_05_COPILOT_STALLED_SESSION_DETECTION_CONFIRM.md`).
  The second and third passes instead found regressions introduced by
  that first pass's own fix (two opposite-direction mirror-image bugs in
  the same retrigger-timestamp-filtering mechanism) — not bugs bots had
  independently missed, but exactly the class of self-inflicted-regression
  issue a *pre-push* self-review pass (not just a post-ceiling substitute)
  could plausibly catch for free, before it ever reaches a bot and costs
  a retrigger.
- **PR #447** (`WI-REVIEW-LANDED-CANONICAL-CHECK` creation, 2026-07-31 to
  08-01): the earliest live trial of the substitution pattern. Round 4 of
  a 4-cycle review-response/confirm-fixes loop swapped a fresh
  independent subagent for external bot retrigger (human-directed) and
  caught 2 more real issues, including one that 3 prior rounds of Codex
  review had missed. This substitution *replaced* the PR's eventual bot
  round entirely — verified: every recorded bot review on this PR
  predates the round-4 fix commit by nearly a day, and none reviewed it
  or anything after it before merge. (The same pattern holds for PR #452
  and #459 too, on independent verification — see Open Question 4.) See
  `project/executions/AD_HOC/2026_08_02_00_00_29_WI_REVIEW_LANDED_CANONICAL_CHECK_CLOSEOUT_NOTE.md`
  for the full CHAIN-NOTE.
- **PR #453**: 9 retrigger batches in one landing session — the original
  motivating example for this idea in the other session that raised it.
  Cited as evidence of the *problem* (excessive bot-retrigger volume),
  not as a mechanism trial — no subagent-substitution pass is recorded in
  this PR's execution records.
- **PR #459** (`WI-SKILLS-LRH-EXECUTE`, this session, 2026-08-02): given
  an explicit instruction to prefer independent subagent review over bot
  retrigger throughout, 3 sequential cold-subagent review rounds
  surfaced 6 distinct real issues in total (path portability, a missing
  `pr:` field propagation, an unreachable journal path, an unfiltered
  status grep, an unresolved placeholder, a missing `depends_on` lookup
  mechanism) rather than narrowing into refinement noise on the same
  issue — the pattern this project already treats as the signal that
  continued review is finding real bugs, not diminishing returns (see
  `feedback_review_pattern_over_round_count` in agent memory).
- **PR #469** (`PROP-LRH-CODEX-CONVERSATION-EXPORTER`, this session,
  2026-08-02): the user explicitly clarified during `/lrh-land` that the
  current standard is no manual paid GitHub reviewer retriggers beyond the
  automatic review on initial PR push; post-fix confirmation should use
  "self-review with a fresh independent sub-agent" instead. This exposed a
  workflow mismatch in `/lrh-land` and `/lrh-confirm-fixes`, whose current
  Step 8 prose still assumes external reviewer retrigger side effects,
  round-cap state, and possible Copilot credit exhaustion after `_CONFIRM`
  commits.

**Open design questions**, as originally posed when this was only a
backlog entry — see **Status** below for which of these `PROP-LRH-SELF-REVIEW`
went on to decide, and which (question 4 specifically) it left open:

1. **Trigger point.** Does self-review run only as a post-ceiling
   substitute for a bot retrigger (the ad hoc pattern used in PR #452),
   or proactively before every push (which is what would actually catch
   the "self-inflicted regression from my own prior-round fix" class of
   bug, per PR #452's second data point above)? These have different
   costs and different mechanisms.
2. **Interaction with `round-cap-gate.md`.** Does a self-review pass
   count against the existing retrigger ceiling, run outside it
   entirely, or replace a fixed fraction of ceiling slots? The gate's
   state machine (`src/lrh/skills/lrh-confirm-fixes/references/round-cap-gate.md`)
   was not designed with a second review-source type in mind.
3. **What resource is actually being conserved.** GitHub Copilot/Codex
   AI-credits are a real, metered, billable resource; subagent review
   passes cost session compute/agent-turns instead — not free, just a
   different resource. Any proposal should be explicit that this is a
   resource *substitution*, not a cost elimination, and should say
   whether the substitution is actually cheaper in the cases that matter.
4. **Who decides "clean enough to skip a bot round."** All three
   mechanism-trial cases (PR #447, #452, #459 — PR #453 is problem
   evidence only, not a mechanism trial, see above) show the same
   pattern on independent verification: once the session substituted
   self-review for a bot round, no bot reviewed any of the PR's
   subsequent commits, including the one that actually merged. PR #452's
   own CHAIN-NOTE frames this as a deliberate choice ("...plus 3
   independent cold-subagent review passes after the ceiling was reached
   instead of further bot rounds"); PR #447 and #459 show the identical
   outcome with no equivalent explicit up-front decision on record — it
   emerged operationally, because nobody retriggered a bot after the
   substitution. So in practice, self-review substitution has already
   ended up skipping the PR's final bot round in all 3 real trials to
   date — just not always as a named, deliberate policy decided in
   advance. Whether that's safe as a *designed* behavior (rather than an
   emergent side effect of nobody asking for one more bot round), and
   what evidence would justify formalizing it, is undesigned.
5. **Scope of "self-review."** All three mechanism-trial data points
   above (PR #447, #452, #459) used the same mechanism — a fresh `Agent`
   tool call with `subagent_type: general-purpose`, given the PR URL and
   told not to trust prior summaries. Whether that ad hoc pattern should
   become the designed mechanism, or whether a tighter-scoped review
   agent/prompt would do better, is unexplored.

**Status:** Resolved — 2026-08-02, filed as `PROP-LRH-SELF-REVIEW`
(`project/design/proposals/adopted/lrh-self-review/00_proposal.md`,
adopted) and implemented the same day as `/lrh-self-review`
(`WI-SKILLS-LRH-SELF-REVIEW`, resolved, PR #467). The proposal's
Decisions 1-6 resolve open questions 1 and 2 above (two trigger points —
pre-push diff-mode and post-ceiling PR-mode substitute; `round-cap-gate.md`
interaction — substituted rounds count identically); open question 3
(resource substitution, not elimination) is Decision 3's explicit
framing. **Open question 4 remains genuinely open, not resolved** —
Decision 4's title is specifically "Never skip a PR's **first** real bot
round" and its own text defers "a broader design-space pass on
later-round skip policy" as explicit future work, tracked in the
proposal's own Open Questions ("trust-scored skip policies for later
rounds"). Backlog question 4 asks about the *final*-round case
specifically (is it safe that self-review substitution has, in practice,
ended up skipping the last bot round before merge in all 3 trial PRs) —
a narrower, harder question Decision 4 explicitly did not decide. Open
question 5 (a
tighter-scoped review agent vs. the ad hoc pattern) was not decided
either way — the ad hoc `Agent`-tool pattern from the evidence PRs became
the shipped mechanism by default, not by an explicit comparison. One gap
remains: Decision 7's named governance
workstream, `WS-SKILLS-SELF-REVIEW`, was never created — the
implementing WI deferred it as a follow-on rather than building it
(see the WI's own Non-Goals); `PROP-LRH-SELF-REVIEW`'s
`implementation_status` is therefore `partial`, not `implemented`.

**Related:** `src/lrh/skills/lrh-confirm-fixes/references/round-cap-gate.md`;
`project/work_items/resolved/WI-REVIEW-ROUND-ESCALATION-GATE.md`; harness
PR #445, #447, #452, #453, #459; agent memory
`feedback_round_cap_self_review_alternative.md`,
`feedback_self_review_agent_first_trial.md`,
`feedback_review_pattern_over_round_count.md`; the "Promote
stalled-reviewer-session detection..." entry above (orthogonal —
tested-primitive promotion vs. review-credit-model design).

---

## Codex skill adaptation gaps encountered while creating PROP-LRH-CODEX-CONVERSATION-EXPORTER

**Noted:** 2026-08-02, while creating
`project/design/proposals/proposed/lrh-codex-conversation-exporter/`
from a Codex app session using the authoritative
`src/lrh/skills/lrh-proposal/SKILL.md` source.

The run confirmed several places where current LRH skills or skill-adjacent
workflow prose still assume Claude.app capabilities, installation paths, or
session identifiers that do not map cleanly to Codex:

1. **Missing `.agents/skills` installation path.** Codex did not have an
   `~/.agents/skills/` or project `.agents/skills/` directory available in this
   worktree. The session used the authoritative repo copy at
   `src/lrh/skills/lrh-proposal/SKILL.md` directly. Codex can follow the skill
   manually, but slash-command discovery and installation are not yet
   first-class.
2. **Claude-specific execution-record defaults.** `lrh-proposal`'s
   execution-record reference still shows `agent: claude_app` and final
   reporting text assumes `session_transcript` will later become
   `claude-app:<host-uuid-stem>`. Codex sessions need a Codex-specific
   convention, likely `agent: codex_app` or another open-ended value, and a
   `codex-app:<id>` / `pending` / `none` transcript resolution path.
3. **Claude-specific skill availability checks.** `lrh-proposal` Step 11 checks
   whether `/lrh-workstream` is listed in `CLAUDE.md ## Skills`. Codex needs an
   equivalent target-aware skill availability check that can inspect
   Codex-discoverable skills or fall back to authoritative repo skill sources.
4. **Network assumptions in idempotence checks.** The proposal skill's cross-PR
   idempotence check assumes GitHub network access is available. In Codex's
   restricted sandbox, `gh pr list` failed until the session requested
   escalation. Codex-friendly skills should explicitly describe
   sandbox/network escalation behavior and graceful local-only fallback
   semantics.
5. **Environment preflight surfaced missing Pyright.** `scripts/version tools`
   reported `Pyright not installed`. This is likely environment setup/cache
   state rather than a proposal design issue, but Codex-facing workflows should
   preserve the repo guidance that tool-version mismatches are setup issues to
   reconcile before validation-focused debugging.
6. **Claude-specific closeout memory reflection.** `/lrh-closeout` still
   frames optional durable session memory as a Claude-app memory write. Codex
   sessions need an equivalent closeout path that can point at Codex transcript
   exports or explicitly record `session_transcript: pending` until the Codex
   exporter proposal defines the durable archive identifier.

**Status:** Tracked, not yet implemented. Related design is
`PROP-LRH-CODEX-CONVERSATION-EXPORTER` and the target-aware skill installation
workstream in PR #468. The proposal-local
`project/design/proposals/adopted/lrh-codex-conversation-exporter/backlog.md`
exists only as a pointer back to this canonical backlog entry so future
proposal/work-item demand searches do not miss these follow-ups.

---

## Experimental-code linkage guardrail

**Noted:** 2026-08-07, while closing the Codex app-server thread export spike in
`experimental/save_codex_threads/`.

The repository now has an `experimental/` area for temporary exploration code.
That is useful for fast technical-risk retirement, but it creates a governance
gap: provisional spike helpers can accidentally become production dependencies
if `src/lrh/`, package exports, or normal tests import from `experimental/`.

Design a lightweight lint or validation check that preserves the intended
boundary:

- production package code under `src/lrh/` must not import from
  `experimental`;
- normal unit tests should not depend on `experimental` helpers;
- documentation may link to experimental findings;
- manual smoke scripts may invoke experimental probes only when explicitly
  marked as such;
- promoted code must move through an ordinary reviewed work item rather than
  being imported in place.

The check should be cheap enough to run with ordinary validation and should
avoid freezing `experimental/` into a public API surface. A simple first pass
could scan import statements and package metadata; a later proposal can decide
whether this belongs in `scripts/lint`, `lrh validate`, or both.

**Status:** Not started.

**Related:** `experimental/README.md`;
`experimental/save_codex_threads/findings.md`; Codex app-server thread export
spike.

---

## Codex executable trust and signature investigation

**Noted:** 2026-08-07, during the Codex app-server thread export spike after
macOS reported "Malware Blocked and Moved to Trash" for a stale Homebrew Codex
binary.

The spike retired the API feasibility risk, but it did not fully explain the
local trust state. After reinstall, the Homebrew Codex app-server route ran
successfully, but strict codesign verification still reported an invalid
signature for the candidate executable. That leaves an operational question for
LRH's eventual Codex exporter: how should the tool diagnose and report local
Codex executable trust ambiguity without either over-alarming users or silently
normalizing a compromised install?

Design or run an investigation that captures:

- reproducible diagnostics for Homebrew and ChatGPT-bundled Codex binaries;
- which `codesign`, Gatekeeper, XProtect, Homebrew cask, and ChatGPT app
  signals are authoritative for this installation path;
- whether the observed strict-verification failure is expected packaging
  behavior, a local quarantine/signature issue, or an upstream bug to report;
- the warning shape a production LRH exporter should emit when API calls work
  but executable trust checks are ambiguous;
- whether LRH should document a safe reinstall/verification path before
  invoking standalone `codex app-server`.

This should stay separate from the first exporter implementation unless it
surfaces a disqualifying safety issue. The exporter can record a manifest
warning such as `codex_trust_state_ambiguous` while the trust investigation
continues.

**Status:** Not started.

**Related:** `experimental/save_codex_threads/findings.md`; Codex app-server
thread export spike.

---

## Execution records have no positive primary-vs-side marker

**Noted:** 2026-08-07, during `WI-LAND-PRIMARY-RECORD-SUFFIX-COLLISION`'s
own review (PR #508). Codex flagged (P1,
`r3737192840`) that the fix's primary-vs-side-record provenance check —
strip a candidate's reserved suffix (`_REVIEW`, `_CONFIRM`,
`_CLOSEOUT_NOTE`, `_SELFREVIEW`) and check whether the resulting base slug
matches another record's slug — cannot, on its own, distinguish a primary
record whose slug coincidentally ends in one of those words from a
genuinely orphaned side record (created via `/lrh-review-response` or
`/lrh-confirm-fixes` for a PR that never got a `/lrh-implement` primary at
all, per those skills' own "leave `rerun_of:` empty" rule for that case).
Both produce identical `execution_id` content: a reserved-suffix ending
with no matching base anywhere. The landed fix mitigates this with sibling
elimination (a genuine side-record sibling for the same PR proves a
primary exists) and falls back to an explicit "ambiguous, stop and ask"
state rather than guessing when no sibling can prove it — but a PR with
exactly one orphaned side record and nothing else remains fundamentally
undecidable from naming alone.

**Idea:** Add a positive `record_kind:` (or similarly named) frontmatter
field, stamped by `lrh prompt record-execution` itself based on which
skill invokes it (or passed explicitly via a new CLI flag from each
side-record-producing skill's own call site), distinguishing `primary`
from `side` unambiguously regardless of slug wording. This removes the
need for any slug-based inference — the provenance check becomes a direct
field read — and fully resolves the single-orphan case the current fix
cannot. Touches `lrh prompt record-execution`'s CLI surface and the
execution-record schema (`lrh validate`), not just skill/reference
documentation, so it's a larger-scoped change than the current fix.

**Status:** Not started. Current landed behavior (sibling-elimination +
explicit ambiguous state) is a safe, appropriately-scoped mitigation, not
a full resolution.

**Related:** `WI-LAND-PRIMARY-RECORD-SUFFIX-COLLISION`,
`src/lrh/skills/lrh-land/references/land-workflow.md` § Primary vs.
side-record provenance check.

---

## `lrh sessions sync` has no default `/export` zip location

**Status:** Closed 2026-12-16 by `WI-SESSION-ARCHIVE-ROOT-DEFAULT`.
`--exports-dir` now defaults to `<archive-root>/incoming/<repository name>/`
(`PROP-LRH-SESSION-ARCHIVE-SYNC` Decision 7).

**Noted:** 2026-08-07, implementing `WI-SESSION-ARCHIVE-SYNC-RECONCILER`
(Stage 2 of `PROP-LRH-SESSION-ARCHIVE-SYNC`). `lrh sessions sync`'s
`--exports-dir` flag has no default value and export harvest is skipped
entirely when it is omitted — there is no established OS-level or LRH
convention for where a user's downloaded `session-export-*.zip` files
live (unlike `--claude-projects-root`, which defaults to
`~/.claude/projects`, the app's own fixed location). A wrong guess (e.g.
defaulting to `~/Downloads`) risks silently harvesting unrelated files or
missing the real location on a differently configured machine.

**Idea:** Once the archive-root-location open question (tracked in
`PROP-LRH-SESSION-ARCHIVE-SYNC`'s own Open Questions) is resolved, revisit
whether export-zip discovery should also gain a configurable default —
e.g. an `LRH_SESSION_EXPORTS_DIR` env var mirroring
`LRH_SESSION_ARCHIVE_ROOT`, or a value stored via `lrh meta config` once
that surface supports non-boolean values. Deferred rather than guessed at
in Stage 2, matching the proposal's Non-Goal that this item "does not
resolve the archive-root-location open question itself."

---

## Card-architecture reuse assessment (prosoc) — not yet warranted

**Noted:** 2026-08-03 (user-directed design session), assessing whether
`prosoc`'s normative-card-architecture tooling (`prosoc/packet/`,
`prosoc/literate/`, `prosoc/utils/cards/`, `prosoc/auditor/` — schema +
template + literate compiler + lifecycle gate + packet assembly) could be
extracted as a reusable library so LRH's own `project/principles/` and
`project/guardrails/` governance could adopt it, given growing
agent-harness surface (Claude Code, Codex, Antigravity) and deepening
autonomy/review-cycle structure around `/lrh-execute`.

**Findings, grounded in a full audit of both repos:**
- prosoc's engine is mostly already domain-agnostic: `prosoc/literate/`,
  `prosoc/packet/gate.py`, `prosoc/packet/manifest.py`,
  `prosoc/packet/resolve.py`, and all of `prosoc/auditor/` have zero
  family-specific branching. The one genuinely domain-coupled piece is
  `prosoc/packet/assemble.py`'s principle-union composition
  (`_principle_union`, lines 64-107; `_tensions`, lines 110-126), plus the required
  `guidance.principles`/`guidance.tensions` fields baked into
  `prosoc/packet/schema.json:108-136`. `prosoc/manifests/schema.json:50-59`
  also closed-enums prosoc's five family names directly.
- LRH's own current guidance content is small: `project/principles/*.md` +
  `project/guardrails/*.md` = 7 files, 53 bullet-level units, 188 lines
  (`wc -l project/principles/*.md project/guardrails/*.md`)
  total. Every file's `status` field reads `active` — no other lifecycle
  value has ever been exercised. Nothing in `src/lrh/` parses the internal
  structure: `src/lrh/assist/snapshot_cli.py:571-587`'s `summarize_file()`
  only pulls a fixed set of frontmatter keys (`id`/`title`/`status`/
  `priority`/`owner`) plus an opaque prose-excerpt "summary" for the
  `snapshot` CLI. `src/lrh/guardrails/safety.py:9-12`'s
  `SafetyGuardrail.evaluate()` is a literal no-op (`del proposal; return
  []`) — a same-named but disconnected skeleton package that never reads
  these markdown files.
- The actual growing complexity — autonomy scoping for `/lrh-execute`,
  review-cycle gating — is already served by a different, working,
  self-amending pattern: `project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md`
  plus its two narrowing amendments (`DEC-CHAIN-INIT-SKIP-CONSENT.md`,
  `DEC-AGENT-EXECUTED-MERGE-GATE.md`), and
  `project/assistants/serve-interface-steward/*.md`'s independently
  invented `kind:`-tagged policy files. Neither borrows anything from
  prosoc.
- Harness differentiation is real and shipped for two of three targets:
  `src/lrh/skills/installer.py:21-23`'s `SkillTarget` enum currently
  covers `CLAUDE`/`CODEX` only, with `ClaudeSkillRenderer`/
  `CodexSkillRenderer` (`installer.py:172`, `:181`) implementing the
  per-target rendering. Antigravity support is tracked separately as
  proposed, not-yet-shipped work
  (`project/work_items/proposed/WI-SKILLS-ANTIGRAVITY-TARGET.md`,
  `status: proposed`) — correcting an earlier overstatement in this note
  that had it as already shipped for all three targets (caught in PR #517
  review). Either way, this differentiation lives at the skill-packaging
  layer — no evidence yet that `project/guardrails/` *content* itself
  needs to fork per harness.
- Checked against best-practice sources: Nygard's original ADR argument
  for small lightweight files over premature structure
  ("[l]arge documents are never kept up to date... [n]obody ever reads
  large documents, either" — cognitect.com, 2011); Fowler/Roberts' Rule of
  Three (one worked example — prosoc — is short of the threshold usually
  cited for safely abstracting a shared interface); Beck/Fowler's YAGNI
  cost-of-delay framing (martinfowler.com/bliki/Yagni.html); and Sandi
  Metz's "wrong abstraction" warning sign — *"if you find yourself passing
  parameters and adding conditional paths through shared code, the
  abstraction is incorrect"* (sandimetz.com, 2016) — which is already
  visible inside prosoc's own single-consumer `assemble.py` today
  (`if card.family == "constitutions": ...`).

**Status:** Not adopting or extracting now. Revisit at a future backlog
burndown when any of:
1. something in LRH needs to *programmatically gate* on guardrail/principle
   content, not just display it;
2. a guardrail or principle actually needs a non-`active` lifecycle state;
3. harness differentiation needs to reach into guidance *content*, not just
   skill packaging;
4. prosoc cleans up its own `packet/loader.py`/`utils/cards/validate_status.py`
   `FAMILIES`-dict duplication (done: `WI-UNIFY-CARD-FAMILIES-REGISTRY`,
   prosoc PR #144, merged 2026-11-11 — both now build their `FAMILIES`
   dicts from a shared `family_registry.py` registry) and/or makes
   `assemble.py`'s guidance-composition step pluggable — either would
   lower the cost of a future LRH adoption enough to reopen this.

If any of those fire, the recommended next step is prototyping directly in
LRH — define LRH's own family registry and a from-scratch LRH `assemble`
step (its composition need looks simpler than prosoc's, since it wouldn't
need per-scenario/context principle-emphasis unioning) — rather than
committing to a shared package up front.

**Related:** Mirrored entry in the sibling `prosocial` repo's own
`project/design/backlog.md` §
"LRH card-architecture reuse assessment — not yet warranted";
`prosoc/packet/assemble.py`, `prosoc/packet/loader.py`,
`prosoc/manifests/schema.json`; `project/principles/`,
`project/guardrails/`, `project/memory/decisions/DEC-DELIBERATE-CHAIN-INITIATION.md`,
`project/assistants/serve-interface-steward/`, `src/lrh/skills/installer.py`.

---

## `rerun_of`'s branch-slug search misses the primary record in two skills

**Noted:** 2026-08-10, during PR #536's review-response and confirm-fixes
rounds (`WI-FRONT-OF-RUN-GATE-COLLAPSE`). Both `/lrh-review-response` Step 7
and `/lrh-confirm-fixes` Step 7 resolve `rerun_of` by converting the *current
branch's* slug to upper-underscore and searching `project/executions/` for a
matching filename (excluding `_REVIEW.md`/`_CONFIRM.md`/`_SELFREVIEW.md`).
This search comes up empty whenever the branch slug and the primary record's
own slug diverge, and it fails silently — no error, just an empty result,
which is easy to miss and leave `rerun_of` unset without noticing.

Two distinct divergence shapes are now confirmed, in two different skills:
a branch carrying a disambiguating suffix the record's slug doesn't share
(e.g. `-impl`, PR #374 — see `feedback_split_wi_creation_impl_branch_naming`
in agent memory), and a WI-*creation* branch (`.../front-of-run-gate-collapse-wi`)
whose slug never matches a record that's named after the work item ID rather
than the branch (`..._WI_FRONT_OF_RUN_GATE_COLLAPSE.md`). Both times, a
`grep -rl "^pr: <pr-url>" project/executions/` search (excluding the same
three suffixes) found the record immediately.

A third shape surfaced 2026-08-17 on PR #561 (`/lrh-review-response` against
`experimental/rescue_claude_sessions`), and it is not a divergence at all:
the PR was opened by hand rather than through `/lrh-implement`, so **no**
primary record exists. The branch-slug search returned empty — correctly this
time — but produced exactly the same signal as the two miss cases above. That
generalises the defect: an empty result is not merely easy to overlook, it is
*uninterpretable*, because "the search missed the record" and "there is no
record" are indistinguishable without a second query. The run reached the
right `rerun_of` value on reasoning the search itself could not support, and
only confirmed it afterwards by running the `pr:`-field fallback (which also
returned nothing for #561, while returning three records for #556 — proving
the query sound and the absence real).

**Idea:** Change both skills' `rerun_of` resolution to search by the `pr:`
field first (or as a fallback when the branch-slug search comes up empty),
rather than relying solely on branch-slug matching. The `pr:` field is
already populated on the primary record by the time either skill runs, so
this doesn't require a new lookup mechanism — just reordering which one runs
first. Given the third shape, make the second query **mandatory** rather than
advisory: a skill should never record an empty `rerun_of` on the strength of
the branch-slug search alone, since that search cannot distinguish absence
from failure. Confirming a genuine absence is as much a use of the fallback
as finding a missed record.

**Status:** Not yet a work item. Surfaced twice on the same PR (its `_REVIEW`
and `_CONFIRM` records both hit it) and a third time on PR #561, so it's a
live nuisance, not a theoretical one — but it's a small, mechanical fix
confined to two `SKILL.md` files, better batched with other skill-text
maintenance than run solo.

**Related:** `src/lrh/skills/lrh-review-response/SKILL.md` Step 7;
`src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 7;
`project/executions/AD_HOC/2026_08_10_04_10_59_FRONT_OF_RUN_GATE_COLLAPSE_WI_REVIEW.md`;
`project/executions/AD_HOC/2026_08_10_07_01_20_FRONT_OF_RUN_GATE_COLLAPSE_WI_CONFIRM.md`;
PR #536; PR #374.

---

## Workstream `## Exit Criteria` body-restatement guidance is stale relative to adopted practice

**Noted:** 2026-08-10, during PR #536's review response. Fixing a Codex P2
finding (a duplicated Stage 3 exit criterion drifting between
`WS-INVOCATION-AND-GATE-RESET`'s frontmatter `exit_criteria:` list and its
human-readable `## Exit Criteria` body section — the second copy had already
drifted once before, on the `skip_if_opted_in` clause) meant choosing between
syncing the two copies or removing the duplication. The duplication was
removed, replaced with a pointer at the frontmatter field.

That departs from the skill's own documented convention:
`src/lrh/skills/lrh-workstream/references/workstream-body-guide.md:96` says
the body section "mirrors and expands" the frontmatter list, and
`src/lrh/skills/lrh-workstream/SKILL.md:107-109` instructs authors to produce
both. But checking practice against convention found five sibling
workstreams — spanning every lifecycle bucket
(`WS-EXECUTION-FRAMEWORK`, `WS-CI-CAPABILITY-SCAFFOLDING` in `proposed/`;
`WS-LRH-ASSISTANTS` in `active/`; `WS-PRIOR-ART-CHECK`, `WS-SKILLS` in
`resolved/`) — already carry a populated `exit_criteria:` with no body
restatement at all. The documented convention and the adopted practice
disagree, and nothing currently reconciles them.

**Idea:** Decide one convention for the `## Exit Criteria` body section —
either restore the "mirrors and expands" instruction and backfill the five
outlier workstreams, or update `workstream-body-guide.md` and
`lrh-workstream/SKILL.md` to say the body section may be a pointer, and treat
that as the default going forward. Two copies of a mutable list are two
things to get right and one thing that will eventually be wrong, which is
exactly the restatement-drift failure `PROP-INVOCATION-AND-GATE-RESET`
documents — leaving the skill's own guidance ambiguous on this point
guarantees the next workstream author picks arbitrarily.

**Status:** Not yet a work item. Recorded as a Risk Notes follow-up in
`WI-FRONT-OF-RUN-GATE-COLLAPSE` but not filed as its own item; small in scope
(two reference files plus a decision about backfilling five workstreams),
better batched with other `lrh-workstream` skill maintenance.

**Related:** `src/lrh/skills/lrh-workstream/references/workstream-body-guide.md:96`;
`src/lrh/skills/lrh-workstream/SKILL.md:107-109`;
`project/work_items/resolved/WI-FRONT-OF-RUN-GATE-COLLAPSE.md` (Risk Notes);
`project/workstreams/active/WS-INVOCATION-AND-GATE-RESET.md`; PR #536.

---

## Review-comment fetch misses the GitHub issue-comments surface entirely

**Status:** `lrh request review_response` now reads this endpoint (PR #553,
`WI-REVIEW-RESPONSE-ISSUE-COMMENTS`). `lrh github threads` still does not.

**Noted:** 2026-08-10/11, during PR #541's confirm-fixes round
(`WI-RETRIGGER-REMOVAL-STAGE1`). `chatgpt-codex-connector` posted a
substantive comment on the PR's automatic first-push review — narrating
findings and an attempted (unmerged, unreachable) fix — via
`POST /issues/{n}/comments`, not as a formal PR review or an inline review
thread. Neither `lrh request review_response`'s comment fetch (used by
`/lrh-review-response` Step 2 and `/lrh-confirm-fixes` Step 2) nor
`lrh github threads` reads that endpoint, so the comment was invisible to
both skills' standard triage. It surfaced only because this session
independently queried
`gh api repos/<owner>/<repo>/issues/<n>/comments` out of caution after a
prior, unrelated finding about non-thread reviewer content
(`feedback_codex_clean_pass_issue_comment` in agent memory) — not because
any tooling step called for it.

One of the comment's two claims was real: a propagation gap
(`self_review_preference` inlined a third time, in
`lrh-land/references/land-workflow.md`, missed by the work item's own
Required Changes and `artifacts_expected`) that a full review round had
already passed without catching, simply because the finding never reached
either skill's read path. Round 1 of this PR's review-response therefore
completed, and Round 1 of confirm-fixes nearly reported clean, without
either skill ever having read the comment that contained the one thing
still wrong.

**Idea:** Add `gh api repos/{owner}/{repo}/issues/{pr_number}/comments` as
a third read in `lrh request review_response`'s comment-gathering step
(alongside the existing reviews and review-thread reads), or as an
explicit Step 2.4 in `/lrh-confirm-fixes`, so issue-comment-posted findings
enter the same triage taxonomy as thread comments rather than requiring a
human or an unusually cautious agent to think to check a third endpoint.
Needs its own dedup logic against `lrh github threads`' output, since a
bot sometimes posts the same content on both surfaces.

**Status:** Not yet a work item. Confirmed exactly once so far (this PR),
but the mechanism generalizes to any Codex/Copilot posting pattern that
uses the issue-comment API rather than a formal review, and the existing
`feedback_codex_clean_pass_issue_comment` memory shows this is not a
first occurrence of content landing there — only the first occurrence
of a *missed defect*, not just a missed clean-pass signal.

**Related:** `src/lrh/skills/lrh-review-response/SKILL.md` Step 2;
`src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 2;
`project/executions/AD_HOC/2026_08_11_00_55_07_RETRIGGER_REMOVAL_STAGE1_WI_CONFIRM.md`
(Round 2); PR #541.

---

## `lrh memory` command to make cross-agent memory writes well-formed by construction

**Noted:** 2026-08-17, while preparing the memory migration in
`experimental/rescue_claude_sessions/`. Auditing all 461 memory files under
`~/.claude/projects/*/memory/` found 19 across 5 project buckets that lack
Claude's memory frontmatter (`name`, `description`, `metadata.type`). Codex was
caught writing one live: it created a memory file in Claude's LCATS corpus with
no frontmatter and no `MEMORY.md` entry, making it unreachable by recall. In
another bucket it wrote `MEMORY.md` to the bucket root instead of
`memory/MEMORY.md`, orphaning all three files there. Nothing was overwritten
and no data was lost — the existing 129-line LCATS index was verified
byte-identical against a snapshot — but the writes are silently ineffective.

The pattern predates the 2026-08-17 repository relocation: non-conforming
writes start 2026-08-03, and conforming and non-conforming files appear on the
same days (Aug 3: 5 vs 4; Aug 13: 25 vs 5), which rules out a format migration
and indicates two writers with two conventions.

**Idea:** Provide an `lrh memory` command (or equivalent) that agents call
instead of writing memory files directly, so a malformed memory is not
representable: validate frontmatter on write; update `MEMORY.md` in the same
operation so an unindexed memory cannot exist; resolve the corpus path
internally so "wrong location" cannot happen; record `authored_by` (and
possibly `applies_to`) so memories can be filtered by agent; and offer a read
path so agents recall without knowing the layout. The `authored_by` field also
addresses semantic contamination — the Codex file that landed in LCATS is
Codex-specific sandbox guidance sitting where a Claude session would read it as
its own.

**Second gap — memory has no archival path at all (found 2026-08-18).**
`lrh sessions sync` mirrors `<project-slug>/*.jsonl` only. It archives **zero**
memory files: after a full sync of 187 transcripts, `find <archive-root> -name
'*.md'` returned 0 and no `memory/` directory existed anywhere under it. So the
durable-archive guarantee that covers transcripts does not extend to memory,
and during this rescue the only backup of 296 memory files was a tarball in
`/private/tmp`, which macOS reclaims. That was caught only at the point of
retiring the source corpora, which would otherwise have left them single-copy;
they were moved to `~/.local/share/claude-session-rescue/` instead.

This is arguably the larger half of the problem: the write-side idea above
stops malformed memories being created, but nothing today makes memory
*survivable*. Candidate fix: have `lrh sessions sync` mirror `memory/`
alongside `*.jsonl` under the same archive root, with the same never-replace-
with-a-smaller-source invariant. That would also give `authored_by` filtering
a durable corpus to operate over, and would close the gap without a new
mechanism — memory is already path-keyed the same way transcripts are.

**Status:** Closed 2026-08-21. Both gaps designed and implemented via
`PROP-LRH-MEMORY-COMMAND` (`project/design/proposals/adopted/lrh-memory-command/00_proposal.md`)
and its four implementing work items, all now resolved: `WI-LRH-MEMORY-WRITE-SIDE`
(`lrh memory write`/`list`/`validate`/`repair`, PR #570), `WI-LRH-MEMORY-ARCHIVE-SIDE`
(`lrh memory sync`, PR #583), `WI-LRH-MEMORY-READ-SIDE` (`lrh memory read`/`search`,
PR #594), and `WI-LRH-MEMORY-PORTABILITY` (`lrh memory export`/`import`/`transfer`,
PR #589).

**Related:** `experimental/rescue_claude_sessions/findings.md` (full evidence,
per-bucket counts, and the interleaving analysis);
`experimental/rescue_claude_sessions/README.md`; PR #561.

## Codex export durable-archive gap: stopgap tooling and the shipped fix

**Idea (as scoped then):** `WI-CODEX-EXPORT-DURABLE-ARCHIVE-DEFAULT`
(now `project/work_items/resolved/`) is the real fix — makes `/lrh-codex-export`
durable-archive-first by default instead of `${TMPDIR:-/tmp}`, adds per-attempt
metadata, and covers full migration UX. It `depends_on:
WI-CODEX-CONVERSATION-EXPORT-SKILL, WI-SESSION-ARCHIVE-SYNC-RECONCILER` and
bundles a skill rewrite, tests, and docs — not something to wait on for the
immediate problem of exports already stranded in OS temp storage.

**Stopgap shipped instead:** `experimental/rescue_codex_exports/` — two
scripts (`find_exports.py` read-only scan/classify, `move_exports.py`
copy-verify-delete migration) that find `lrh-codex-export-*` directories
under an arbitrary root and consolidate them into `~/.lrh/private/codex/`,
the location `SKILL.md` Step 2 then documented as the durable alternative. Covers Required Change #5 of the work item above
("import/migrate existing... export directories... into the durable
archive") narrowly, not the rest of its scope. `<dest>/MIGRATION_LOG.md`
records every directory's origin so nothing moved by this tool loses
provenance.

**Status:** The work item above is resolved (PR #579): routine captures now go
to the durable session archive. `WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST` is the
follow-up that closes the loop, by importing the exports this stopgap had
collected under `~/.lrh/private/codex/` with `lrh conversation
import-codex-exports`. The source directories were left in place.

**Related:** `experimental/rescue_codex_exports/README.md`;
`project/work_items/resolved/WI-CODEX-EXPORT-DURABLE-ARCHIVE-DEFAULT.md`;
`project/work_items/resolved/WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST.md`.

---

## Reduce Codex export friction across session setup, installation, and guidance

**Noted:** 2026-09-10, while dogfooding `/lrh-codex-export` in Codex. Two
avoidable setup issues appeared before the export could be verified: the
active `lrh` executable was an older installed build that did not expose the
already-implemented `current-codex-thread-id` command, and the Codex session
sandbox did not permit writes to LRH's default durable archive under
`~/.local/share/lrh/session-archive`. A separate session also showed that the
Codex desktop UI's **Copy Deeplink** action can provide the missing thread ID
as `codex://threads/<UUID>` when `CODEX_THREAD_ID` is not injected.

**Idea:** Treat this as a small cross-boundary friction-reduction effort:

1. **Session configuration (user/app-owned):** document or standardize adding
   `~/.local/share/lrh/session-archive` (or its parent
   `~/.local/share/lrh`) to the Codex session's writable directories, so the
   durable private archive does not require repeated approval. Keep the
   archive outside the Git worktree and preserve restrictive permissions.
2. **Installation freshness (environment-owned):** ensure environment
   bootstrap runs `scripts/develop` and the active `lrh` executable points at
   the current checkout. Optionally diagnose a stale installation when a
   command present in the checkout is absent from the installed CLI.
3. **Documentation and skill guidance (LRH-owned):** add Copy Deeplink as a
   supported explicit-thread-ID fallback, explain extraction of the UUID from
   `codex://threads/<UUID>`, and retain the prohibition on scraping
   undocumented Codex storage. Consider a clearly diagnosed fallback to an
   available `CODEX_THREAD_ID` when the resolver command is unavailable.

**Status:** Deferred — the first item depends on Codex session configuration
outside this repository, the second belongs in environment/bootstrap
maintenance, and the third is a small documentation/skill change. Do not
change LRH's durable archive default to `/tmp`; that would trade away the
durability this workflow is intended to provide. Revisit as a focused
follow-up to the Codex export work, with separate acceptance evidence for
session writability, installation freshness, and deeplink-based recovery.

**Related:** `src/lrh/cli/main.py` (the resolver is already registered);
`src/lrh/skills/lrh-codex-export/SKILL.md`;
`docs/conversations/codex_export.md`;
`docs/reference/cli/conversation.md`;
`scripts/develop`;
`project/work_items/resolved/WI-CODEX-EXPORT-DURABLE-ARCHIVE-DEFAULT.md`.

---

## `/lrh-assess` skill — not yet warranted

**Noted:** 2026-08-21, during WS-SKILLS retrospective after all workstream
items resolved.

**Background:** `WS-SKILLS` (`project/workstreams/resolved/WS-SKILLS.md`)
described Stage 3 workflow skills as `/lrh-work-item`, `/lrh-workstream`, and
`/lrh-assess`. The first two were implemented and their work items resolved.
`/lrh-assess` was never promoted to a work item; the workstream closed without
it. No work item, backlog entry, or decision record for `/lrh-assess` existed
anywhere in the control plane as of the date above.

**Original intent:** The WS-SKILLS summary describes LRH's Apple Notes workflow
steps as "assess → design → create workstream → create work item." The `assess`
step was the session-opening triage: survey project state, synthesise
priorities, recommend what to work on next.

**Analysis:**

`/lrh-work-remains` (`.claude/skills/lrh-work-remains/SKILL.md`) reads the
same signals (open PRs, work items, workstreams, `lrh snapshot current_focus`)
but is oriented retrospectively — "what's unfinished?" — and is report-only by
design; it "does not offer to act on any finding." The genuinely missing piece
would be prospective synthesis: given current state, recommend the
highest-value next action with rationale.

That prospective question is, however, already largely answered by the
structured planning artifacts: the active workstream's `stage` +
`exit_criteria` fields, `lrh work-items readiness --status proposed`, and
`lrh snapshot current_focus` together deterministically identify the next ready
item in most sessions. The session-opening question "what's next on this
workstream?" is answered correctly in two tool calls — a skill for it would add
maintenance cost (two-file mirror: `src/lrh/skills/` + `.claude/skills/`)
without a proportionate reduction in friction.

Extending `/lrh-work-remains` with a `--plan` mode was considered and
rejected: the skill's strict report-only identity is its most important safety
property; mixing retrospective accounting with prospective action
recommendations would erode that.

**Decision:** Do not implement `/lrh-assess` as a separate skill. Re-evaluate
if a pattern emerges where session-start triage is consistently painful despite
using `/lrh-work-remains` + workstream/work-item reads. If that pattern
emerges, prefer a `--plan` flag on `/lrh-work-remains` over a new skill only
if the prospective output is genuinely separable from report-only; otherwise
implement as a new skill at that time.

---

## Stale-candidate triage and cleanup workflow

**Noted:** 2026-08-23, after a `/lrh-work-remains` session surfaced repo-wide
stale-candidate noise that did not belong to the just-completed session: many
old branches, open PRs, unresolved/outdated PR threads, active/proposed work
items, active workstreams, and `status: in_progress` execution records. A
fresh tracked-file scan in this checkout confirmed the committed control-plane
side of that residue, while the `/lrh-work-remains` report itself supplied the
GitHub/worktree evidence for the remote/runtime side. Together they showed a
repo-wide artifact hygiene problem rather than a one-session loose end.

**Problem:** `/lrh-work-remains` correctly refuses to auto-classify
cross-session candidates, but the resulting report leaves a large manual
follow-up surface. Some candidates are probably legitimate active work; some
are expected residue from this repository's no-delete-branch-on-merge posture;
some may be stale closeout/control-plane debt; and some may belong to other
active sessions or worktrees. Without a designed triage path, every
end-of-session audit can rediscover the same backlog and either bury real
follow-up work under expected noise or tempt an agent to clean up repo-wide
state without enough ownership evidence.

**Idea:** Design a stale-candidate triage workflow that consumes the same
signals as `/lrh-work-remains` but produces an explicit disposition list:
keep-active, closeout-needed, branch cleanup candidate, PR triage candidate,
work-item/workstream reconciliation candidate, or cross-session-owned. The
workflow should use tracked `git grep` counts for committed artifact state,
GitHub PR/branch metadata for remote state, `git worktree list` for local
ownership clues, and work-item/workstream frontmatter for assigned agents and
blocked state. It should be report-first and gated before mutation; any
cleanup implementation should probably split into separate work items for
execution-record closeout reconciliation, branch/PR hygiene, and planning-tree
artifact reconciliation rather than one sweeping cleanup.

**Status:** Tracked, not yet designed. Do not turn this into an automatic
cleanup pass inside `/lrh-work-remains`; that skill's report-only boundary is
the safeguard that exposed the problem clearly. `WI-SKILLS-LRH-WORK-AUDIT`
already covers batch work-item drift detection and stale `in_progress` /
orphaned-PR forensics; this backlog entry is broader branch/review-thread/
closeout triage and should align with that work rather than fork a competing
design. Start with a design proposal or thin investigation work item that
defines disposition categories, evidence requirements, and human confirmation
gates.

**Related:** `/lrh-work-remains`;
`project/design/proposals/adopted/lrh-gate-policy/00_proposal.md`;
`project/memory/decisions/DEC-GATE-POLICY-CASCADE.md`;
`project/work_items/proposed/WI-LRH-SEARCH-COUNT-PROVENANCE.md`.

---

## Triage unresolved review threads left on merged PRs

**Noted:** 2026-08-23, during `/lrh-work-remains` after the
skills-target-aware install workstream had been resolved. The read-only
review-thread check found that session-touched PRs #504 and #540 had all
threads resolved, but already-merged PR #539 still had six unresolved review
threads and already-merged PR #513 still had three unresolved review threads.

**Problem:** LRH currently allows a PR to be merged and closeout records to be
landed while GitHub review threads remain unresolved. Some unresolved threads
may be intentionally superseded by follow-up work, some may be stale/outdated
review UI residue, and some may still describe real defects that should have
been converted into work items or follow-up PRs. Leaving them untriaged makes
later `/lrh-work-remains`, `/lrh-review-response`, and closeout archaeology
noisy: the same unresolved threads can keep reappearing without a durable
disposition.

**Idea:** Design a small review-thread triage workflow for merged PRs. It
should classify each unresolved thread as resolved-by-merge, resolved-by-later
PR, obsolete/outdated UI residue, needs follow-up work item, or needs immediate
fix. The workflow should record evidence for the disposition without mutating
GitHub state until a human approves the action, and should decide whether the
durable record belongs in execution closeout notes, design backlog, work-item
frontmatter/body, or a dedicated review-thread disposition artifact.

**Status:** Tracked, not yet designed. Start with PR #539 and PR #513 as the
first dogfood cases because they are already merged, tied to recent
skills-target-aware/Codex/Antigravity work, and have known unresolved thread
counts from the 2026-08-23 `/lrh-work-remains` run.

**Related:** PR #539; PR #513; `/lrh-work-remains`;
`/lrh-review-response`; `/lrh-closeout`;
`project/design/backlog.md` entry "Stale-candidate triage and cleanup
workflow".

---

## Dogfood data point: `lrh-codex-export` over-asked once on an explicit invocation

**Noted:** 2026-08-23, across ~5 real Codex invocations of
`/lrh-codex-export` since `WI-CODEX-EXPORT-INVOCATION-FLAG-REMOVAL`
(PR #601) replaced `disable-model-invocation: true` with `when_to_use`
guidance plus an explicit Step 3 "confirm before writing" instruction (skip
condition: the user's own message this turn already explicitly requested
the export by name or thread id — not merely because `CODEX_THREAD_ID`
happened to be set).

**Observation:** 4 of 5 runs behaved exactly as designed. The 5th over-fired:
Codex asked for confirmation on an explicit, by-name `/lrh-codex-export`
invocation, where the skill's own skip condition plainly applied and should
have suppressed the ask. When the user pushed back ("Does the skill require
you to get that confirmation given that I explicitly invoked it?"), Codex
self-corrected — citing the skill's own skip-condition text — and proceeded
without further prompting. No case of the opposite, unsafe failure (silently
skipping the confirm when it should have asked) has been observed in any of
the 5 runs.

**Why this is expected, not a regression to chase:** Step 3 is a prose
instruction interpreted per-invocation, not a platform-enforced mechanism
like `lrh-self-review`'s `disallowed-tools: Skill` recursion guard (see
`DEC-SELF-REVIEW-RECURSION-GUARD`). A prose gate can misfire in either
direction because it depends on the invoking model correctly applying a
written rule to its own immediate context. The observed failure mode
(over-asking on a case that should skip) is the safe direction — it costs a
moment of friction, not a silent unsafe write. For the current Codex target,
`src/lrh/skills/lrh-codex-export/agents/openai.yaml` sets
`policy.allow_implicit_invocation: false`, so an implicit-invocation unsafe
path is not available in the configuration this entry is describing. Every
dogfood round to date has been some form of explicit by-name invocation.

**Idea:** Not proposing a fix — this is "good behavior with a safety-oriented
asterisk," per explicit user framing, and there is no known way to make a
model's own prose-instruction-following deterministic short of a
platform-enforced mechanism (which doesn't exist for this class of gate).
Worth two things instead: (1) keep this as a durable record of the observed
failure rate and safe over-ask direction, so a future regression has a
baseline to compare against; (2) if the Codex target policy ever changes to
permit implicit invocation, or if another target adopts this skill with a
different invocation policy, re-evaluate whether Step 3's wording still
covers that broader surface adequately.

**Status:** Tracked as an observation, not an open defect. No action needed
unless: (a) the unsafe direction (silent skip when it should ask) is
observed, which would warrant urgent re-review of Step 3's wording; or (b)
the over-asking rate rises enough to erode the friction-reduction that
motivated removing `disable-model-invocation` in the first place, in which
case revisit Step 3's skip-condition wording for clarity.

**Related:** `src/lrh/skills/lrh-codex-export/SKILL.md` Step 3;
`src/lrh/skills/lrh-codex-export/agents/openai.yaml`;
`project/work_items/resolved/WI-CODEX-EXPORT-INVOCATION-FLAG-REMOVAL.md`;
harness PR #601; agent memory `feedback_flag_removal_needs_confirm_gate.md`.

---

## Agents suggesting premature WI/proposal/workstream implementation while the filing PR is still unmerged

**Noted:** 2026-08-28, after an agent repeatedly reported
`/lrh-implement`/`/lrh-execute <WI-ID>` as a "next step" immediately after
filing a work item, while that item's own filing PR sat open and
unreviewed -- despite the correct sequencing already being documented in
`/lrh-work-item`'s own reference doc
(`src/lrh/skills/lrh-work-item/references/lrh-work-item-workflow.md:99-123`,
"Path 1 -- PR lifecycle" vs. Path 2). The failure wasn't missing
information -- it was paraphrasing past that material in a later,
unstructured "what's next" answer, disconnected from the skill invocation
that had the details loaded.

The gap is structural, not a one-off: `/lrh-proposal`
(`src/lrh/skills/lrh-proposal/SKILL.md:373-380`), `/lrh-workstream`
(`src/lrh/skills/lrh-workstream/SKILL.md:357-364`), and
`/lrh-work-remains` (`src/lrh/skills/lrh-work-remains/SKILL.md:92-96`,
whose entire purpose is preventing exactly this class of
conversational-recall drift) all share the same "report a
freely-composed next step" shape, with no rule connecting "filing PR
still open" to "don't suggest implementing yet." PR #602 (merged
2026-08-28) fixed a related but distinct problem -- a downstream
execution-safety consequence in `/lrh-implement` Step 5 if the premature
action is actually run -- not the reporting-accuracy problem of
suggesting it in the first place.

**Idea:** `WI-SKILLS-LRH-NEXT-STEP-REPORTING` was filed to fix this, with
a deliberately investigation-first scope: rather than pre-selecting a fix,
the executing session must first produce a repo-grounded decision matrix
(as its own standalone artifact, before any implementation commit --
not the `/lrh-implement` Step 9 execution record, which postdates the
implementation commit) covering at least (a) a documentation-only
`AGENTS.md` rule cited from each affected skill's reporting step, and (b)
a mechanical CLI-computed next-step command (in the same architectural
style as
`gate_staleness.py`/`confirm_fixes_batch.py`/`chain_defaults_status.py`)
that a skill calls and reports verbatim rather than composing freely.

**Status:** Resolved — 2026-12-15, `WI-SKILLS-LRH-NEXT-STEP-REPORTING`,
PR #941. The decision matrix is
`project/design/open_prerequisite_closing_questions.md` (D4, approved
2026-12-13): an inline rule at each report step, with the canonical text in
`src/lrh/skills/_shared/lifecycle-chain.md` under "Closing question: open
prerequisites first". It is wider than this entry's first framing: it covers
any open prerequisite (an unmerged filing or reopening PR, `blocked: true` or
a decision the report names as open, an unresolved `depends_on`) and the
closing question itself, including the desktop next-step box. It sits in seven
skills (`/lrh-execute`, `/lrh-land`, `/lrh-closeout`, `/lrh-work-item`,
`/lrh-proposal`, `/lrh-workstream`, `/lrh-work-remains`), and
`tests/packaging_tests/skills_open_prereq_closing_question_test.py` pins the
text at each site and install target.

Not chosen, per D4: an `AGENTS.md` rule (it applies only inside this repo,
while `lrh skills install --scope user` installs skills for every
repository), and a CLI next-action command, which D4 deferred unless a hook
needed more than readiness. The hook has since been built without one: the
opt-in `lrh hooks closing-question` (`WI-CLOSING-QUESTION-HOOK`, PR #983;
design D5). See "Deferred: a PreToolUse hook on the closing-question box", now
Closed, later in this file.

Remaining gap: the inline rule is advisory and reaches only a session that has
one of those skills loaded. Where the hook is enabled, it also denies a Claude
desktop next-step box that offers `/lrh-execute <WI>` or `/lrh-implement <WI>`
when that work item is not `proposed`, is not `blocked: false`, or has an
unresolved `depends_on` on `origin/main`. When no `WI-*` or `WS-*` ID directly
follows any command, it also checks IDs named elsewhere in the box, skipping
resolved ones (`WI-CLOSING-QUESTION-HOOK-UNADJACENT-IDS`). It does not check
other IDs once one follows a command, a box with no command, a workstream
target, free-text answers (the shape of the original
incident), or `AskUserQuestion` cards. The test named
above checks that the rule text is present, not that agents follow it.
Already-installed copies of the skills get the rule only after
`lrh skills install` is run again.

**Related:** `project/work_items/resolved/WI-SKILLS-LRH-NEXT-STEP-REPORTING.md`;
`project/design/open_prerequisite_closing_questions.md`; harness PR #941;
`src/lrh/skills/lrh-work-item/references/lrh-work-item-workflow.md`;
`src/lrh/skills/lrh-proposal/SKILL.md`;
`src/lrh/skills/lrh-workstream/SKILL.md`;
`src/lrh/skills/lrh-work-remains/SKILL.md`;
`src/lrh/skills/lrh-work-remains/references/remains-checklist.md`;
`src/lrh/skills/lrh-work-item/references/prior-art-check.md`;
`src/lrh/skills/lrh-implement/SKILL.md`;
harness PR #602; agent memory `feedback_wi_next_step_reporting.md`.

---

## `docs/reference/cli/memory.md` is stale relative to `WI-LRH-MEMORY-TRANSFER-SAFETY`'s real fix

**Noted:** 2026-08-28, while implementing `/lrh-doc-organize` phase 2
(PR #644, the `lrh memory` how-to guides) against
`project/audits/docs/docs-audit-2026-08-21.md`.

**Gap:** `docs/reference/cli/memory.md` (added by phase 1, PR #605) was
written before `WI-LRH-MEMORY-TRANSFER-SAFETY` landed its real fix
(PR #606, commit `9ebce502`). Two parts of that page are now stale:

1. The `import`/`transfer` sections' "Known gap" note still describes
   the *old*, unfixed behavior (unconditional, unsnapshotted same-agent
   overwrite). Actual current behavior: `--force` is required for
   *any* existing-destination overwrite (same-agent, legacy no-
   `authored_by`, or malformed — not just genuine cross-agent), and the
   destination's prior content is snapshotted to `<corpus>/history/`
   first (keyed by content hash) before every case except a genuine
   cross-agent mismatch.
2. The two links to `WI-LRH-MEMORY-TRANSFER-SAFETY` point at
   `project/work_items/proposed/...`, but the WI is now in
   `project/work_items/resolved/...` — both links are broken.

Not fixed as part of PR #644: this is a currency update triggered by a
merged WI landing, which is `/lrh-doc-work`'s job, not
`/lrh-doc-organize`'s (a structural-layout skill, one phase per PR,
scoped to the audit's own phased plan — fixing this here would be
scope creep against that constraint). PR #644's own new how-to guide
(`docs/how-to/move-memories-between-projects.md`) documents the
*current*, correct behavior directly, so the inaccuracy is isolated to
the phase-1 reference page.

**Idea:** Run `/lrh-doc-work WI-LRH-MEMORY-TRANSFER-SAFETY` to update
`docs/reference/cli/memory.md`'s "Known gap" sections and fix both
`WI-LRH-MEMORY-TRANSFER-SAFETY` link paths.

**Status:** Resolved — 2026-08-30. Fixed by PR #653 (merge `e2c5aa26`),
which rewrote the `import`/`transfer` overwrite sections and repointed both
`WI-LRH-MEMORY-TRANSFER-SAFETY` links to `resolved/`.

**Related:** `docs/reference/cli/memory.md` (both `import`/`transfer`
sections); `project/work_items/resolved/WI-LRH-MEMORY-TRANSFER-SAFETY.md`;
`project/audits/docs/docs-audit-2026-08-21.md`; PR #605 (phase 1), PR
#606 (the real fix), PR #644 (phase 2, where this was found), PR #653 (the
documentation fix).

## `/lrh-execute` catches an open WI-creation PR too late to save the human a wasted confirmation cycle

**Noted:** 2026-08-28, while landing `WI-PROJECT-SLUG-SYMLINK-RESOLUTION`
(PR #603 planning, PR #615 implementation) in a single session.
`/lrh-execute` was invoked against a WI-ID whose own creation PR (#603) was
still open. Step 1's readiness check (`lrh work-items readiness <WI-ID>`)
read the WI file from the local working tree, which still had it (the
session was sitting on the WI-creation branch), and reported
`prompt_ready: yes` with no warnings -- a false-confidence result, since
the file did not exist on `origin/main` at all. Only caught by manually
running `git status`/`gh pr view` outside any skill-enforced check.

`PR #602` (merged, commit `741bd46c`) has since fixed the underlying
silent-omission bug, but at `/lrh-implement` Step 5 (right before
`git checkout -b <branch-name>`), which `/lrh-execute` Step 3 inlines. By
that point in an `/lrh-execute` run, Step 1's readiness check, the
prior-art check, prompt-ID minting, the idempotence check, branch-name
derivation, and -- most significantly -- the Step 2 chain-authorization
gate (a full human confirmation of the run plan) have all already
happened. The bug can no longer actually corrupt anything, but a doomed
run still costs a human confirmation cycle before failing.

**Idea:** Add an earlier, redundant-but-faster-failing precondition check
to `/lrh-execute` Step 1 (both the `WI-ID` and `WS-ID` branches) that
detects an open PR introducing the target WI and stops before Step 1.5/
Step 2 run at all. Reuse/adapt `/lrh-land`'s existing primary-record
provenance-check algorithm (`references/land-workflow.md`) for the
matching logic rather than re-deriving one from scratch -- that section
documents three prior failed attempts at a similar WI/slug-matching
problem before a working algorithm landed, so expect the same difficulty
here.

**Status:** Resolved — 2026-08-29. `WI-EXECUTE-EARLY-CREATION-PR-CHECK` added
the check to `/lrh-execute` Step 1 (PR #651, commit `e540c888`): a hard stop
for a direct `WI-ID`, and skip-and-continue for a `WS-ID` candidate. PR #697
then moved the `git fetch` above both branches, so the `WS-ID` path no longer
reads a stale `origin/main`. This is the *enforcement* layer only. The
*reporting/suggestion* layer is tracked separately in "Agents suggesting
premature WI/proposal/workstream implementation", earlier in this file.

**Related:** `src/lrh/skills/lrh-execute/SKILL.md` Step 1;
`src/lrh/skills/lrh-implement/SKILL.md` Step 5;
`src/lrh/skills/lrh-land/references/land-workflow.md` (provenance-check
algorithm); `project/work_items/resolved/WI-EXECUTE-EARLY-CREATION-PR-CHECK.md`;
harness PR #602; `project/work_items/resolved/WI-PROJECT-SLUG-SYMLINK-RESOLUTION.md`;
`WI-SKILLS-LRH-NEXT-STEP-REPORTING` (the adjacent reporting-layer entry,
earlier in this file).

---

## `CLAUDE.md` `## Skills` index missing `/lrh-antigravity-export` and `/lrh-codex-export`

**Noted:** 2026-09-18, during `/lrh-execute WI-CLAUDE-CONVERSATION-EXPORT-SKILL`'s
prior-art research. That WI's own Required Changes text says to add a
`/lrh-export-claude` entry to `CLAUDE.md`'s `## Skills` index "following
the existing `/lrh-antigravity-export` and `/lrh-codex-export` entry
format" — but neither sibling skill actually has an entry there. Both are
documented elsewhere (`docs/conversations/codex_export.md`,
`docs/conversations/README.md`, `docs/conversations/conversation-capture-
options.md`), just never added to `CLAUDE.md`'s own index alongside the
other `/lrh-*` skills.

**Idea:** Add `/lrh-antigravity-export` and `/lrh-codex-export` entries to
`CLAUDE.md`'s `## Skills` index, one line each in the same style as the
existing entries (skill name, one-line description of scope/trigger).
Small, mechanical fix — likely foldable into the next work item that
touches this index, rather than warranting its own WI.

**Status:** Not yet filed as a work item. `WI-CLAUDE-CONVERSATION-EXPORT-SKILL`
adds only its own new `/lrh-export-claude` entry, not a backfill of the
two pre-existing gaps — that stays a separate, smaller cleanup.

**Related:** `CLAUDE.md` `## Skills`; `src/lrh/skills/lrh-antigravity-export/SKILL.md`;
`src/lrh/skills/lrh-codex-export/SKILL.md`;
`project/work_items/proposed/WI-CLAUDE-CONVERSATION-EXPORT-SKILL.md`.

---

## No backend-agnostic command records a late session pointer on an already-landed execution record

**Noted:** 2026-09-26, during PR #720's closeout follow-up. Three
ChatGPT-authored PR #720 execution records landed with
`session_transcript: pending`, because the ChatGPT conversation id was not
known at closeout time. Once the user supplied it, `lrh prompt
update-execution --session-transcript chatgpt:<id>` refused with "only
in_progress → landed is supported" (`src/lrh/prompt_workflow.py`), so PR
#738 had to edit the three `session_transcript:` lines by hand. `lrh
sessions link` already rewrites `session_transcript` on records of any
status, but only for Claude: it resolves a child id to a host id and
hard-codes `claude-app:<host>` (`src/lrh/sessions_workflow.py`,
`write_session_transcript_field`). So the gap is specifically
backend-agnostic: there is no command for a non-Claude pointer such as
`chatgpt:`, `codex-app:`, or `codex-cloud:`.

**Idea:** Add a narrow, backend-agnostic pointer-only update path. Either:

- accept `--session-transcript` alone on a `landed` record in
  `update-execution` (no `--status`/`--commit` required); or
- add a separate command such as `lrh prompt set-session-transcript
  --execution-id <id> --value <pointer>`.

In either form:

- validate the value against the open pointer grammar: any scheme-prefixed
  `<backend>:<id>` (the 2026-07-23 "Backend-Agnostic Session Pointer
  Grammar" entry in `project/memory/decision_log.md`, as enforced by
  `src/lrh/control/validator.py::_is_scheme_prefixed`) plus the `pending`
  and `none` sentinels. Named schemes such as `claude-app:`, `codex-app:`,
  `codex-cloud:`, and `chatgpt:` are examples, not an allowlist; a new or
  third-party backend's pointer must still be accepted;
- by default replace only `pending` (or a missing field), and require
  `--force` to overwrite a real pointer or `none`;
- leave `status`, `commit`, and `pr` untouched;
- reuse `_replace_or_insert_frontmatter_field`;
- add tests for landed-plus-`pending` succeeding, refusal to overwrite without
  `--force`, malformed schemes, and not-found/ambiguous ids.

Then update the CLI reference, the execution-records README, and
`/lrh-closeout` Step 8's `pending` reminder, which currently says to "update
it" without naming a command that can.

**Design note:** `PROP-LRH-SESSION-ARCHIVE-SYNC`'s "records immutable at
write time" principle is about fork continuity: a fork discovered later is
stitched in `project/sessions/index.jsonl`, never by editing a landed
record. It does not forbid resolving `pending`, which the executions
README defines as "a to-do". `lrh sessions link` already does exactly that
for Claude. A future WI should state this distinction explicitly.

**Status:** Deferred. The situation is rare: mostly non-Claude backends
whose pointer surfaces only after closeout. Hand edits are a workable
stopgap. Not yet filed as a work item.

**Related:** PR #720, #733 (closeout), #738 (manual pointer backfill);
`src/lrh/prompt_workflow.py` (`update-execution`,
`write_session_transcript_field`); `src/lrh/sessions_workflow.py`
(`_run_link`); `project/executions/README.md` (`session_transcript`
values); `project/memory/decision_log.md` (pointer grammar);
`src/lrh/control/validator.py` (`_is_scheme_prefixed`);
`project/design/proposals/adopted/lrh-session-archive-sync/00_proposal.md`.

---

## Safe tooling for the SHA-locked `gh pr merge` action that keeps tripping the auto-mode classifier

**Noted:** 2026-09-28, during `/lrh-land` closing PR #742. The exact merge
one-liner `/lrh-confirm-fixes` Step 8 and `/lrh-land` Step 6 compute
(`gh pr merge <pr-url> <mode-flag> --match-head-commit <sha>`) is fully
deterministic and already gated before it is ever presented: the SHA is
locked to a commit that has already passed CI-green, thread-resolution-
green, and REVIEW-LANDED-green checks, and the human has already given
live in-session authorization to run exactly this command. Despite that,
this session's auto-mode permission classifier denied the call outright
with no reason given ("the server-side auto mode classifier judged this
action dangerous (it gave no explanation)"), even though this project has
had many other merges go through the identical code path without issue.
Retrying it in any form is against the denial's own instructions, so the
only recourse was asking the user to run the identical command from their
own terminal — where it succeeded immediately.

**Idea:** This is a stereotyped, fully-computed, already-gated LRH action —
by the time the command is presented, the safety argument for running it
has already been assembled by the preceding workflow steps (exact SHA
lock, prior CI/review checks, live human authorization), not something
the classifier needs to re-derive from the raw shell command's shape. That
makes it a plausible candidate for a small, purpose-built, safely-scoped
invocation path instead of a raw `gh pr merge ...` shell call — e.g. a
dedicated `lrh land merge --pr <url> --match-head-commit <sha>` CLI
subcommand narrow enough that a classifier (or an explicit permission
rule keyed on it) can reliably recognize it as safe, distinct from an
unscoped `gh pr merge`. Would need to weigh a dedicated CLI subcommand's
added surface area against simpler alternatives: a documented Bash
permission-rule addition the user adds once in their own settings, or
accepting that this is a harness/classifier-level concern outside LRH's
control (and therefore not worth building LRH-side tooling around at all).

**Status:** Closed 2026-10-06. Filed as `WI-VCS-SAFE-OPERATIONS-BACKEND`
(PR #755) and implemented in PR #769: `lrh vcs merge`, a backend-neutral
SHA-locked merge (`src/lrh/vcs/`), now presented by `/lrh-land` Step 6 and
`/lrh-confirm-fixes` Step 8, with an audit
(`project/audits/2026-09-28-vcs-mutation-operations-audit.md`) and reference
docs (`docs/reference/vcs-backend.md`, `docs/reference/cli/vcs.md`). This
makes the command a single validated surface; it does not show the
classifier denial is avoided. The same command shape was denied once
(PR #742) and allowed later (PR #755), and the first real use of
`lrh vcs merge` (merging PR #769 itself) was allowed, which is one data
point, not evidence of a fix. What remains open and is not tracked elsewhere:
the other stereotyped actions (`create_branch`, `push_branch`,
`open_pull_request`, `resolve_review_thread`) exist only as documented
vocabulary, and the tracked `.gemini` Antigravity skills mirror is stale and
still presents the raw command.

**Related:** `src/lrh/skills/lrh-confirm-fixes/SKILL.md` Step 8 (Green
verdict's merge one-liner); `src/lrh/skills/lrh-land/SKILL.md` Step 6
(merge gate); PR #742 (the occurrence and its closeout); PR #755 and PR #769
(the work item and its implementation); agent memory
`gh_pr_merge_classifier_denial_handoff.md`.

---

## Deferred LRH Console L0 dogfood checks

**Noted:** 2026-10-05, while recording
`project/evidence/EV-LRH-CONSOLE-DESKTOP-L0-DOGFOOD.md` for
`WI-LRH-CONSOLE-DESKTOP-DOGFOOD`. The owner waived three required or
expected checks (items 1 to 3) for L0 closure and asked that they stay
tracked for later dogfooding. Item 4 passed on the owner's recollection only,
so it is listed for an explicit re-check.

**Idea:** Run these checks in a later dogfood session (L1 or L2), and record
the results as evidence:

1. **Chrome-absent fallback.** With Chrome unavailable (for example,
   temporarily renamed out of `/Applications`), **View > Open in Chrome**
   should read "not found: uses default browser", handoffs should use the
   default browser, and Server Details should record it. No automated test
   covers this path today. `apps/desktop/src-tauri/src/browser.rs` tests only
   link filtering and rate limiting, so a unit test with an injectable
   `chrome_available` would be a cheap complement.
2. **Forced workspace mismatch.** Show the **Incompatible backend** page when
   the backend serves a different workspace than requested. This is hard to
   set up by hand. A fake backend fixture in the supervisor tests may be the
   practical route.
3. **External-link handoff by hand** (checklist step 6). This needs a Serve
   page with a real external link. Revisit once L1 pages link out.
4. **A separately started `lrh serve` surviving an app-side failure.** Repeat
   checklist step 13 while forcing steps 12, 15, and 16.

**Status:** Items 1 to 3 waived for L0 closure; item 4 recalled, not recorded. Not yet a work item. File one when L1
dogfood sessions are planned, or fold the Chrome fallback unit test into
`WI-LRH-CONSOLE-DESKTOP-SETTINGS-POLISH`.

**Related:** `project/evidence/EV-LRH-CONSOLE-DESKTOP-L0-DOGFOOD.md` (Owner
decisions); `docs/how-to/lrh-console-local-dogfood.md` (Manual macOS
checklist); `WI-LRH-CONSOLE-DESKTOP-DOGFOOD`.

---

## Programmatic planning-state transitions (workstreams, work items, proposals)

**Noted:** 2026-10-04, while dogfooding the LRH Console. The owner noticed
that `WS-LRH-CONSOLE-LOCAL-DOGFOOD` was missing from Serve's "Active
workstreams" list. Serve was right: it lists only `status == "active"`
workstreams (`src/lrh/serve.py`). The workstream had stayed
`proposed`/`planned` while five of its six work items executed and resolved
(PRs #750 to #763). It was fixed by hand in PR #765.

The root cause is that no step in the chain moves a workstream from
`proposed` to `active`:

- `/lrh-execute` and `/lrh-implement` only read the workstream.
- `/lrh-closeout` accepts a workstream in either bucket when it closes one.
- Earlier activations were manual planning commits.

Closeouts in the same session also moved work items between status
buckets by hand, with `git mv` and hand-written path-reference rewrites.
Execution records are never moved between buckets; closeout updates only
their `status` and `commit` fields. In that session those fields were also
edited by hand with `sed`, even though `lrh prompt update-execution` already
does it. Each hand edit is a chance for a stale path or status. See
`project/design/workstream_schema_mvp.md` § Status semantics.

**Idea:** a programmatic LRH state-transition command that agents and skills
call, so a correct state update takes one call instead of a series of file
edits.

- **Command:** for example, `lrh workstreams transition <WS-ID> --to active`.
  It would:
  - move the file between status buckets;
  - set `status` and `stage`;
  - rewrite path references in other planning artifacts, leaving historical
    execution records alone;
  - validate the result;
  - report a diff, with a dry-run mode.
- **Execution records:** reuse `lrh prompt update-execution` for their
  `status` and `commit` updates rather than duplicate it.
- **Callers:** `/lrh-execute` when the first leaf starts under a `proposed`
  workstream, and `/lrh-closeout` when it resolves a work item or closes a
  workstream.
- **Later:** the same pattern for work items (`proposed` to `resolved`) and
  proposals (`proposed` to `adopted`).
- **Cheaper complement:** an `lrh validate` warning for a `proposed`
  workstream with resolved or in-progress leaves. This is the reverse of the
  existing `PLANNING_ACTIVE_WORKSTREAM_NO_ACTIONABLE_LEAF` warning.

**Status:** Not yet a work item. It was deferred so it would not interrupt
the L0 dogfood sessions. File it as a work item, or as a small workstream
starting with the validate warning, when planning tooling is next in focus.

**Related:** PR #765 and
`project/executions/AD_HOC/2026_10_04_15_06_24_ACTIVATE_WS_LRH_CONSOLE_LOCAL_DOGFOOD.md`;
this entry's own record,
`project/executions/AD_HOC/2026_10_06_04_37_49_BACKLOG_PLANNING_STATE_TRANSITIONS.md`;
`lrh prompt update-execution` and
`src/lrh/skills/lrh-closeout/references/closeout-workflow.md` (execution-record
updates);
`project/workstreams/active/WS-LRH-CONSOLE-LOCAL-DOGFOOD.md`;
`src/lrh/control/planning_tree.py` (existing planning warnings);
`src/lrh/skills/lrh-closeout/SKILL.md` (decision matrix).

---

## Effort estimates for work items (dependency-map duration and critical path)

**Noted:** 2026-10-07, while revising `PROP-LRH-CONSOLE-VISUAL-LANGUAGE` (Revision 2, Q4). The
ChatGPT Workstream Analyzer that inspired the LRH Console L1 dependency map shows an effort size
(S, M, or L) on each card and a "critical path" count.

LRH work items have no effort or duration field (`src/lrh/control/validator.py`). The L1 rules in
`project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md:250` rule out invented
duration or critical-path claims. The owner decided to drop both from L1, keep a visible "not
modeled yet" slot in the views, and track estimates here.

**Idea:** an optional, explicitly sourced estimate on work items, with a computed critical path
labelled with its method. Design questions:

- **What is estimated:** effort, elapsed time, or both, kept separate as the dogfood proposal
  asks.
- **How:** a size scale or hours, plus uncertainty and capacity assumptions.
- **Who sets it, and how it is validated:** estimates need provenance, and should flag when
  stale.
- **How critical path is computed and labelled:** without estimates, only a "longest dependency
  chain" can be shown honestly.

**Status:** Not yet a work item. Revisit after the L1 dependency map ships and real planning
questions show whether estimates would change decisions.

**Related:** `project/design/proposals/proposed/lrh-console-visual-language/00_proposal.md`
(Revision 2, Q4); `project/design/proposals/proposed/lrh-console-local-dogfood/00_proposal.md`
(§5, the Duration row); `WS-LRH-CONSOLE-LOCAL-DOGFOOD`.

---

## Document the "Deny & chat" pattern for tool-confirmation dialogs in user-facing docs

**Noted:** 2026-10-05, during an interactive session where an agent prompted
a tool permission dialog (for installing lint tools). Rather than clicking an
option or denying the tool call to chat normally, the user typed a clarifying
question ("are those lint tools in a conda environment?") directly into the
dialog's feedback / alternative instruction text field. Because agent harness
run loops (such as Antigravity and Claude Code) route dialog feedback into the
model context as a tool-execution error or exception response within an active
execution step, the agent did not answer the conversational question in chat
and instead continued executing or attempting workarounds. Stopping the agent
and asking the question in the normal conversation channel immediately restored
conversational communication.

**Idea:** Explore adding a user-facing agent usage guide / documentation topic
(e.g., under `docs/explanation/` or `docs/how-to/`) explaining the anatomy of
tool permission dialogs and best practices for human-agent interaction:

1. Explain how permission dialog inputs work under the hood: text entered in
   a permission rejection or feedback field is delivered to the agent model as
   a tool execution result / exception payload within an ongoing task step,
   rather than as a conversational prompt turn in the main chat.
2. Document the "Deny & chat" pattern: when a user has a question, wants
   clarification, or wants to redirect strategy, the recommended idiom is to
   deny or stop the tool execution and type the question into the primary
   chat conversation, rather than typing conversational inquiries into tool
   permission feedback inputs.
3. Provide examples of when inline tool feedback *is* appropriate (e.g.,
   specific command flag substitutions or parameter corrections that the
   executing subagent or loop is expected to consume immediately) versus when
   to drop back to normal conversation.

**Status:** Tracked as a design suggestion; not yet scoped into a doc work
item.

**Related:** `docs/`; `project/memory/decisions/DEC-AGENT-EXECUTED-MERGE-GATE.md`;
`project/assistants/`; Antigravity / Claude Code agent permission dialog
semantics.

---

## Mandatory yield instruction for agent rules when tool denial contains user questions or redirect instructions

**Noted:** 2026-10-05, following the tool-confirmation confusion where an
agent received a user question via a tool rejection / alternative instruction
payload and attempted to continue the task workflow rather than pausing to
answer the user. In autonomous agent loops, prompt templates and tool
execution protocols typically treat tool failures as errors to be diagnosed
and recovered from autonomously unless an explicit rule mandates an
immediate stop or yield.

**Idea:** Explore adding a mandatory yield instruction to agent policy rules
(e.g., in `AGENTS.md`, `CLAUDE.md`, or role-specific assistant policies in
`project/assistants/`):

When a tool execution rejection or error payload contains a direct user
question, instruction to halt, or strategic conversational redirect (as
distinguished from actionable command-flag substitutions or parameter
corrections intended for the executing step to consume directly):

1. The agent must immediately cease automated execution steps, background
   tasks, or subagent dispatch.
2. The agent must not attempt alternative tool calls or error-recovery
   routines.
3. The agent must immediately yield back to the user, answering the question
   or acknowledging the redirection in the primary conversational turn.

Investigate how this instruction interacts with subagents (e.g., subagent task
runners receiving tool denials) and whether agent harness platform hooks or
prompts can detect user-question payloads reliably.

**Status:** Tracked as a design suggestion; not yet designed or implemented.

**Related:** `AGENTS.md`; `CLAUDE.md`; `project/assistants/`;
`project/design/proposals/adopted/lrh-gate-policy/00_proposal.md`;
`project/memory/decisions/DEC-GATE-POLICY-CASCADE.md`.


## LRH Console UX feedback from the first interactive dogfood (layout redesign input)

**Noted:** 2026-10-08, from the owner's first substantive use of LRH Console with
`lrh serve --interactive` (PR for `WI-LRH-CONSOLE-INTERACTIVE`). Tracing, selection,
Escape, filters, and the table all worked as intended. The feedback below is about
navigation steps and use of screen space. Take it as one input to the layout
redesign (`WI-LRH-CONSOLE-MAP-OUTLINE-LAYOUT` and any frame work that follows),
not as separate patches: several items interact, and fixing them one at a time
would lock in choices the redesign should make together.

**Behaviors that are as specified today but should be revisited in the redesign:**

- **Filtered cards leave gaps.** `WI-LRH-CONSOLE-INTERACTIVE` deliberately hides
  filtered cards with `visibility: hidden` so the grid does not jump. In practice,
  hiding Done leaves a tall, mostly empty map. The redesign should decide whether
  filtering re-lays out (collapsing space, perhaps server-side via a query
  parameter so the no-script path agrees) and how to keep the user oriented when
  it does.
- **Filters scroll out of view, and the sidebar scrolls with the content.** The
  filters live in the map header, and the frame scrolls as one page. Consider
  separate scroll regions for the sidebar and the main area, and a non-scrolling
  controls bar in the view (preferred over the top bar or the OS menu bar).
- **The in-page theme switch and Settings > Appearance are independent.** The
  switch is per page and per server address; Appearance is the lasting app
  setting, and the Settings window follows only Appearance. Decide whether the
  switch should drive Appearance, be hideable from Settings, or become an
  optional top-bar widget.

**Suggestions:**

- **Content first.** Show the cards before the explanatory text. Move build and
  debugging details (fingerprint, diagnostics, method notes) below the view,
  behind a UI toggle or a Settings option.
- **Sidebar.** Put Statusboard (and other frequent views) above the collapsed
  All projects group, open it by default, and remember its open or closed state
  across navigation and between app runs. Let Settings choose which views the
  sidebar shows.
- **Pinned views and project groups,** in the style of Claude or Codex, to cut
  the steps from launch to a map (today: home, All projects, project,
  Dependency maps, view).
- **Less vertical height.** The single-lane L1 view is very tall. Brainstorm
  alternatives, including a variant of the outline idea in which each
  category's cards flow to the right as a tree rather than an indented list.

**Constraints to keep:** every view must still work without scripts; colors must
stay CVD-safe (never red versus green alone); filters must never hide an
unfinished item that a shown item needs.

**Added from the L1 dogfood (2026-10-12, `project/evidence/EV-LRH-CONSOLE-L1-DOGFOOD.md`):**

- **Filtered cards leave gaps** is now its own item, `WI-LRH-CONSOLE-MAP-FILTER-COLLAPSE`:
  the owner hit it in three of four runs.
- **Map width and scrollbar.** The LCATS worldcon-2026 map is wider than a
  default window, and the horizontal scrollbar sits at the bottom of the page,
  so the owner had to scroll down to reach it. Keep the map's own scrollbar in
  view, or fit the map to the window. In the Chrome comparison the owner added:
  "the bottom scrollbar only appears if the page is not super-wide, and when it
  does appear you have to scroll all the way to the bottom to see it", so this
  happens in Chrome as well as the app.
- **Tangled lines.** "The square icons all seem to go through each other, and if
  there is a partial order it isn't clear." This is the target of
  `WI-LRH-CONSOLE-MAP-OUTLINE-LAYOUT`.
- **Statusboard card height.** Statusboard cards "are rather tall and have some
  information that might go in details". Move secondary fields behind a
  disclosure so more projects fit on a screen.
- **"Work remains" per lane (L2 idea).** A button that asks an agent to report
  remaining work for a lane, as `/lrh-work-remains` does in a session. Agent
  dispatch is switched off in Serve today (`agent_dispatch: false`), so this
  waits for the L2 plan.

---

## LRH profiles: support `hybrid` and `local` profile modes

**Noted:** 2026-10-09, while deciding PROP-LRH-PROFILES. Profiles are `global`
mode only in v1: `meta init --profile X` writes `mode = "global"` explicitly,
and a profile config without a `[workspace] mode` key already falls back to
`global` (`src/lrh/meta/workspace.py:1064-1069`).

**Deferred because:** v1 only needs isolated global Meta workspaces. A hybrid
profile would need a local catalog root outside the profile directory, which
conflicts with the self-contained, relocatable layout. A local profile is
largely meaningless, since local mode is chosen by `.lrh/config.toml` discovery
rather than a profile. Revisit if a real need appears.

**Source:** `project/design/proposals/proposed/lrh-profiles/00_proposal.md`
(Decision 3); owner decision recorded in this session.

---

## LRH Console: revisit Save-in-override once profiles land

**Noted:** 2026-10-22, while choosing option B for
`WI-LRH-CONSOLE-SAVE-ENV-OVERRIDE-GUARD` (PROP-LRH-PROFILES Decision 8). That
item shows the saved values and a warning under an `LRH_CONSOLE_*` override.

**Revisit when:** the Console stage of WS-LRH-PROFILES lands. With
`LRH_CONSOLE_PROFILE`, an override session could save to its own profile's
config file, which would make the preload and warning unnecessary. An override
combined with the default profile would still touch the shared file. Decide
whether to drop, keep, or narrow the preload and warning, and whether Save
under an override should target the active profile.

**Why deferred:** it depends on Console profiles, which are not built yet, and
the interim fix is small. File a work item during the Console stage.

**Source:** `project/design/proposals/proposed/lrh-profiles/00_proposal.md`
(Decision 8); `d52bd183`; PR #776.

---

## Open questions: how claude.ai account plugins reach Claude Code cloud sessions

**Noted:** 2026-11-06, while dogfooding the `lrh` plugin marketplace from
`WI-SKILLS-CLAUDE-PLUGIN-EXPORT` (PR #859) in claude.ai/code and in cloud
sessions started from the Claude desktop app. Anthropic's documentation
covers synced plugins only for Cowork and terminal sessions
(`plugins/loading.md`, "Plugins synced from claude.ai"). Everything known
about cloud sessions comes from our own observations, so this entry keeps
the open questions in one place. When a plugin misbehaves later, start
here.

**What is established** (observed, 2026-11-06):

- New cloud sessions, started from claude.ai/code or the desktop app, load
  account plugins as `<name>@synced`. This holds with or without a
  repository attached, and for marketplace-added as well as uploaded
  plugins.
- A desktop-started cloud session for `xenotaur/taurworks`, created
  2026-09-21 and resumed repeatedly since, had current account skills
  (they re-synced on resume, `CLAUDE_CODE_SYNC_SKILLS=1`). But
  `~/.claude/plugins/synced/<org>_<account>/` was empty, and
  `claude plugin list` said "No plugins installed". A new session on the
  same repository had `lrh:` at once.
- `/reload-plugins` is refused in cloud sessions ("isn't available over a
  remote connection in this session"), however they were started.
- Only the prefixed `/lrh:lrh-*` names run in a cloud session without the
  repository's own LRH skills.

**Open questions:**

1. **Creation-time sync or pre-sync session?** The taurworks session
   predates every plugin on the account (the probe plugins are from
   2026-10-26), and its environment reported `CLAUDE_CODE_VERSION=2.1.42`.
   Two explanations fit:
   - (a) cloud sessions take account plugins only when created;
   - (b) sessions created before plugin sync existed never get it, while
     newer sessions might pick up later changes.

   The docs say "start a new session", which is right under both.
2. **Does a newly enabled plugin reach an existing, post-sync session?**
   This would settle question 1. A session created after 2026-10-26 that
   later gains a newly enabled account plugin would show which
   explanation holds.
3. **Does a running or new session pick up a change to an already-enabled
   plugin?** For example, a skill edit merged to `main`.
4. **Does a personally added GitHub marketplace with Sync automatically
   re-sync on push?** Only the first sync after PR #859's merge was
   observed. claude.ai labels the plugin `v1`, while `claude plugin list`
   says "Version: unknown". Whether that label changes on later syncs is
   also unknown.
5. **Can a plugin toggle reach a running Claude Code cloud session by a
   background path?** Anthropic describes this for cloud Cowork sessions.
   It is untested for Claude Code cloud sessions.

**Symptoms to match against:**

- A plugin missing from an **older** cloud session, but present in a new
  one: questions 1–2. Record the old session's creation date,
  `CLAUDE_CODE_VERSION`, and whether
  `~/.claude/plugins/synced/*/` is empty.
- A skill change not showing up in **new** sessions after it merged:
  question 4. Check the plugin's last-update time under Customize >
  Plugins.
- A skill change not showing up in an **existing** session: question 3.
  Expected for now; start a new session.

**Idea:** No work item yet. Answer these opportunistically as they come up,
and record each observation here or in a dogfood execution record. If
question 1 resolves to (b), soften the "created after you enabled the
plugin" bullet in `docs/how-to/use-lrh-with-agent-assistants.md` §5.

**Source:**
- `project/executions/WI-SKILLS-CLAUDE-PLUGIN-EXPORT/2026_11_06_21_08_36_WI_SKILLS_CLAUDE_PLUGIN_EXPORT_DOGFOOD.md`
- `project/executions/AD_HOC/2026_11_06_23_53_51_CLAUDE_PLUGIN_NEW_SESSION_CLOSEOUT.md`
  (the PR #862 review notes)
- PRs #859, #861, #862

---

## ChatGPT export: `## When to use` placement edge cases

**Noted:** 2026-10-11, in the PR #810 closeout
(`WI-SKILLS-CHATGPT-EXPORT-HARDENING`, deferred follow-up 2).

When `description` plus `when_to_use` exceeds 1024 characters,
`lrh skills export --target chatgpt` moves the guidance into a generated
`## When to use` section. `_insert_when_to_use_section` in
`src/lrh/skills/exporter.py` places it:

- after the body's H1 title, when that title is the first non-blank line
  (up to 3 spaces of indent);
- otherwise at the top of the body.

The output is always valid Markdown and never alters existing body text. Four
cases give a poor result:

1. **Leading HTML comment** (a license header or lint pragma) before
   `# Title`: the section lands above the comment, before the title.
2. **Setext H1** (`Title` over `=====`): not recognized as a title, so the
   section goes to the top.
3. **The body already has a `## When to use` heading:** the bundle gets two
   sections with that heading.
4. **CRLF body whose H1 is its unterminated last line:** the section uses LF,
   because the newline is taken from the H1 line only.

**Deferred because:** no canonical skill hits any of these. Every canonical
skill's body opens with an ATX H1 as its first non-blank line (most as
`# <name> Skill`), uses LF, and has no `## When to use` heading, and only a few
take the section path at all (four as of 2026-12-04). Review round 1 of
PR #810 deliberately narrowed placement to "first non-blank line", after
three consecutive Markdown edge-case findings, rather than grow a partial
CommonMark parser.

**Idea:**

- Fix case 3 first, since it is the most plausible: skip insertion, or use a
  distinct heading, with a notice.
- Optionally fix case 1, a narrow skip of leading `<!-- … -->` blocks.
- Document cases 2 and 4 as known limits unless a third-party skill source
  needs them.

**Source:**
`project/executions/AD_HOC/2026_10_11_01_25_43_WI_SKILLS_CHATGPT_EXPORT_HARDENING_IMPL_CLOSEOUT_NOTE.md`;
`project/executions/AD_HOC/2026_10_10_05_51_39_WI_SKILLS_CHATGPT_EXPORT_HARDENING_IMPL_DELTA_SELFREVIEW.md`;
PR #810.

---

## Review the interim "sessions that create planning artifacts stay open" rule for generalization

**Noted:** 2026-12-11, in session triage. The triage controller called the
work-dashboard design session done once its planning PRs (#893, #895) merged,
although `WI-LRH-STEWARD-SNAPSHOT-SCHEMA` was still `proposed`. The maintainer's
practice is the opposite: a session that created a design, proposal, workstream
or work item stays open until that work is done or explicitly handed off.

**Interim decision:** a rule in the maintainer's user-level `~/.claude/CLAUDE.md`
(local, not in this repo). If a session created a planning artifact that is
still open, it must not propose closing or archiving itself; merging the
planning PR does not finish it. It offers instead to (1) implement it in the
same session (`/lrh-execute <WI>`), (2) write a handoff prompt for a new
session, or (3) in the Claude desktop app, start sub-sessions, one per
independent work item, in `depends_on` order.

**Deferred because:** the user-level file was the fastest way to reach every
Claude Code session in every repository. It has known limits: it is
Claude-only (not Codex or Gemini), advisory, and not version-controlled.
Moving it into the skills needs a work item.

**Idea:** review the rule after some use and decide whether to generalize it:

- Add a closing "who carries this forward" step to `/lrh-design` Step 4
  (`src/lrh/skills/lrh-design/SKILL.md:125-129`), `/lrh-proposal`,
  `/lrh-workstream` (`src/lrh/skills/lrh-workstream/SKILL.md:405-407`) and
  `/lrh-work-item` (`references/lrh-work-item-workflow.md:99-128`), plus a
  `/lrh-work-remains` check that an artifact this session created is still
  open.
- Keep sub-session spawning conditional on the backend: skills are rendered
  to `.agents/` and `.gemini/` too
  (`src/lrh/skills/lrh-create-skill/SKILL.md:8-9`), and starting sessions is
  a Claude desktop app tool. A handoff prompt is the portable fallback.
- Spawn per-work-item sub-sessions only for independent items. For example,
  `WI-LRH-STEWARD-SNAPSHOT-SCHEMA` and `WI-LRH-STEWARD-EVIDENCE` both edit
  `src/lrh/cli/main.py` and `docs/reference/cli/steward.md`.
- Consider having `lrh steward evidence` report this fact for each session,
  so steward triage stops classifying such sessions as done.
- `WI-SKILLS-LRH-NEXT-STEP-REPORTING` is resolved (PR #941) and covers open
  prerequisites in the closing question, not this "who carries this forward"
  offer, so file a separate work item rather than reopening it.

**Status:** Open.

**Related:** `project/work_items/resolved/WI-SKILLS-LRH-NEXT-STEP-REPORTING.md`
and the backlog entry "Agents suggesting premature WI/proposal/workstream
implementation while the filing PR is still unmerged";
`project/design/proposals/proposed/lrh-session-steward/00_proposal.md`;
`project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md`.

---

## Deferred: a PreToolUse hook on the closing-question box

**Noted:** 2026-12-13, in the open-prerequisite design
(`project/design/open_prerequisite_closing_questions.md`, D5).

**Idea:** a `PreToolUse` command hook matched on `mcp__ccd_turn__wrap_up` (and
`AskUserQuestion`) that denies an offer to run `/lrh-execute <WI>` while that
work item is blocked, with the reason shown to Claude.

**Evidence:** a logging-only hook in a scratch folder fired on
`mcp__ccd_turn__update_plan` and `mcp__ccd_turn__wrap_up`; its input carried
`tool_input.ask`, `tool_input.actions[].label` and `mcp_server.source: sdk`.
Deny tested 2026-12-16 in a scratch folder: the denied call never reached the app;
Claude got an `is_error` tool result carrying the reason, retried once with a
question built from the reason, and that box was shown. No loop, no turn
without a box. When the deny was stale (decision already settled), Claude
ended the turn with a recap and no question, and said why. Details in the
design note's D5.

**Deferred because:** it needed the blocked flag first
(`WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS`, `WI-EXECUTE-BLOCKED-WI-STOP`,
both landed) and a deny test (done; deny behaves well). Remaining limits: it
is Claude-only, catches only questions that name the work item, needs `lrh` on
`PATH` and an LRH repo as cwd, and checked-in project settings would affect
every contributor.

**Next step:** decide whether to file a work item for an opt-in hook that
reads `lrh work-items readiness <WI> --format json` plus `/lrh-execute`
Step 1's `origin/main` checks (fetch, `status: proposed`, `blocked` not true;
recommended in D5).

**Status:** Closed — 2026-12-20, built as the opt-in `lrh hooks closing-question`
by `WI-CLOSING-QUESTION-HOOK` (see
`docs/how-to/block-unready-closing-questions.md` and the design note's D5). It
reads `origin/main` frontmatter directly rather than readiness, and also checks
`depends_on`. `AskUserQuestion` matching stays out until a fire-and-deny test
confirms its payload shape.

---

## Hub-and-spoke memory consolidation: feasibility assessed, design not started

**Noted:** 2026-08-22, while planning follow-ups to `PROP-LRH-MEMORY-COMMAND`.
Recorded here 2026-12-16.

**Idea:** consolidate the memory corpora of several projects or sessions into
one hub corpus, and periodically refresh the spoke corpora from it. It needs its
own design; `PROP-LRH-MEMORY-COMMAND` does not cover it, and
`WI-LRH-MEMORY-TRANSFER-SAFETY` listed it as a non-goal.

**Assessment so far:** made in the session that landed PR #606
(`claude-app:937464f4-d02a-4285-9bbf-f8411ebb09fe`, private transcript). It
recommended starting with a scripted, manual `lrh memory transfer` rather than a
dedicated `lrh memory hub` subcommand, and judged symlinked corpora
disqualified and automatic transfer on bucket creation premature. It ended by
offering a `/lrh-design` pass, which was not taken up.

**Since then:** the 2026-09-20 amendment to the proposal's Decision 8 made
linked git worktrees share the main checkout's corpus, so consolidation is not
needed between them.

**Gaps it identified, rechecked against `main` on 2026-12-16:**

- A divergent destination is refused only until `--force` is given; nothing
  refuses it after that. Forced same-agent, legacy and malformed overwrites are
  locked and snapshotted, but a forced cross-agent overwrite takes no snapshot.
  `experimental/rescue_claude_sessions/migrate_memory.py` (`plan_copy` and
  `migrate`) is an existing example of refusing a divergent collision outright.
- `export`, `import` and `transfer` have no `--type` filter.
- Provenance is only `exported_from_slug`: no timestamp and no chain across a
  re-export.

**Next step:** run `/lrh-design` for hub-and-spoke consolidation, or close this
entry if the idea is dropped.

**Status:** Open.

**Related:** `project/design/proposals/adopted/lrh-memory-command/00_proposal.md`;
`project/work_items/resolved/WI-LRH-MEMORY-TRANSFER-SAFETY.md`;
`docs/how-to/move-memories-between-projects.md`; PR #606.

---

## Session export harvest: known limits after the default exports folder

**Noted:** 2026-12-18, from the reviews of PR #949
(`WI-SESSION-ARCHIVE-ROOT-DEFAULT`). Deferred because each case is unlikely or
needs a design choice first.

**Limits:**

- A stale install that predates `export_modified_at` drops it from every row
  when it rewrites `project/sessions/index.jsonl`, so the next sync can put old
  titles and branches back. New code cannot fix installs already in place.
- Freshness uses the zip's file modification time, so a copied or touched old
  export looks new. Whether the zip holds a better export time is unchecked.
- Repositories or submodules with the same name share
  `<archive-root>/incoming/<name>/`.
- A row with no `export_modified_at` takes any zip once, even an older one.
- If the newest zip has no title or branch and is processed first, a value from
  an older zip can stay.
- The archived metadata copy holds the last zip processed, not the newest.

**Next step:** act on a limit when it is seen in practice; the first two are
the most likely.

**Status:** Open.

**Related:** `src/lrh/prompt_workflow_sessions.py` (`sync_export`,
`default_exports_dir`); `docs/reference/cli/sessions.md`; PR #949.

---

## Work dashboard: desktop app integration

**Noted:** 2026-12-19, by the maintainer, after testing session links on the
work dashboard (PR #976). Deferred because it needs a choice of host app and
trust level, and the dashboard is usable without it.

**Gap:** the claude.ai artifact viewer refuses `claude://` links, so the private
artifact can only offer a Copy session link button. Links are kept on the local
`--format standalone` page. The LRH Console has no such limit: its native code
hands the link to the operating system.

**Options:**

- **LRH Console:** show the dashboard in the existing desktop app and open
  sessions the way its work item pages already do (`open_session_link`). No new trust is needed,
  but the Console must first read a steward snapshot.
- **Installed artifact:** install the dashboard artifact as a desktop app with
  the `desktop` capability and have it open the link. Untested, and it may need
  permission to run commands on the machine, which is the trust question in
  `PROP-LRH-WORK-DASHBOARD` Decision 8.

**Next step:** wait for the `WI-LRH-STEWARD-DASHBOARD-REFRESH` report, which
prototypes the installed artifact for refresh, then choose one host for both
refreshing and opening sessions.

**Status:** Open.

**Related:** `project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md`
(Decisions 6 and 8); `project/work_items/proposed/WI-LRH-STEWARD-DASHBOARD-REFRESH.md`;
`apps/desktop/src-tauri/src/browser.rs`; `src/lrh/steward_dashboard/render.py`;
PR #976.

---

## Jules export import: loose ends after PR #1029

**Noted:** 2027-01-02, from the work-remains report of the session that built
`lrh conversation import-jules-exports` (PRs #991, #1023 and #1029). Deferred
because none of these blocks normal use.

**Gaps:**

- The import has no zip size limit, for the archive or its members.
- Member hashes and the zip hash are read separately, so a source zip that
  changes mid-import could record member hashes that do not match the archived
  zip. Found by reading the code, not reproduced.
- When `attempt.json` is unreadable or missing and something exists where the
  archived zip should be but cannot be read (a directory, an unreadable file or
  a symlink loop), the result is now `conflict` rather than a repair. A dangling
  symlink is still repaired.
- On Python 3.14, some unreadable source zips report `source is not a file`
  instead of the real error, because `Path.is_file()` swallows it. The status
  is still `invalid`.
- The last fix on PR #991 (`af73a068`) merged without its own independent
  review. The code reviews on PR #1029 later covered the same module.
- A member name with a Windows drive prefix (such as `C:/x.txt`) is accepted.
  The zip is never extracted, so the risk is low.
- The `error` status also covers some read failures, while the CLI reference
  describes it only as a write failure.

**Next step:** pick these up with the next change to
`src/lrh/conversations/jules_archive.py`. Further edge cases are listed under
Follow-up in the PR #1029 closeout record and are not repeated here.

**Status:** Open.

**Related:**
`project/executions/AD_HOC/2026_12_31_22_01_04_JULES_IMPORT_READ_ERRORS_AND_DESTINATION_CLOSEOUT.md`;
`src/lrh/conversations/jules_archive.py`;
`docs/reference/cli/conversation.md`.

---

## Execution session discovery: known gaps against `PROP-LRH-EXECUTION-SESSIONS`

**Noted:** 2026-12-31, comparing the delivered `lrh sessions` commands with
Stages 2 and 3 of the proposal. Accepted for now because nobody has yet needed
to audit sessions in batches.

**Gaps:**

- `lrh sessions discover` does not list the execution records linked to each
  session. `lrh search executions "<id>"` covers one session at a time.
- `discover` covers one project folder per run, so sessions from worktrees and
  other checkouts are easy to miss. A count on 2026-12-31 found 192 transcripts
  in 94 folders with harness-related names, against 15 in the main checkout's
  folder.
- `lrh snapshot project` reports neither record counts by `agent` nor missing
  local transcripts (a Stage 2 item `WI-EXEC-SESSIONS-SCHEMA` left out).

**Next step:** revisit if batch auditing is needed, for example to find sessions
that did work but left no record. Treat folder coverage as part of that work,
not only the record listing.

**Status:** Open.

**Related:** `docs/reference/cli/sessions.md`;
`project/design/proposals/adopted/lrh-execution-sessions/00_proposal.md`;
`project/work_items/resolved/WI-SESSION-ARCHIVE-SYNC-RECONCILER.md`; PR #509.

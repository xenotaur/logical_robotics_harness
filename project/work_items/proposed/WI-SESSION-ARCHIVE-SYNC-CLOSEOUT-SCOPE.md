---
resolution: null
blocked_reason: null
blocked: false
id: WI-SESSION-ARCHIVE-SYNC-CLOSEOUT-SCOPE
title: "Scope closeout-triggered session archive sync to the referenced sessions, dispatched by backend"
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-SESSION-ARCHIVE-SYNC
related_design:
  - project/design/proposals/adopted/lrh-session-archive-sync/00_proposal.md
depends_on:
  - WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY
blocked_by: []
expected_actions:
  - edit_file
  - add_cli_command
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - commit_raw_transcripts
  - change_session_transcript_schema
  - remove_weekly_scheduled_sync
  - implement_fingerprint_checkpoint_for_weekly_sync
acceptance:
  - "A closeout whose execution records resolve only non-Claude session_transcript pointers (e.g. codex-app:<id>) performs zero ~/.claude/projects directory walks or file stats during archive sync"
  - "Each execution record in a closeout gets one explicit archive disposition (archived / best-effort-current / deferred / unsupported), shown in the existing Step 4 gate preview, with no second approval exchange"
  - "A record-scoped Claude pointer is still mirrored via the existing mirror_transcript size/mtime logic, scoped to only that session's slug/path, not a full-machine walk"
  - "A record-scoped Codex pointer dispatches to the existing Codex archive/import command path; Antigravity likewise to its existing export path"
  - "A required-tier disposition failure still blocks commit with a non-zero exit; a deferred/unsupported disposition never blocks and is never silently omitted from the gate preview"
  - "The weekly scheduled lrh sessions sync is unchanged and still performs the full machine-wide mirror as the retention safety net"
  - "Canonical src/lrh/skills/lrh-closeout/SKILL.md and references/closeout-workflow.md are updated and mirrored identically (diff -r exits 0) into .claude/, .agents/, and .gemini/ skill copies"
  - "lrh validate reports 0 errors"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/sessions_workflow.py
  - src/lrh/prompt_workflow_sessions.py
  - tests/cli_tests/sessions_test.py
  - tests/assist_tests/prompt_workflow_sessions_test.py
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/lrh-closeout/references/closeout-workflow.md
  - .claude/skills/lrh-closeout/SKILL.md
  - .agents/skills/lrh-closeout/SKILL.md
  - .gemini/plugins/lrh/skills/lrh-closeout/SKILL.md
  - docs/reference/cli/sessions.md
---

# Scope closeout-triggered session archive sync to the referenced sessions, dispatched by backend

## Summary

`lrh sessions closeout-sync` is literally `lrh sessions sync` plus a cosmetic
wrapper (`_run_closeout_sync` in `src/lrh/sessions_workflow.py:359-368` calls
`_run_sync` unchanged). `_run_sync` walks every project bucket under
`~/.claude/projects` regardless of `--project-root`
(`discover_transcripts`, `prompt_workflow_sessions.py:667-711`), and only
ever mirrors Claude Code transcripts — Codex and Antigravity have separate,
unconnected archival paths. This work item makes closeout-triggered archive
sync scope itself to the session(s) actually named by the execution records
being closed, dispatch to the right backend for each, and surface an
explicit disposition (archived / best-effort / deferred / unsupported) in
the closeout gate the human already confirms — instead of always running a
Claude-only, machine-wide scan and sometimes needing a separate one-off
human exception when that scan can't possibly apply.

## Problem / Context

Observed directly in the LCATS project (`xenotaur/LCATS`): PR #534's
closeout ran `lrh sessions closeout-sync --project-root lcats --dry-run`
for a Codex-authored session and considered 2,290 unrelated Claude
transcripts, writing no archive and logging a process-lesson in
`lcats/project/development/gettenberg-closeout.md` that "archive
synchronization should be scoped to the execution's actual backend and
project; the installed command's Claude-wide default is a poor fit here."
PR #537's closeout hit the same gap again — a fresh, separately-granted
one-closeout exception was needed ("Approve one-closeout archive-sync
exception"), tagged `friction=backend-mismatched-archive-sync` in its
closeout execution record
(`lcats/project/executions/WI-RELEASE-0037/2026_10_29_09_17_07_WI_RELEASE_0037_CLOSEOUT_NOTE.md`),
because the prior exception was correctly scoped to #534 only and did not
carry forward as standing consent.

Traced against this repo's current source:

- `src/lrh/sessions_workflow.py:275-356` (`_run_sync`) and `:359-368`
  (`_run_closeout_sync`): closeout-sync has no selection logic of its own.
- `src/lrh/prompt_workflow_sessions.py:667-711` (`discover_transcripts`):
  walks every subdirectory under `claude_projects_root`
  (default `~/.claude/projects`); `--project-root` only selects which
  `project/sessions/index.jsonl` receives alias/export rows, confirmed in
  `docs/reference/cli/sessions.md:22-30`.
- `src/lrh/prompt_workflow_sessions.py:721-767` (`mirror_transcript`): the
  only incremental optimization is per-file size/mtime comparison; there is
  no fingerprint/checkpoint/manifest layer, so every invocation re-walks and
  re-stats the whole tree regardless of what changed since the last run.
- No code path in `closeout-sync`/`sync` reads an execution record's
  `session_transcript` pointer or dispatches to the existing Codex
  (`src/lrh/conversations/codex_archive.py`) or Antigravity export paths —
  it is a Claude-only raw mirror.
- `src/lrh/skills/lrh-closeout/SKILL.md:464-480` requires archive sync to
  run after control-plane edits and before validation, blocking on
  non-zero exit, and "not silently skipped unless the user explicitly asked
  for a dry-run or disabled archive sync for this closeout" — there is no
  durable, narrower disposition between "run the full machine-wide scan"
  and "get a human to grant a one-off exception."

### Duplication search

- In-repo: `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` (proposed) hardens
  archive-root path safety (reject archive roots/write destinations inside
  any Git repository) and adds a `--preflight` sequencing path — orthogonal
  to scope/dispatch, and this item depends on it landing first, unmodified.
  `WI-LRH-EXPORT-DISPATCHER` (resolved, PR #874) added `/lrh-export`, a
  vendor dispatcher for *explicit, user-requested* transcript export — a
  useful dispatch-pattern precedent (argument/environment-signal vendor
  selection, delegate to the variant's own gate) but it does not touch
  `closeout-sync`'s automated scan, and its own Non-Goals explicitly exclude
  a `/lrh-session-id`-style dispatcher, so there is no overlap.
  `WS-SESSION-ARCHIVE-SYNC` (resolved) delivered the four original
  proposal stages (capture, reconciler, report, scheduled+closeout sync)
  but never promised scoping or backend dispatch within the closeout step;
  its exit criteria are satisfied as written and are not reopened by this
  item.
- Sibling repos: None identified — this is LRH-side CLI/skill behavior.
- External libraries: None identified.
- Recommendation: Proceed as a follow-up to `WS-SESSION-ARCHIVE-SYNC`,
  depending on `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY`.

### Demand search

- Work items: No open work item requests this. The gap is recorded only as
  an informal process lesson in LCATS's own runlog, not as LRH-side tracked
  work.
- Proposals: `PROP-LRH-SESSION-ARCHIVE-SYNC` (adopted, implemented) is the
  governing design for the archive/sync system; Decision 6 chose both
  closeout-triggered and weekly scheduled sync as two distinct guarantees,
  which this item's scope split is consistent with rather than revisiting.
- Backlog: No matching entry found.
- Recommendation: No action beyond filing this item.

## Scope

- Add record-scoped, backend-dispatching archive sync for the
  closeout-triggered path only.
- Leave the weekly scheduled `lrh sessions sync` exactly as-is (full
  machine-wide mirror, the retention safety net per
  `PROP-LRH-SESSION-ARCHIVE-SYNC` Decision 6).
- Fold per-record disposition reporting into the existing Step 4 closeout
  gate preview rather than adding a second approval step.

## Required Changes

1. Add a helper that, given the execution records in a closeout's plan,
   resolves each record's `session_transcript` pointer and classifies it by
   backend (`claude-app:`, `codex-app:`/`codex-cloud:`, an Antigravity
   scheme if one exists, `pending`, or `none`).
2. For a Claude pointer, mirror only that session's slug/path via the
   existing `mirror_transcript` logic — not a full `discover_transcripts`
   walk of `~/.claude/projects`.
3. For a Codex pointer, dispatch to the existing Codex archive/import
   command path (`src/lrh/conversations/codex_archive.py` /
   `lrh conversation archive-codex-thread` or equivalent) instead of
   running the Claude-only scan.
4. For an Antigravity pointer, dispatch to the existing Antigravity export
   path.
5. For `pending`/`none`/any pointer with no resolvable backend action,
   produce an explicit `deferred`/`unsupported` disposition — never attempt
   a scan that cannot possibly apply, and never report it as `archived`.
6. Update `src/lrh/skills/lrh-closeout/SKILL.md` Step 4's gate block to show
   one disposition line per execution record (per the existing per-record
   session-transcript enumeration already required there), and Step 5 to
   run the new record-scoped command instead of the always-machine-wide
   `lrh sessions closeout-sync --project-root .`. Keep the weekly
   `schedule`d job's documentation pointed at the unchanged `sync` command.
7. Update `src/lrh/skills/lrh-closeout/references/closeout-workflow.md` and
   `docs/reference/cli/sessions.md` to describe the new scoped mode's actual
   scan scope (disclosed as precisely as the current doc already discloses
   the machine-wide command's scope).
8. Mirror all touched skill content identically into `.claude/skills/`,
   `.agents/skills/`, and `.gemini/plugins/lrh/skills/`.
9. Add focused tests: record-scoped Claude mirroring touches only the
   referenced session's files (fixture with N unrelated project buckets
   plus 1 relevant one; assert scanned-file count is independent of N);
   Codex/Antigravity dispatch is invoked for the right pointer scheme;
   `pending`/`none` records get a `deferred`/`unsupported` disposition and
   never block; a required-tier failure still blocks with a non-zero exit;
   the weekly `sync` command's existing machine-wide behavior is unchanged
   (regression coverage).

## Non-Goals

- Does not change the weekly scheduled `lrh sessions sync`'s behavior, or
  add a fingerprint/checkpoint/manifest layer to it — that remains a
  machine-wide mirror and is explicitly deferred follow-up work, not part
  of this item.
- Does not re-open, re-scope, or re-implement
  `WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` — it lands first, unmodified, as
  already proposed.
- Does not implement a durable, independently-retryable pending-archive
  obligation/queue for a required-but-currently-unavailable disposition —
  no such case has been observed yet; revisit only if one is.
- Does not change the `session_transcript` scalar/sequence grammar, the
  execution-record schema, or any backend's existing confirm-before-write
  gate for explicit, user-requested export (`/lrh-export` and its variants).
- Does not commit raw transcript bytes, raw JSONL fixtures from real
  sessions, or private archive contents.

## Acceptance Criteria

- A closeout whose execution records resolve only non-Claude
  `session_transcript` pointers performs zero `~/.claude/projects`
  directory walks or file stats during archive sync.
- Each execution record gets one explicit archive disposition (archived /
  best-effort-current / deferred / unsupported), shown in the existing
  Step 4 gate preview, with no second approval exchange.
- A record-scoped Claude pointer is still mirrored via the existing
  `mirror_transcript` size/mtime logic, scoped to only that session, not a
  full-machine walk.
- A record-scoped Codex pointer dispatches to the existing Codex
  archive/import path; Antigravity likewise to its existing export path.
- A required-tier disposition failure still blocks commit with a non-zero
  exit; a deferred/unsupported disposition never blocks and is never
  silently omitted from the gate preview.
- The weekly scheduled `lrh sessions sync` is unchanged and still performs
  the full machine-wide mirror as the retention safety net.
- Canonical `src/lrh/skills/lrh-closeout/SKILL.md` and
  `references/closeout-workflow.md` are updated and mirrored identically
  (`diff -r` exits 0) into `.claude/`, `.agents/`, and `.gemini/` skill
  copies.
- `lrh validate` reports 0 errors.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `python -m unittest tests.cli_tests.sessions_test tests.assist_tests.prompt_workflow_sessions_test`
- `diff -r src/lrh/skills/lrh-closeout/ .claude/skills/lrh-closeout/`

## Risk Notes

- Backend classification must not guess: an unresolved or ambiguous pointer
  must produce an explicit `deferred`/`unsupported` disposition, never a
  silent `archived` claim or a wrong-backend scan attempt.
- The gate's per-record disposition display must not become so verbose that
  a human skims past it — reuse the existing per-record enumeration pattern
  Step 4 already uses for session-transcript values rather than inventing a
  new, separate block.
- Keeping the weekly scheduled sync untouched is required for the retention
  invariant (`PROP-LRH-SESSION-ARCHIVE-SYNC` Decision 6) to continue
  holding for sessions that never reach closeout; this item must not be
  read as weakening that guarantee.

## Related Workstream and Designs

- Workstream: `project/workstreams/resolved/WS-SESSION-ARCHIVE-SYNC.md`
- Design: `project/design/proposals/adopted/lrh-session-archive-sync/00_proposal.md`
- Depends on: `project/work_items/proposed/WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY.md`

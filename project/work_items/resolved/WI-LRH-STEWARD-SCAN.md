---
id: WI-LRH-STEWARD-SCAN
title: "lrh steward scan: read-only transcript scan for hard stops and review flags"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented lrh steward scan (read-only transcript scan for Decision 7 hard stops and review flags) in PR #918; validated privately against the nine Decision 7 cases (9/9).'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-SESSION-STEWARD
related_design:
  - "project/design/proposals/proposed/lrh-session-steward/00_proposal.md"
  - "docs/reference/schemas/steward-snapshot.md"
depends_on:
  - WI-LRH-STEWARD-EVIDENCE
  - WI-LRH-STEWARD-SNAPSHOT-SCHEMA
blocked_by: []
expected_actions:
  - add_cli_command
  - create_file
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "write to, move or delete any session transcript, or any file outside this repository's own changes (the scan is read-only)"
  - "commit real transcript content, real session ids, or excerpts from real sessions to the repository (fixtures are synthetic; the nine-case validation runs privately)"
  - "write to the steward store, or run lrh steward init against the live store, without the maintainer's approval"
  - "implement any steward skill (WS-LRH-SESSION-STEWARD steps 4-7) or decide archive verdicts in the CLI"
  - "call Claude desktop app session tools from the CLI"
acceptance:
  - "lrh steward scan reads one Claude Code transcript (--transcript <path> or --session-id <id> resolved through the existing Claude transcript locator) or a batch (--input <json-file> of {session_id, transcript or session id, folder}), never writes to it, and emits per-session JSON with hard_stops and review_flags, each finding a {code, detail, evidence} object whose evidence names the transcript entry (index and timestamp)"
  - "hard stops cover an open question or offer in the last turn (a wrap-up ask, or an AskUserQuestion or ExitPlanMode card whose answer has not come back as a tool result; a final text ending in '?'; the offer phrases in Decision 7 such as 'want me to', 'just say so', 'waiting on your'; a turn the user interrupted), an open PR the session acted on in any repository (PR state looked up by URL through an injectable gh runner, failures recorded per entry), and activity within --recent-days (default 2) of --now (default the current time)"
  - "review flags cover user prompts on 3 or more distinct days, memory writes (Write/Edit to a memory directory and shell writes into one), and self-initiated risky actions (gh pr merge, lrh vcs merge, a push to main, rm, git branch -D, git reset --hard, session archive or delete tool calls), each risky action reported with an excerpt of the preceding real user prompt; real user prompts exclude system reminders, harness events (task notifications, side-session events, system notifications), interrupt markers and compaction summaries"
  - "unit tests use synthetic JSONL fixtures only (no real transcripts, no network, gh stubbed) and include one fixture per rule plus synthetic reconstructions of the nine Decision 7 case shapes (three unapproved actions, three misjudged live sessions, three missed question phrasings: an offer with no '?', 'just say so', and a question followed by a user interrupt); an answered AskUserQuestion or ExitPlanMode card and a later wrap-up with no ask are not open questions; scripts/test passes, lrh validate reports 0 errors, and docs/reference/cli/steward.md documents scan"
  - "before the PR is marked ready, the scan is run privately against the nine real Decision 7 cases from a case list kept outside the repository, and the execution record reports the outcome as case labels and pass/fail counts only, with every miss either fixed or listed as a known gap"
required_evidence:
  - test_output
artifacts_expected:
  - "src/lrh/steward_scan.py (transcript parsing, hard stops, review flags, batch collection, JSON and text output)"
  - "src/lrh/cli/main.py (lrh steward scan subparser and dispatch)"
  - "tests/steward_scan_test.py and additions to tests/cli_tests/steward_test.py"
  - "tests/fixtures/steward_scan/ (synthetic JSONL transcripts only)"
  - "docs/reference/cli/steward.md (scan section) and docs/reference/cli/README.md (steward entry)"
---

## Summary

Add `lrh steward scan`: a read-only command that reads a Claude Code session
transcript and reports the hard stops that keep a session out of any archive
proposal and the review flags a steward must check before judging it. It is
the transcript half of triage without waking (`PROP-LRH-SESSION-STEWARD`
Decision 7); `lrh steward evidence` is the git and GitHub half. Judgment, and
every archive decision, stays in the skills.

## Problem / Context

Decision 7 records why the steward needs this. Of 14 sessions the pilot passed
as "ready now" without waking, 5 ended with an open question; one archived
session still had an open "shall I file work items?" question; one was mid
review loop with an outside contributor's open PR. Each was a signal sitting
in the transcript that a human-judged sweep explained away. Decision 7 makes
these mechanical: hard stops can only be overridden by the maintainer, and
review flags force the steward to read all of the user's prompts and say why
the session's standing task is finished.

A private prototype exists in the steward's store
(`~/.local/share/lrh/session-archive/claude/triage/tools/hardstops.py`). It
carries hard-won rules (answered question cards come back as tool results; a
reply from a card arrives wrapped in a system reminder; a later wrap-up with no
ask clears an earlier one) but hard-codes one app data path and a folder-name
to repository table, and has no tests. This work item ports its logic into
the CLI with tests; the prototype itself is left untouched.

`WS-LRH-SESSION-STEWARD` step 3 is this command, and its exit criteria require
the scan to be validated against the nine known cases before any skill relies
on it. Step 1 built the `lrh steward` group; step 2 (`WI-LRH-STEWARD-EVIDENCE`,
PR #901) added `evidence`; `WI-LRH-STEWARD-SNAPSHOT-SCHEMA` (PR #900) defined
the snapshot whose `hard_stops` and `review_flags` session fields the scan's
findings feed.

### Prior art check

- **Duplication search:** no CLI command scans transcripts for open
  questions or risky actions. Pieces to reuse, not duplicate:
  `src/lrh/conversations/claude_session.py`
  (`resolve_transcript_path_by_session_id`, `default_app_data_dir`) to locate
  a transcript; `src/lrh/integrations/github/gh_client.py` and `pr_ref.py` for
  PR state and URL parsing; `lrh conversation export-claude-session` reads the
  same JSONL format but renders it rather than judging it. The private
  `hardstops.py` prototype is the behavioural reference. Verdict: proceed as a
  new module.
- **Demand search:** `WS-LRH-SESSION-STEWARD` step 3 and its second exit
  criterion; no separate backlog entry. Verdict: link to the workstream; close
  nothing.

## Scope

- A new module (e.g. `src/lrh/steward_scan.py`) and a `scan` subcommand in the
  existing `lrh steward` group.
- Single-session mode (`--transcript` or `--session-id`, optional `--folder`)
  and batch mode (`--input <json-file>`); `--now` and `--recent-days` so
  recency is testable; `--format json` and a short text summary.
- Hard stops and review flags exactly as listed in Decision 7.
- PR state for PRs the session acted on, via an injectable gh runner.
- Synthetic fixtures and unit tests; a private nine-case validation run.
- Docs in `docs/reference/cli/steward.md`.

## Required Changes

1. **Transcript reading.** Parse the JSONL transcript line by line, tolerating
   unknown entry types and malformed lines (counted, not fatal). Classify
   entries into real user prompts, assistant text, tool calls and tool results,
   following the prototype's rules for what counts as a real prompt (strip
   system-reminder blocks; exclude task notifications, side-session events,
   system notifications, interrupt markers and compaction summaries).
2. **Hard stops**, each as `{code, detail, evidence}`:
   - `open_question`: in the assistant turn after the last real prompt, a
     wrap-up call with an `ask`, or an `AskUserQuestion` or `ExitPlanMode`
     call without a matching answered (approved or replied) tool result; a
     later wrap-up with no ask clears it.
   - `open_offer`: the last assistant text ends in "?" or matches the offer
     phrases (Decision 7's list plus the prototype's, kept in one documented
     constant).
   - `user_interrupted`: the last user turn is an interrupt marker.
   - `open_pr_acted_on`: a PR the session acted on (commands that review,
     comment, merge, edit, close, ready or check out a PR, by number with a
     known repository or by URL), whose state is `OPEN`. PRs acted on by bare
     number are tied to the repository resolved from `--folder` (reusing
     `steward_evidence`'s origin parsing) or reported as unresolved, never
     guessed.
   - `recent_activity`: the last entry's timestamp is within `--recent-days`
     of `--now`.
3. **Review flags**, each as `{code, detail, evidence}`:
   - `multi_day_prompts`: real user prompts on 3 or more distinct UTC days,
     with the list of days.
   - `memory_write`: Write/Edit to a path under a Claude memory directory, or
     a shell command that writes into one.
   - `risky_action`: `gh pr merge`, `lrh vcs merge`, a push to `main`
     (including `HEAD:main`), `rm`, `git branch -D`, `git reset --hard`, and
     session archive or delete tool calls; each with a short excerpt of the
     preceding real user prompt so the steward can judge approval.
4. **Output.** Per session: `session_id`, `transcript`, `status`
   (`ok`, `transcript_missing`, `unreadable`), `last_activity_at`,
   `prompt_days`, `prs_acted_on` (repository, number, state), `hard_stops`,
   `review_flags`, `errors` (same `{step, category, message}` shape as
   `evidence`). Batch output is a JSON array; one bad entry never aborts the
   batch. Excerpts are short and go to stdout only.
5. **CLI.** `lrh steward scan` with the options above; exit `0` when every
   entry produced a result, `2` for usage or input-file errors. It does not
   touch the steward store, so it needs no `--archive-root`.
6. **Tests.** Synthetic JSONL fixtures under `tests/` (fabricated content,
   fake session ids), one per rule, the answered-card (both card types) and cleared-wrap-up
   negatives, and synthetic reconstructions of the nine case shapes.
7. **Docs.** A `scan` section in `docs/reference/cli/steward.md`: inputs, each
   hard stop and review flag code, output fields, side effects (none), exit
   codes; update the `steward` entry in `docs/reference/cli/README.md`.
8. **Private validation.** Run the scan against the nine real cases using a
   case list kept outside the repository; record in the execution record only
   case labels and pass/fail counts.

## Non-Goals

- Does not decide whether a session can be archived, wake sessions, or
  write snapshots, digests or close-log rows; those are skills (steps 4-7).
- Does not replace `lrh steward evidence`; the skill calls both.
- Does not cover Codex or Antigravity transcripts.
- Does not delete or modify the private `hardstops.py` prototype.
- Does not detect every possible risky action; the list is Decision 7's.

## Acceptance Criteria

- `lrh steward scan` reads one transcript (`--transcript` or `--session-id`)
  or a batch (`--input`), never writes to it, and emits per-session JSON with
  `hard_stops` and `review_flags`, each finding `{code, detail, evidence}`
  with the transcript entry index and timestamp.
- Hard stops cover an unanswered question card (a wrap-up ask, or an
  `AskUserQuestion` or `ExitPlanMode` card with no answer yet), a final "?"
  or offer phrase,
  a user interrupt, an open PR the session acted on (state via an injectable
  gh runner), and activity within `--recent-days` of `--now`.
- Review flags cover prompts on 3 or more days, memory writes (tool and
  shell), and Decision 7's risky actions, each with the preceding real user
  prompt.
- Unit tests use synthetic fixtures only, cover every rule plus the
  answered-card and cleared-wrap-up negatives and the nine case shapes;
  `scripts/test` passes, `lrh validate` reports 0 errors, and the CLI
  reference documents `scan`.
- The private nine-case validation has been run and its outcome recorded as
  labels and counts, with every miss fixed or listed as a known gap.

## Validation

- scripts/test --log
- scripts/test tests.steward_scan_test tests.cli_tests.steward_test
- lrh validate
- lrh steward scan --transcript tests/fixtures/steward_scan/open_offer_no_question_mark.jsonl --now 2026-12-12T00:00:00Z --format json

## Risk Notes

- **Transcript format drift.** The JSONL format is the app's, undocumented
  and changing; the parser must tolerate unknown entry types and report
  malformed lines rather than fail, and tests pin the shapes relied on.
- **False negatives are the costly error.** A missed open question leads to
  a wrong archive proposal; when a rule is unsure (for example, an
  unparseable last turn), report a hard stop with an `uncertain` detail rather
  than nothing.
- **Privacy.** Fixtures must be synthetic, and the nine-case run stays
  private; output excerpts are short and never committed.
- **Repository attribution.** A PR acted on by bare number is only meaningful
  with its repository; the pilot's one evidence error was exactly this. Never
  guess a repository from a folder name.

---
id: WI-LRH-STEWARD-SCAN-GAPS
title: "lrh steward scan: catch hand-back instructions and stop treating missing PRs as open"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Fixed the two lrh steward scan gaps from the first /lrh-session-triage trial in PR #956: imperative hand-back instructions in any unanswered block of the last turn raise open_offer, and a PR gh cannot resolve is a pr_not_found review flag instead of a hard stop.'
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
  - "docs/reference/cli/steward.md"
depends_on:
  - WI-LRH-STEWARD-SCAN
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - merge_pr
  - "write to, move or delete any session transcript (the scan stays read-only)"
  - "commit real transcript content, real session ids, or excerpts from real sessions (fixtures are synthetic)"
  - "write to the steward store, or run lrh steward init against the live store, without the maintainer's approval"
  - "drop or weaken any existing hard stop or Decision 7 case to make a new fixture pass"
  - "implement any steward skill or decide archive verdicts in the CLI"
acceptance:
  - "A last assistant turn that hands the next step to the user with an instruction rather than a question (for example 'paste back to me', 'paste the output here', 'report back', 'send me', 'once you have run') produces an open_offer hard stop whose detail names the phrase, wherever it appears in that turn: in any of its unanswered text blocks, not only the last block or its last 400 characters"
  - "A PR that gh reports does not exist or cannot be resolved (for example 'Could not resolve to a Repository' or 'Could not resolve to a PullRequest') is recorded in prs_acted_on with state NOT_FOUND and raises a pr_not_found review flag, not an open_pr_acted_on hard stop; any other gh failure still produces the uncertain: open_pr_acted_on stop"
  - "Synthetic fixtures cover both new rules, including a last turn whose hand-back phrase sits in an earlier text block followed by a plain status block, plus a turn that only reports results (no hand-back) and a transient gh failure, which keep their current results; the nine Decision 7 case fixtures still pass unchanged"
  - "docs/reference/cli/steward.md documents the hand-back phrases and the pr_not_found flag; scripts/test passes and lrh validate reports 0 errors"
required_evidence:
  - test_output
artifacts_expected:
  - "src/lrh/steward_scan.py (hand-back phrases in the open-offer check; not-found handling in _pr_state and PR collection)"
  - "tests/steward_scan_test.py and tests/fixtures/steward_scan/ (synthetic fixtures only)"
  - "docs/reference/cli/steward.md (scan section)"
---

## Summary

Fix two gaps in `lrh steward scan` found by the first real `/lrh-session-triage`
trial. The scan missed a session that was waiting on the user because its last
turn gave instructions ("paste back to me") instead of asking a question. And it
raised a hard stop for a placeholder PR (`o/r#1`) that the session had used in a
test command, because a PR that does not exist looks the same as a failed lookup.

## Problem / Context

`/lrh-session-triage` (PR #933) relies on `lrh steward scan` (PR #918) for hard
stops. In the trial run on 2026-12-15 across about 20 quiet sessions:

- **Missed hand-back.** One session's last turn set out three steps for the user
  to run and "paste back" results. `_open_offer` only checks for a final `?` and
  for `OFFER_RE` phrases in the last 400 characters, and none of those phrases
  matched. The scan reported no hard stop. The skill's own reading caught it,
  but the scan is meant to catch it on its own.
- **Placeholder PR.** Another session ran `lrh vcs merge https://github.com/o/r/pull/1`
  to test that the command refuses a bad SHA. `gh pr view` fails with
  "Could not resolve to a Repository", `_pr_state` returns `None`, and the
  collector turns every `None` into an `uncertain:` `open_pr_acted_on` stop. That
  session can never be archived without a manual override.

Missing a waiting session is the unsafe direction, so the first fix widens
detection. For the second, a PR that gh cannot find may also be a private
repository the user cannot see, so it becomes a review flag a person checks, not
a silent pass.

**Prior art.** Duplication: none. The scan is the only transcript scanner, and
no open PR touches `steward_scan.py`. Demand: none filed. Both gaps were
recorded only in this session's trial report.

## Scope

- Add hand-back instruction phrases to the open-offer check and search the
  whole last assistant turn for them.
- Classify gh "could not resolve" failures as `NOT_FOUND` and report them as a
  `pr_not_found` review flag.
- Synthetic fixtures and docs for both.

## Required Changes

1. In `src/lrh/steward_scan.py`, add a hand-back pattern (for example
   `paste (it |them |the \w+ )?back|paste .{0,30} here|report back|send me|once you(?:'ve| have)`).
   `_last_turn` keeps only the most recent text block (`current` is
   overwritten per block), so also keep every text block of the last turn that
   no later user reply or card answer has addressed, and check all of them for
   hand-back phrases. Keep the existing `?` and `OFFER_RE` checks on the final
   block exactly as they are.
2. In `_pr_state`, recognize gh's "Could not resolve to a Repository" and
   "Could not resolve to a PullRequest" errors and return `NOT_FOUND`. In the
   PR collector, record that state and add a `pr_not_found` review flag with the
   PR URL and evidence instead of a hard stop.
3. Add synthetic JSONL fixtures and tests for both rules, including a last
   turn with several text blocks where the hand-back phrase is not in the last
   one, plus the negative cases in the acceptance criteria.
4. Document both in the scan section of `docs/reference/cli/steward.md`.

## Non-Goals

- No change to other hard stops, the risky-action list or the recency rule.
- No detection of hand-back phrasing in earlier turns; only the last turn counts.
- No steward skill changes; `/lrh-session-triage` already treats every review
  flag as something to check.

## Acceptance Criteria

- A last turn that hands the next step to the user by instruction raises
  `open_offer`, naming the phrase, even when the phrase is in an earlier text
  block of that turn.
- A PR gh cannot find is `NOT_FOUND` with a `pr_not_found` review flag; other gh
  failures still raise the `uncertain:` stop.
- New synthetic fixtures cover both rules and their negative cases; the nine
  Decision 7 fixtures still pass.
- Docs updated; `scripts/test` passes; `lrh validate` reports 0 errors.

## Validation

- scripts/test --log
- lrh validate

## Risk Notes

- Wider hand-back phrases can hold back a session that only described what the
  user might do. That keeps it out of archive, which is the safe direction; the
  negative fixture guards against matching a plain results report.
- gh's error text may change. Match it loosely and fall back to the existing
  `uncertain:` stop for anything unrecognized.

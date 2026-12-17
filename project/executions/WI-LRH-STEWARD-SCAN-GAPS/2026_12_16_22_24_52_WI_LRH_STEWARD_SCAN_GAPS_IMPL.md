---
execution_id: 2026_12_16_22_24_52_WI_LRH_STEWARD_SCAN_GAPS_IMPL
prompt_id: PROMPT(WI-LRH-STEWARD-SCAN-GAPS:WI_LRH_STEWARD_SCAN_GAPS_IMPL)[2026-12-16T07:03:15+00:00]
work_item: WI-LRH-STEWARD-SCAN-GAPS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/956
commit: f284f58cfb80b922c979cacdb55d919ed92d1d8a
created_at: 2026-12-16T22:24:52+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-SCAN-GAPS.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

Implemented `WI-LRH-STEWARD-SCAN-GAPS` via `/lrh-execute` (inline
`/lrh-implement`): two fixes to `lrh steward scan` found by the first real
`/lrh-session-triage` trial.

# Result

- `src/lrh/steward_scan.py`: `HANDBACK_RE` (imperative hand-back phrases at
  the start of a sentence, line or list item, or after "please", "and" or
  "then"); `_last_turn` keeps every unanswered text block of the last turn and
  `_hand_back` checks them after the existing `?` and offer checks, which are
  unchanged. `_pr_state` returns `NOT_FOUND` for gh's "Could not resolve to a
  Repository/PullRequest" and notes which; `_not_found_flags` adds a
  `pr_not_found` review flag instead of the hard stop. Other gh failures keep
  the `uncertain:` stop.
- `tests/steward_scan_test.py`: 12 new tests (71 to 83);
  `tests/fixtures/steward_scan/hand_back_earlier_block.jsonl` (synthetic).
- `docs/reference/cli/steward.md`: both rules documented.
- PR #956.

# Validation

- `scripts/test --log`: PASS. `lrh validate`: 0 errors, 1 pre-existing
  warning. black and ruff clean.
- Private check, outcomes only: the two real sessions that exposed the gaps
  now give `open_offer` and `pr_not_found` (no hard stop) respectively. Across
  73 quiet-session transcripts, every other change in hard stops traces to
  events since the earlier scan (a PR since closed, newer activity).

# Follow-up

- `/lrh-session-triage`'s list of review flags does not name `pr_not_found`
  yet (out of scope here: this WI excludes skill changes).

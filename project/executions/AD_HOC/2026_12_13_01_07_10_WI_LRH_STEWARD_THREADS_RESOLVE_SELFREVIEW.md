---
execution_id: 2026_12_13_01_07_10_WI_LRH_STEWARD_THREADS_RESOLVE_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_THREADS_RESOLVE_SELFREVIEW)[2026-12-13T01:07:10+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_13_01_11_17_WI_LRH_STEWARD_THREADS_RESOLVE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/912
commit: cdf754569ace88980c7ec443e68244acdf72d0da
created_at: 2026-12-13T01:07:10+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-THREADS-RESOLVE.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Diff-mode `/lrh-self-review` for WI-LRH-STEWARD-THREADS-RESOLVE, run once
from `/lrh-implement` Step 7.5 before the PR's first push. A cold-context
general-purpose subagent reviewed the uncommitted diff against origin/main.
Report-only; the implementing session applied the verified fixes itself.
The first dispatch ended early on an API connection error with no findings,
so it was dispatched again with the same brief; only the second run reported.

# Result

Verdict: ready to push, no blocking findings. The reviewer ran 17 probe cases
that pass both validators with no crash, and the round trip into
`validate_snapshot` held in all of them; a negative probe confirmed that
check can fail.

Top finding re-verified directly: rule 6 read the id `alpha-tools-cli` only
as "alpha tools cli", so "Fix alpha-tools-cli bug" suggested only `alpha`.

Fixed before push (each with a regression test where code changed):

1. Suggestions treat spaces and hyphens alike, so a hyphenated id in a title
   matches (finding 1).
2. Rule 4 tie candidates are listed in the thread map's declared order, not
   the order of the matching children (nit 2).
3. Suggestions fold case with `str.casefold`, like rules 3 and 4, instead of
   `re.IGNORECASE` (nit 3; "STRASSE" now matches "Straße").
4. The schema doc no longer claims any snapshot is a valid facts file; it
   states where the facts check is stricter (nit 4).
5. The CLI doc's text example is now real output from one run on the test
   fixtures (nit 5).
6. `RULES` is `steward_snapshot.ASSIGNED_BY_VALUES` rather than a copy
   (nit 6).
7. `docs/reference/schemas/README.md` mentions session facts and
   `threads resolve` (nit 7).
8. Text output collapses whitespace in a title, so each session stays on one
   line (nit 8).

The work item's rule 6 wording was amended to match.

# Validation

- 37 resolver tests pass; `scripts/lint` and `scripts/format --check`
  clean; `lrh validate` 0 errors.
- Full `scripts/test` re-run after the fixes (see the primary execution
  record).

# Follow-up

None.

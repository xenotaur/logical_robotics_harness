---
execution_id: 2026_12_17_00_55_04_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-LRH-FOCUS-STATUS-SEMANTICS:WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_CLOSEOUT_NOTE)[2026-12-17T00:54:49+00:00]
work_item: WI-LRH-FOCUS-STATUS-SEMANTICS
status: landed
rerun_of: 2026_12_16_07_17_54_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/947
commit: c2998286bb15b058afd8735080826a10164adcda
created_at: 2026-12-17T00:55:04+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/947
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

`/lrh-land` closeout note for PR #947, the implementation of `WI-LRH-FOCUS-STATUS-SEMANTICS`, run via `/lrh-execute`. A primary record was found, so this note carries the CHAIN-NOTE and leaves the primary record's body untouched.

# Result

PR #947 merged at `c2998286` via `lrh vcs merge --merge --match-head-commit f189cb99`, run by the agent on the human's "Merge and close out" reply and verified `MERGED` through `gh pr view` and the REST API. Closeout landed five execution records, resolved the work item with the approved `resolution:` text, added it to the proposal's `implemented_by` and updated the proposal's README index line to match, and recorded the session alias. `WS-LRH-FOCUS-MODEL` stays `proposed`: it has no unresolved work item, but the human answered that its exit criteria are not all met, because the deferred decisions are neither scheduled nor dropped.

CHAIN-NOTE: `cycles=1; stops=0; gates=[execute-chain, land-chain, review-fix, merge, ws-criteria]; friction=review-found-parsing-edge-cases; self_review_rounds=2; note="All gates were live, asked through question boxes. Frontmatter parsing in the focus-scoped snapshot took three attempts: the first fell back to a quote-keeping parser (P2 from the pre-push review), the second compared unquoted strings and misread folded and escaped YAML (Copilot thread), the third reads with the loader's parser and falls back only for invalid YAML. Lesson: when two consumers must agree on a value, read it with the same parser from the start. The PR-mode substitute review of the head found three P3, recorded and not fixed: non-ValueError parser exceptions now crash the snapshot (the loader raises the same way), undocumented parsing differences, and an invalid status reported as missing. Found during the work: project_summary_from_core_state has no production caller, so the dashboard part of the work item, and the dashboard count and status effects claimed earlier in the proposal and PR #910, are not user-visible. Before the merge the full suite ran on a merge of the head with main (3017 tests OK), then the affected modules on the later main (87 OK). The work item forbids merge_pr; the merge-gate reply was the run-scoped override."`

# Validation

- Merge verified `MERGED`, merge commit `c2998286bb15b058afd8735080826a10164adcda`.
- Real closeout assessment matched the Step 6 preview (same five records and transcript pointer); the README index line was the one edit beyond it.
- Pre-merge: `scripts/test` 3017 tests OK on a merge of the head with `main`; `lrh validate` 0 errors, 1 pre-existing warning.

# Follow-up

- `WS-LRH-FOCUS-MODEL`: schedule or drop the focus registry and `lrh serve` focus views, the resolver's disposition, and multiple active foci, then close it.
- Widen the snapshot fallback's exception handling if it matters.

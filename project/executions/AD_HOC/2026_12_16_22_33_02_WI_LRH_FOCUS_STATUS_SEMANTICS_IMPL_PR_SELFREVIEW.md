---
execution_id: 2026_12_16_22_33_02_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_PR_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL_PR_SELFREVIEW)[2026-12-16T22:33:02+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_16_07_17_54_WI_LRH_FOCUS_STATUS_SEMANTICS_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/947
commit: c2998286bb15b058afd8735080826a10164adcda
created_at: 2026-12-16T22:33:02+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/947
session_transcript: claude-app:017c7be3-d288-4b60-becf-c31f8f62ebd6
---

# Summary

PR-mode /lrh-self-review of PR #947 at head `f189cb99`, the substitute review signal from /lrh-confirm-fixes Step 8: no automatic reviewer covered this head, which includes the snapshot parsing fix made after Copilot's review. Cold-context subagent, report-only.

# Result

Safe to merge; no P1 or P2. Three P3, recorded per the stop-work condition and not fixed:

- Some contrived malformed frontmatter (for example `!!bool maybe`) now crashes `lrh snapshot current_focus`, because `_filter_frontmatter` catches only `ValueError`. Re-verified by the invoking session: the control-plane loader's parser raises the same `KeyError` on that input, so core state already failed on it.
- Parsing changes not spelled out in the PR: flow lists and unindented list items now filter, and a closing delimiter with trailing space is recognised, all matching the loader. The diff-mode `_SELFREVIEW` record says numeric-id and inline-list parsing changes were removed; the later review-response commit brought the loader parser back, so that statement is superseded.
- The filtering note reports `status: off`, `false` or `0` as `missing`; all are invalid statuses.

# Validation

- Top finding reproduced. The subagent ran the four touched test modules (78 tests, OK); the invoking session ran the full suite on a merge of this head with `main` (3017 tests, OK).

# Follow-up

- A later change could widen the fallback's exception handling.

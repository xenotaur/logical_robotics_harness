---
execution_id: 2026_12_14_18_25_15_PR_BRIEF_CONFLICTS_SHAPE_SELFREVIEW
prompt_id: PROMPT(AD_HOC:PR_BRIEF_CONFLICTS_SHAPE_SELFREVIEW)[2026-12-14T18:25:15+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/907
commit: bf28e0cb222295fcbc6415f2de7ca7824eb18832
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/907
session_transcript: claude-app:dc7ab054-6d76-4d02-a27c-408367a4cb6b
created_at: 2026-12-14T18:25:15+00:00
---

# Summary

PR-mode `/lrh-self-review` pass on PR 907 at `17c69c81`, the substitute
review signal for `/lrh-confirm-fixes` Step 8 inside `/lrh-land`. Hosted
reviewers reviewed only `5529fe1e` (PR open). Committed with the closeout on
`main` so the reviewed head stayed the merge head.

# Result

A cold-context `general-purpose` subagent reviewed the full diff. Verdict:
safe to merge, no blocking issues. It confirmed:

- `gather.py` output is unaffected: it always pairs `checked: true` with a
  boolean `clean` and writes SHAs as strings, so the new guards are no-ops
  for gathered data.
- Validation rejects `1`, `0`, `"true"` and `[]` for `checked` and `clean`,
  and accepts booleans and null.
- The merge chip handles every `checked`/`clean`/`files`/`mergeable`
  combination it probed, including the `status.mergeable` fallback.
- The four `data-schema.md` mirrors are byte-identical.

Findings (all NON-BLOCKING; recorded, not fixed, per the run's stop-work
condition):

1. A null or empty `pr.head_sha` leaves an empty `<code></code>` in the
   footer ("Generated from head commit <code></code> against …"). Predates
   this PR; `gather` emits `""` only if `headRefOid` is missing.
2. The docs' error list says "a non-boolean `checked` or `clean`" without
   saying null is accepted (the schema table does), and
   `docs/reference/cli/pr-brief.md` does not mention the `clean: null`
   fallback to `status.mergeable`.
3. A truthy non-bool such as `checked: 1` is now rejected; intended.

The invoking session re-verified the top finding directly: with
`pr.head_sha = None`, the footer rendered
`Generated from head commit <code></code> against main <code>aaaaaaa</code>`.

Fixes applied: none (PR-mode is report-only). No thread reopened.

`rerun_of` is empty: no primary execution record exists for this PR; the
`/lrh-land` backfill record is
`2026_12_14_18_25_16_PR_BRIEF_CONFLICTS_SHAPE_CLOSEOUT`.

# Validation

- Subagent: `tests.pr_brief_tests.render_test` and `gather_test` (44 OK),
  validation and chip probes, mirror `cmp`.
- CI on `17c69c81`: coverage, installed-wheel-smoke, lint, Check workflow
  files, tests — all pass.

# Follow-up

- Optionally omit the head `<code>` when `head_sha` is empty, and tighten the
  doc wording on null conflict flags.

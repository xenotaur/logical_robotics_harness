---
execution_id: 2026_12_11_21_02_38_WI_LRH_STEWARD_EVIDENCE_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_EVIDENCE_REVIEW)[2026-12-11T21:00:31+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_11_05_48_34_WI_LRH_STEWARD_EVIDENCE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/896
commit: 77ba9fbf5a6a0aef78177149c23819385ff7130e
created_at: 2026-12-11T21:02:38+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/896
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

`/lrh-review-response` round 1 for PR #896, inlined from `/lrh-land`
Step 4. Codex reviewed `046837e6` and Copilot reviewed `4975ae42`. Their 2
open threads raise one issue: the work item let a merged PR count as proof
that the branch's content is on the default branch. The maintainer approved
the fix ("Fix it").

# Result

- **The issue:**
  - Codex `PRRT_kwDOR7l1D87CuTqP` and Copilot `PRRT_kwDOR7l1D87CuVf1`, both
    on `WI-LRH-STEWARD-EVIDENCE.md:129`.
  - A merged PR proves coverage only of the head it merged. A branch that
    gained commits after the merge, or a PR merged into another branch,
    would have been reported as on the default branch.
- **The fix, in the work item:**
  - **Required Changes step 5:** `covered_by_merged_pr` now requires two
    things:
    - the PR's merge commit is reachable from `origin/<default>`;
    - the branch tip has no commits after the PR's `headRefOid`.
  - Otherwise the patch-id result stands, with a reason:
    `commits_after_merged_head`, `merged_into_other_branch`,
    `merged_head_missing_locally` or `not_merged`.
  - **Step 2:** `headRefOid` was added to the fields fetched from `gh`.
  - **Acceptance criteria (frontmatter and body):** state the coverage
    rule, and require tests for a branch advanced after a squash merge and
    for a PR merged into a non-default branch.
  - **Risk Notes:** the squash-merge note was reworded to match.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-STEWARD-EVIDENCE`: ready, no warnings.

# Follow-up

- `/lrh-land` Step 5: confirm-fixes resolves the 2 threads against the new
  head.

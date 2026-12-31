---
execution_id: 2026_12_31_06_16_08_WI_SKILLS_CHATGPT_RELEASE_BUNDLES_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_CHATGPT_RELEASE_BUNDLES_REVIEW)[2026-12-31T06:15:55+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_22_20_57_33_WI_SKILLS_CHATGPT_RELEASE_BUNDLES
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1003
commit: 9ccf4681538113e0906bf1e1c4733e62d307e170
created_at: 2026-12-31T06:16:08+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/1003
session_transcript: claude-app:b45207bd-f56d-4b2d-a182-23126acc88a6
---

# Summary

Fixes for the independent review of PR #1003. A fresh subagent reviewed the
exact head `1ed3d00f`, because hosted review runs only when a PR opens. It
reported four findings, all non-blocking. The human chose "Fix now".

# Result

All four were gaps in `WI-SKILLS-CHATGPT-RELEASE-BUNDLES`, and all are fixed
in its text:

1. Rehearsal cleanup was not limited to the draft it created, so an
   implementation using `gh release delete <tag>` could delete a published
   release. The work item now requires deleting by recorded release ID, only
   while it is still a draft, and nothing when creation was refused.
2. "Alongside `dist/*`" could have put skill ZIPs into the PyPI upload. The
   bundles now need their own workflow artifact, built outside the checkout.
3. The first-release check could be forgotten once the implementation PR
   merges. The work item now stays open until that check is recorded in its
   own execution record.
4. The user guide would have pointed to a release that does not exist yet. It
   must now say which releases have bundles and give the export command as
   the route until then.

The evidence for findings 1 and 2 was checked against the `gh` source,
`release.yml` and `src/lrh/dev/versioning.py` before the fixes. The reviewer
verified the work item's other claims about the repository.

# Validation

- CI passed on the reviewed head `1ed3d00f`.
- `lrh validate`: 0 errors, 1 unrelated warning.
- `lrh work-items readiness WI-SKILLS-CHATGPT-RELEASE-BUNDLES`:
  `prompt_ready: yes`, no warnings.

# Follow-up

- CI and an independent review run again on the commit that adds this record,
  before merge.

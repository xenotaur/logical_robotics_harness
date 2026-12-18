---
execution_id: 2026_12_18_03_48_45_LRH_DOC_SKILLS_ADOPTED_PATH
prompt_id: PROMPT(AD_HOC:LRH_DOC_SKILLS_ADOPTED_PATH)[2026-12-18T03:41:51+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/969
commit: 0a616d3293abb99bb24f12a744d569d98bbcd380
created_at: 2026-12-18T03:48:45+00:00
agent: claude_code
instruction_source: "Ad-hoc user request: follow-up to PR #954"
session_transcript: claude-app:b8ccff86-7173-4b64-858b-1dc6f386f062
---

# Summary

Repointed the remaining stale `lrh-doc-skills` proposal references from
`proposals/proposed/` to `proposals/adopted/`: `WS-SKILLS-DOC.md` and all five
copies of the `lrh-workstream` body guide.

# Result

Six one-line changes in PR #969. The `lrh-proposal` execution-record example was
left as is, because it names the file a proposal-creating PR produces. The
approving question had listed that file and counted three copies per skill; the
actual count is five, and this change of scope is stated in the PR body.

# Validation

`scripts/format --check --diff`, `scripts/lint`, `scripts/test` pass;
`lrh validate` 0 errors. A cold-context diff review found no defects (its
`_SELFREVIEW` record is left to closeout).

# Follow-up

None.

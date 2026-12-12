---
execution_id: 2026_12_11_05_48_34_WI_LRH_STEWARD_EVIDENCE
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_EVIDENCE)[2026-12-11T05:38:27+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/896
commit: 77ba9fbf5a6a0aef78177149c23819385ff7130e
created_at: 2026-12-11T05:48:34+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-EVIDENCE.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

`/lrh-work-item` created `WI-LRH-STEWARD-EVIDENCE`, step 2 of
`WS-LRH-SESSION-STEWARD`. It specifies `lrh steward evidence`, a read-only
command that gathers per-session triage facts as JSON:

- the repository, from the session folder's origin;
- the PR, matched by head branch within that repository only;
- the merge state and the PR's execution records;
- worktree dirt;
- whether the branch's content is on the default branch.

# Result

- Created `project/work_items/proposed/WI-LRH-STEWARD-EVIDENCE.md` and
  opened PR #896. The maintainer confirmed the draft before it was written.
- With the maintainer's approval, added the item to
  `WS-LRH-SESSION-STEWARD`'s `work_items:` list on the same PR.
- **Grounded in:**
  - `PROP-LRH-SESSION-STEWARD` Decisions 1 and 7, including the pilot's
    LCATS #502 / LRH #502 evidence error;
  - the workstream's step 2 text;
  - the existing GitHub helpers in `src/lrh/integrations/github/`.
- **Inferred rather than stated by the maintainer:**
  - the module and test file names;
  - `--fetch` as the default, with `--no-fetch` to skip it;
  - the `--input` batch shape;
  - the per-entry failure isolation and the exit-code rule;
  - the status names (`folder_missing`, `not_a_git_repo`, `no_pr`,
    `ambiguous_pr`, `not_lrh_project`);
  - the risk notes.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-STEWARD-EVIDENCE`: ready.

# Follow-up

- After #896 merges, implement the item with `/lrh-implement` or
  `/lrh-execute`.

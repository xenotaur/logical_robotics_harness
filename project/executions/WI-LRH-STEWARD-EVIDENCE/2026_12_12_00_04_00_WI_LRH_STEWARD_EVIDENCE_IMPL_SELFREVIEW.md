---
execution_id: 2026_12_12_00_04_00_WI_LRH_STEWARD_EVIDENCE_IMPL_SELFREVIEW
prompt_id: PROMPT(WI-LRH-STEWARD-EVIDENCE:WI_LRH_STEWARD_EVIDENCE_IMPL_SELFREVIEW)[2026-12-12T00:04:00+00:00]
work_item: WI-LRH-STEWARD-EVIDENCE
status: landed
rerun_of: 2026_12_12_00_04_24_WI_LRH_STEWARD_EVIDENCE_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/901
commit: 191016510b2b1f19eaf9d3b4f8bf3ff5280e1507
created_at: 2026-12-12T00:04:00+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-EVIDENCE.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

A diff-mode `/lrh-self-review` of `b6fda2ec`, run before the first push by
a cold-context subagent. Its verdict was "fix first": 4 should-fix findings
and 3 nits.

# Result

- **Should-fix, all fixed:**
  1. A quoted `pr:` value was missed by the `git grep` prefilter. Fixed:
     grep for the bare URL and check the frontmatter field exactly.
  2. Exceptions could escape `collect()` and abort a batch, for example on
     a non-UTF-8 record. Fixed: `errors="replace"`, a per-step and a
     per-entry catch-all (category `internal`), and a safe `expanduser`.
  3. A subdirectory folder gave a false `not_lrh_project`. Fixed:
     `ls-tree --full-tree`, the `:(top)` pathspec, and `grep --full-name`.
  4. ssh could prompt during fetch. Fixed:
     `GIT_SSH_COMMAND="ssh -o BatchMode=yes"` unless the user sets one.
- **Nits:**
  - Test fixtures now use `GIT_CONFIG_GLOBAL=/dev/null`.
  - The docs' JSON field list is complete.
  - A renamed or transferred repository now gets a `repository_redirect`
    explanation.
  - The `gh` runner has no timeout. This is documented, not fixed.
- **Regression tests added:** a quoted record, a subdirectory folder, an
  undecodable record in a batch, an internal failure, and the redirect.

# Validation

- 37 tests pass in the two test modules, and the full `scripts/test` passes.
- `lrh validate`: 0 errors.

# Follow-up

- None beyond the gh-timeout note.

---
execution_id: 2026_12_12_01_28_10_WI_LRH_STEWARD_EVIDENCE_IMPL_REVIEW
prompt_id: PROMPT(WI-LRH-STEWARD-EVIDENCE:WI_LRH_STEWARD_EVIDENCE_IMPL_REVIEW)[2026-12-12T01:21:07+00:00]
work_item: WI-LRH-STEWARD-EVIDENCE
status: landed
rerun_of: 2026_12_12_00_04_24_WI_LRH_STEWARD_EVIDENCE_IMPL
pr: https://github.com/xenotaur/logical_robotics_harness/pull/901
commit: 191016510b2b1f19eaf9d3b4f8bf3ff5280e1507
created_at: 2026-12-12T01:28:10+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/901
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---
# Summary

Review response for PR #901 (`lrh steward evidence`). The hosted reviewers
(Codex, Copilot) reviewed head `63fe9913` and opened 6 threads covering 5
distinct findings. All 5 were checked against the code, judged valid, and
fixed in `a982def6` with the user's approval.

# Result

1. Merge-only changes read as landed (Codex P1 + Copilot high, 2 threads).
   `git cherry` skips merge commits. Branch content now re-runs each merge
   in `origin/<default>..tip` with `git merge-tree --write-tree` (into a
   throwaway `GIT_OBJECT_DIRECTORY`, with the repository's objects as an
   alternate) and compares trees. A merge that doesn't reproduce makes
   `on_default_branch` null, never true. New fields: `merge_check`,
   `unverified_merges`.
2. Fetch could move local branches or create tags (Copilot high). Fetch now
   uses an explicit `+refs/heads/*:refs/remotes/origin/*` refspec, an empty
   `--refmap`, `--no-tags`, `--no-prune`, `--recurse-submodules=no` and
   `--no-write-fetch-head`.
3. `--pr` could accept a redirected foreign PR (Copilot high). The URL gh
   returns is checked against the resolved repository; a mismatch is
   refused (`pr_repository_mismatch`) with a `repository_redirect` error.
4. `--input ~nosuchuser/...` raised a traceback (Copilot medium).
   `RuntimeError` from `expanduser` is now an `EvidenceError` (exit 2).
5. Unit tests used Git remotes, against AGENTS.md's testing policy (Codex
   P1). The unit fixture now sets `refs/remotes/origin/*` with
   `git update-ref`; no bare remote, push or fetch. The real-fetch tests
   moved to `tests/smoke/steward_evidence_smoke.py`, plus a new test that a
   configured local-branch mapping, tags, `fetch.prune` and FETCH_HEAD are
   all left alone.

Docs (`docs/reference/cli/steward.md`) updated for the fetch command, the
merge check, the new JSON fields and the `--pr` redirect check.

# Validation

- The 6 new/changed regression tests fail against the pre-fix source
  (3 failures, 3 errors) and pass after.
- `tests.steward_evidence_test`: 30 tests OK (~14s, local temp repos only).
- `tests/smoke/steward_evidence_smoke.py`: 3 tests OK.
- `scripts/test --log`: pass. black and ruff check: clean.
- `lrh validate`: 0 errors, 1 pre-existing warning.
- Live run on this repository with fetch: PR #896 MERGED, 5 records,
  covered; tag count unchanged.

# Follow-up

- The evidence unit tests still spawn many local `git` processes (~14s).
  A faster fake-git boundary was not built; noted for the closeout.

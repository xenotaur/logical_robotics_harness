---
execution_id: 2026_12_12_00_04_24_WI_LRH_STEWARD_EVIDENCE_IMPL
prompt_id: PROMPT(WI-LRH-STEWARD-EVIDENCE:WI_LRH_STEWARD_EVIDENCE_IMPL)[2026-12-11T21:32:57+00:00]
work_item: WI-LRH-STEWARD-EVIDENCE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/901
commit: 191016510b2b1f19eaf9d3b4f8bf3ff5280e1507
created_at: 2026-12-12T00:04:24+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-EVIDENCE.md
session_transcript: claude-app:0645e2b5-6cb8-4044-831a-b5bbd358079a
---

# Summary

`/lrh-execute WI-LRH-STEWARD-EVIDENCE` implemented `lrh steward evidence`,
step 2 of `WS-LRH-SESSION-STEWARD`. The maintainer approved the run plan at
the chain gate. The command is a read-only, per-session evidence gatherer.
For one session or a batch it reports:

- the repository, from the folder's origin;
- the PR, matched by head branch within that repository only;
- merge state, and the PR's execution records on the default branch;
- worktree dirt;
- the branch's content on the default branch, under the merged-PR coverage
  rule tied to the revision that merged.

# Result

- **New module:** `src/lrh/steward_evidence.py` (`collect`, `collect_batch`,
  `load_requests`, `parse_github_remote`, and the formatters).
- **CLI:** the `evidence` subcommand in `src/lrh/cli/main.py`, dispatched
  before the steward store's archive-root resolution, since it doesn't use
  the store.
- **Tests:** 28 in `tests/steward_evidence_test.py` and 3 more in
  `tests/cli_tests/steward_test.py`. They cover every acceptance case:
  - a PR with the same number in another repository (including a gh that
    ignores `--repo`);
  - a branch advanced after its squash merge;
  - a PR merged into a non-default branch;
  - a missing merge commit or missing merged head;
  - ambiguous and missing matches;
  - quoted `pr:` records, a subdirectory folder, and the index left
    untouched;
  - batch failure isolation.
- **Docs:** an `evidence` section in `docs/reference/cli/steward.md`.
- **Nits from the #896 closeout note, addressed:**
  - an exit-128 merge commit is detected with `git cat-file` and reported
    as `merge_commit_missing_locally`;
  - fetch adds `--no-write-commit-graph`, and the docs list exactly what it
    writes (objects, `FETCH_HEAD`, remote-tracking refs);
  - the `no_unique_pr` and exit-128 cases are tested.
- **Bug found by tests during the build:** a `--repository` override was
  ignored when the folder was missing. Fixed.
- **Pre-push self-review:** 4 should-fix findings and 3 nits, all fixed in
  the second commit. See the `_IMPL_SELFREVIEW` record.

# Validation

- `scripts/format --check --diff` and `scripts/lint`: clean.
- `scripts/test`: pass.
- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh steward evidence --folder . --branch xenotaur/feat/wi-lrh-steward-evidence --no-fetch`
  reports PR #896 as MERGED, with 5 landed records, covered by the merged
  PR. It reports the same from the `docs/` subdirectory.

# Follow-up

- **Not fixed:** the `gh` runner (`gh_client.run_gh`) has no timeout, so a
  stalled `gh` call can hang a sweep. The docs say so.
- Land #901 with `/lrh-land`, inlined by `/lrh-execute`.

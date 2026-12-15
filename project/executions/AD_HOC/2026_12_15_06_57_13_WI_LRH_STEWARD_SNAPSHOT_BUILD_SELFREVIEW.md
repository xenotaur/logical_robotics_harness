---
execution_id: 2026_12_15_06_57_13_WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_SNAPSHOT_BUILD_SELFREVIEW)[2026-12-15T06:57:13+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_27_WI_LRH_STEWARD_SNAPSHOT_BUILD
pr: https://github.com/xenotaur/logical_robotics_harness/pull/922
commit: b955202157396419d1d15cc0eca63715122e3c7c
created_at: 2026-12-15T06:57:13+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/922
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Third PR-mode `/lrh-self-review` of PR #922, at head
b607519aa42d10f63afd3a57769cd00475e06be4 (the 7-fix commit). The user asked
for it ("Fix and re-review"). A cold-context general-purpose subagent
reviewed the diff from 1856242b and the whole work item.

# Result

Verdict: needs changes. One blocking finding; all 7 earlier fixes were
confirmed present.

1. **Blocking: the store lock can't keep `latest.json` on the newest
   snapshot.** Each build fixes `generated_at` before it locks, so builds
   reach the lock in finishing order, not timestamp order. Re-verified
   directly: `_store_lock` (`steward_workflow.py:229-244`) is a plain
   advisory `flock`, and on non-POSIX platforms it yields without locking.
   This fired the run's stop condition, so the chain halted and the choice
   went to the user, who chose option (b), newer wins:
   - under the lock, build reads the existing `latest.json`'s
     `generated_at`;
   - if that is later, build keeps its timestamped file, leaves
     `latest.json` alone and warns `latest_newer`;
   - an unreadable `latest.json` is replaced with a `latest_unreadable`
     warning;
   - the lock's stated purpose is now only to keep one build's steps from
     interleaving, and build runs unlocked where the platform has none.
2. **Non-blocking: step 2 could hard-link `latest.json` to the timestamped
   file.** Fixed: step 2 writes `latest.json` from its own temporary file,
   and a test checks the two are separate files.
3. **Nit: "no new file is left behind" was too broad.** Fixed: the
   guarantee is "no new snapshot file, on a handled failure". It is marked
   best effort, and the doc notes that the lock may create
   `.steward.lock`.

The frontmatter acceptance, the warnings list, the tests and the
Acceptance Criteria were updated to match.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing warning.
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-BUILD`: prompt_ready
  yes.

# Follow-up

- CI on the fix commit, then the merge and closeout ask.

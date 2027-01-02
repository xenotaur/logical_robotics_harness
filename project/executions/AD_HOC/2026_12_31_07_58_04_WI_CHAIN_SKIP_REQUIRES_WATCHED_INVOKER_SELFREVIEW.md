---
execution_id: 2026_12_31_07_58_04_WI_CHAIN_SKIP_REQUIRES_WATCHED_INVOKER_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_CHAIN_SKIP_REQUIRES_WATCHED_INVOKER_SELFREVIEW)[2026-12-31T07:58:04+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_31_07_58_21_WI_CHAIN_SKIP_REQUIRES_WATCHED_INVOKER
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1040
commit: 816a54d50b58bc4992b47afa4bbbc414eb4ed662
created_at: 2026-12-31T07:58:04+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER.md
session_transcript: claude-app:708f8a5c-20da-4910-bafb-fdecde18e51e
---

# Summary

Diff-mode self-review of the WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER change by a
cold-context subagent, before the first push.

# Result

No blocking findings. Three P2 findings, all in the `/lrh-config-gates` Step 2
offer text, and six P3 findings. The invoking session re-verified the top two
P2s (`targets: [codex]` makes `--invoker claude` report false; a private
worktree changes project-scope paths) and the traceback.

Fixed:

1. P2: the "loaded from a directory in neither list" rule misfired on
   project-scope installations and on null coverage. Now limited to the plugin.
2. P2: adding one target could stop watching the current one. The offer now
   shows the full new `targets` list.
3. P2: unclear replies with several entries, and the plugin note suppressed
   other offers. Rewritten.
4. P3: `--invoker-skills-dir` with an unknown `~user` raised a traceback. Now
   false with a reason, with a test.
5. P3: a missing `invoker_watched` was always blamed on an older CLI. Reworded.
6. P3: two wording and wrapping fixes.

Not fixed:

- P3: the summaries in `lrh-land/SKILL.md` and `lrh-execute/SKILL.md` omit
  requirement 6. Pre-existing, and outside the approved file list. The
  same summary in the shared flow was fixed.
- P3: without a directory, an agent running from the plugin is judged by its
  standard installation. The work item allows this.

# Validation

After the fixes, on the branch merged with main at 99c963ef: 3424 tests ran, 0
failures, equal to the discovered count. Format and lint clean. `lrh validate`:
0 errors, 1 warning (OWNER_NOT_IN_CONTRIBUTORS on an unrelated work item).

# Follow-up

Consider adding requirement 6 to the two skill summaries.

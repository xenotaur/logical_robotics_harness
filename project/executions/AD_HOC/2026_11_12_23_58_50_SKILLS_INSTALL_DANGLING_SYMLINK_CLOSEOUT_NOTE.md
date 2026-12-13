---
execution_id: 2026_11_12_23_58_50_SKILLS_INSTALL_DANGLING_SYMLINK_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:SKILLS_INSTALL_DANGLING_SYMLINK_CLOSEOUT_NOTE)[2026-11-12T23:58:50+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_26_07_48_32_SKILLS_INSTALL_DANGLING_SYMLINK
pr: https://github.com/xenotaur/logical_robotics_harness/pull/856
commit: f84399474129de24256ca7becc1059d12a2455c5
created_at: 2026-11-12T23:58:50+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/856
session_transcript: claude-app:12a73f73-ccc5-4308-abe1-4ceb4827d712
---

# Summary

Closeout note for PR #856 (protect dangling symlinked skill directories in
`lrh skills install`/`status`/`check`), landed via /lrh-land. The primary
record body is immutable, so the CHAIN-NOTE lives here.

# Result

PR #856 merged as f8439947 (merge commit via `lrh vcs merge`, SHA-locked to
head c0230604) after an owner-authorized, agent-executed merge. The primary,
_SELFREVIEW, _CONFIRM and _CONFIRM_SELFREVIEW records were landed with this
commit and session pointer.

CHAIN-NOTE: cycles=0; stops=0; gates=[chain-init, merge]; friction=stale-branch-conflict; self_review_rounds=1; bot_rounds=1; note="Hosted first-push reviews (Copilot, Codex) clean; no review-response round. Branch was 57 commits behind main and conflicted only in project/sessions/index.jsonl; resolved by taking main's index and re-recording the session alias row. Substitute PR-mode self-review clean; its out-of-diff note (gate_staleness.py:604 bare exists() on skill paths, read-only advisory) recorded as an unfiled follow-up."

# Validation

Merge state verified MERGED before closeout; lrh validate and
closeout-sync results are in the closeout commit.

# Follow-up

Optional, not filed: `src/lrh/gate_staleness.py:604`
(`describe_watch_coverage`) checks skill presence with bare `.exists()`,
so a dangling symlinked skill would not mark that installation as present
in the unwatched-installs advisory.

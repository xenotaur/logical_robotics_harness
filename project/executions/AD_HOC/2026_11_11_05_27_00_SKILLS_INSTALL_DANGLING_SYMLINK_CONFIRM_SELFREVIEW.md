---
execution_id: 2026_11_11_05_27_00_SKILLS_INSTALL_DANGLING_SYMLINK_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:SKILLS_INSTALL_DANGLING_SYMLINK_CONFIRM_SELFREVIEW)[2026-11-11T05:27:00+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_26_07_48_32_SKILLS_INSTALL_DANGLING_SYMLINK
pr: https://github.com/xenotaur/logical_robotics_harness/pull/856
commit: f84399474129de24256ca7becc1059d12a2455c5
created_at: 2026-11-11T05:27:00+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/856
session_transcript: claude-app:12a73f73-ccc5-4308-abe1-4ceb4827d712
---

# Summary

PR-mode `/lrh-self-review` pass, run from `/lrh-confirm-fixes` Step 8
(inline in `/lrh-land`) as the substitute review signal for the `_CONFIRM`
commit `c023060476b766a66797b5e8b670073ab37b36f1`, after `origin/main` was
merged into the branch.

# Result

- Mode: PR-mode, report-only; substitute review signal. Verdict: safe to
  merge as-is once CI is green (it is: 5/5 pass on `c0230604`).
- Verified: the installer guard never follows the link and covers both
  `install_skills` and `inspect_skills`; `--force` unlinks the link itself;
  the merge `c2a08bf6` resolved cleanly (`project/sessions/index.jsonl`
  has main's 53 rows, one changed line for host `12a73f73…` listing PR
  856, no markers, no lost rows); 145 skills tests and 2410 total pass;
  with `installer.py` at `origin/main`, exactly 5 new tests fail; docs,
  PR description, and all three PR execution records are accurate.
- Findings: 0 blocking. Notes:
  1. Out of this PR's diff, pre-existing on `main`:
     `src/lrh/gate_staleness.py:604` (`describe_watch_coverage`) checks
     skill presence with bare `.exists()`, so a dangling symlinked skill
     would not mark an installation as present in the unwatched-installs
     advisory. Read-only output, low severity. Independently re-verified
     by the invoking session.
  2. The PR body's validation numbers (2377 tests) predate the main merge;
     the `_CONFIRM` record carries the post-merge numbers (2410).
  3. Cosmetic: `_make_dangling_skill_root` is duplicated in two test
     classes, matching the file's per-class helper style.

# Validation

- Subagent: `scripts/test` (2410 OK), `scripts/lint` (exit 0),
  `scripts/format --check --diff` (clean), `lrh validate` (0 errors);
  revert check of `installer.py`.

# Follow-up

Note 1 dispositioned in the `/lrh-land` CHAIN-NOTE.

---
execution_id: 2026_12_12_19_36_27_WI_LRH_STEWARD_DASHBOARD_RENDER_REVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_DASHBOARD_RENDER_REVIEW)[2026-12-12T19:36:22+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/905
commit: 4687c766041e37573aee415c554785b6dd32100b
created_at: 2026-12-12T19:36:27+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/905
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Review-response round for PR #905 (WI-LRH-STEWARD-DASHBOARD-RENDER), run
inline from `/lrh-land` Step 4 after the user approved the land chain.
Three findings from Copilot and Codex; two of them were the same issue.

The pre-mint slug check matched
2026_12_12_01_43_25_WI_LRH_STEWARD_DASHBOARD_RENDER_REVIEW, which is #902's
landed review record for the same slug, not a prior attempt on this PR, so
this record carries no `rerun_of`.

# Result

1. Fixed temporary filename (Codex P2, thread r4896615904; Copilot,
   r4896629043). Reproduced first: rendering a valid snapshot named
   `.dashboard.html.tmp` with the default output exited 0 and left only
   `dashboard.html`, so the snapshot was destroyed. The CLI now writes
   through `tempfile.NamedTemporaryFile(dir=out.parent, delete=False)`, a
   uniquely named, exclusively created file, then renames it into place and
   removes only that file on failure.
2. Truncated SHAs (Copilot, r4896629068): the lock list showed both SHAs cut
   to seven characters, so `aaaaaaa1` and `aaaaaaa2` looked identical on a
   card marked stale. The list now shows both SHAs in full (`sha_text`,
   "unknown" when absent).
3. Hidden column on narrow screens (Copilot, r4896629100): the 640px media
   query hid the fourth column of every session table, which dropped
   Parked's Check text and Unsorted's repository. Narrow tables now scroll
   horizontally instead.

Regression tests: a snapshot named like the old temporary survives, and no
stray file is left; full SHAs are shown; no column is hidden.

# Validation

- 54 dashboard tests pass; `scripts/lint` and `scripts/format --check` clean.
- Full `scripts/test` and `lrh validate` re-run before pushing.

# Follow-up

None.

---
execution_id: 2026_12_19_01_41_54_WI_LRH_STEWARD_DASHBOARD_POLISH
prompt_id: PROMPT(WI-LRH-STEWARD-DASHBOARD-POLISH:WI_LRH_STEWARD_DASHBOARD_POLISH)[2026-12-19T01:20:14+00:00]
work_item: WI-LRH-STEWARD-DASHBOARD-POLISH
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/976
commit: 78cc9f2b7022bf8e0d49238de9a212a44a1a967a
created_at: 2026-12-19T01:41:54+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-DASHBOARD-POLISH.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Implemented `WI-LRH-STEWARD-DASHBOARD-POLISH` through `/lrh-execute`: title case, session links, PRs from the scan, and an Untriaged signals block in Needs you.

# Result

- `steward_build.py`: scan `prs_acted_on` entries become `prs` with `head_sha: null`; evidence wins, names match whatever their case, unknown states are skipped with `scan_pr_no_state`, and open inbox rows naming no listed session go to `inbox_items`.
- `steward_snapshot.py`: null `head_sha` allowed; new `lock_pr_no_head` error; `inbox_items` checked.
- `render.py`: session links from validated ids, PRs in four lists (Ready to close uses cards, so a line instead of a column), Untriaged signals.
- Link test (maintainer, 2026-12-19): clicking a session name in the private artifact gave "this link cannot be opened here", also in Chrome. The artifact guide says non-web links fail for many viewers, so the viewer, not the address, is the likely cause (inferred). The maintainer chose "copy here, link locally": `artifact` has a Copy session ID button, `standalone` keeps links.
- The maintainer made that choice after opening the standalone page; whether a link there opened its session was not reported.
- Signals are hidden for sessions waiting on the maintainer or judged `verified` within 24 hours. This is narrower than the acceptance text and is recorded in Decision 5.
- Corrected a wrong statement about `confirm_fixes_batch` in the PR #968 closeout note.
- Idempotence: the slug check failed on GitHub timeouts (exit 3). The maintainer approved going ahead on other evidence: no local record, no remote branch, and no match in the files of the 23 open PRs.
- Live rebuild with fresh data (63 sessions): 45 sessions have PRs, up from 9 of 60.

# Validation

- `scripts/test --log`: 3077 tests, 4 failures, all skill-mirror checks caused by one reference edit. The edit was reverted and those checks then passed; the full suite was not rerun locally after the revert.
- After the link-test change (2026-12-19): `scripts/test --log`, all 3078 tests passed. The Copy session ID button was clicked in a browser on the synthetic fixture page with the clipboard call stubbed: it copies the id, and if refused shows and selects it. Not yet clicked in the artifact viewer.
- `scripts/lint`: passed. `lrh validate`: 0 errors. `lrh steward snapshot validate` on the valid fixture: passed.

# Follow-up

- Opening sessions from an installed dashboard or the LRH Console is a backlog entry (`project/design/backlog.md`).
- `lrh-session-triage/references/report-format.md` should say a lock's PR needs a known `head_sha`; its generated copies must be regenerated with it.

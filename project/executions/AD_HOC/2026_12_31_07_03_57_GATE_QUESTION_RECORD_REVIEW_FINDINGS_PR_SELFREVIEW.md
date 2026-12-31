---
execution_id: 2026_12_31_07_03_57_GATE_QUESTION_RECORD_REVIEW_FINDINGS_PR_SELFREVIEW
prompt_id: PROMPT(AD_HOC:GATE_QUESTION_RECORD_REVIEW_FINDINGS_PR_SELFREVIEW)[2026-12-31T07:03:57+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_24_21_20_52_GATE_QUESTION_RECORD_REVIEW_FINDINGS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1025
commit: 6454a652711f02a367c743b342626c11b0e90abc
created_at: 2026-12-31T07:03:57+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/1025
session_transcript: claude-app:395ffdb3-e99b-45fa-95f9-2d0561a77a34
---

# Summary

PR-mode substitute review of PR #1025 at 235f5b6d, inside /lrh-land; no bot review covered the _CONFIRM commit.

# Result

Cold-context subagent; 0 blocking findings, safe to merge. Non-blocking, not fixed in this PR:
1. New in this PR: `_EMPHASIS_RE` strips paired underscores inside code spans and fences, so a fenced `rm _old_ build` shows the command `rm old build`, and `python -m pkg.__main__` shows `python -m pkg.main`.
2. Already on main: some longer names show shorter values, against the schema doc: `WI-A:2`, `WI-A.md.bak`, `WI-A+b` and an escaped `WI-A\_2` show `WI-A`; `v1.2.0` shows `2.0`. Underscores also pair across table cells.
3. New false refusals, which fall back to asking live: `WI-A/WI-B`, `WI-A.yaml`, a PR URL shown only with `/files`, and emphasized text over 500 characters (limit undocumented).
4. U+FE0F: refused after U+303D, accepted after `+ < = > ~ |`; the doc says only after a character with an emoji form.
5. Slow on contrived input: about 3 s per value at 180-360 KB; the combining-mark check copies the tail of the text for each match.

# Validation

The invoking session reproduced finding 1 and three examples of finding 2 (`WI-A:2`, `WI-A.md.bak`, `v1.2.0`) against the source; findings 3-5 were not re-run.

# Follow-up

Findings 1 and 2 must be fixed before WI-LRH-APPROVE-SIGNER ships. Suggested approach: match commands exactly as written instead of adding Markdown rules.

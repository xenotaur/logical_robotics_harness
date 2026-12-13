---
execution_id: 2026_12_13_01_11_17_WI_LRH_STEWARD_THREADS_RESOLVE
prompt_id: PROMPT(WI-LRH-STEWARD-THREADS-RESOLVE:WI_LRH_STEWARD_THREADS_RESOLVE)[2026-12-12T20:12:25+00:00]
work_item: WI-LRH-STEWARD-THREADS-RESOLVE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/912
commit: cdf754569ace88980c7ec443e68244acdf72d0da
created_at: 2026-12-13T01:11:17+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-THREADS-RESOLVE.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Implemented WI-LRH-STEWARD-THREADS-RESOLVE (D3 of the WS-LRH-SESSION-STEWARD
dashboard track) via `/lrh-execute`: `lrh steward threads resolve THREADS
FACTS` assigns each session one primary thread by PROP-LRH-WORK-DASHBOARD
Decision 2. The run plan was approved with six folded-in fixes: the fixture
name, de-duplicated rule 4 roots, the case rules, finding codes for invalid
facts, a `text` default format, and the report's path keys.

# Result

PR https://github.com/xenotaur/logical_robotics_harness/pull/912.

- New module `src/lrh/steward_threads.py`: `validate_facts` (codes
  `facts_not_object`, `missing_field`, `wrong_type`, `session_id`,
  `duplicate_session`), `resolve`, and JSON and text output. It reuses D1's
  loaders, `Finding` and `ASSIGNED_BY_VALUES`.
- Precedence: pin; work item, then workstream (exact); PR author
  (case-insensitive); repository (case-insensitive, mapped to root threads,
  de-duplicated); sidebar group (exact). The first rule with any candidate
  decides. A tie is Unsorted with the candidates in declared order, and
  later rules are not tried. Rule 6 suggestions apply to Unsorted sessions
  only. A pin for a session absent from the facts gives a `stale_pin`
  warning.
- CLI `threads resolve`: exit 0 resolved, 1 either input invalid (both
  files' findings printed), 2 usage, unreadable or unparsable. It reads its
  two files and writes nothing.
- Fixtures: session_facts_valid, session_facts_ties, session_facts_invalid
  and threads_ties.
- Docs: schema reference (Session facts, Thread resolution, facts
  findings), CLI reference (`threads resolve`), and the schemas README.
- Diff-mode self-review (record
  2026_12_13_01_07_10_WI_LRH_STEWARD_THREADS_RESOLVE_SELFREVIEW): no
  blocking issues. Its verified finding (hyphenated ids in titles) and seven
  nits were fixed before the push.

# Validation

- `scripts/format --check --diff`: clean. `scripts/lint`: clean.
- `scripts/test`: 2725 tests OK, including 37 resolver tests.
- `lrh validate`: 0 errors, 1 pre-existing warning
  (OWNER_NOT_IN_CONTRIBUTORS on WI-LRH-DURABLE-MANUAL-RUN-STATE).
- `lrh steward threads resolve tests/fixtures/steward/threads_valid.yaml
  tests/fixtures/steward/session_facts_valid.json --format json` exits 0.

# Follow-up

- D4 (`lrh steward snapshot build`) will call this resolver. It stays
  unfiled until evidence and scan land.

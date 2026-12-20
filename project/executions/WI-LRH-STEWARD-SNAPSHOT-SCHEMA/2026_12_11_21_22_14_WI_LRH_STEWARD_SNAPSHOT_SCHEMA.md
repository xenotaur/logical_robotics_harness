---
execution_id: 2026_12_11_21_22_14_WI_LRH_STEWARD_SNAPSHOT_SCHEMA
prompt_id: PROMPT(WI-LRH-STEWARD-SNAPSHOT-SCHEMA:WI_LRH_STEWARD_SNAPSHOT_SCHEMA)[2026-12-11T21:01:11+00:00]
work_item: WI-LRH-STEWARD-SNAPSHOT-SCHEMA
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/900
commit: c2db30c197882009d3bea4e6557cf75ed1210249
created_at: 2026-12-11T21:22:14+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-STEWARD-SNAPSHOT-SCHEMA.md
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

Implemented `WI-LRH-STEWARD-SNAPSHOT-SCHEMA` (dashboard track D1) via
`/lrh-execute`: steward snapshot schema v1 and the `threads.yaml` format as a
reference doc, with plain-Python validators behind
`lrh steward snapshot validate` and `lrh steward threads validate`, synthetic
fixtures and tests. The three round-2 self-review findings from PR #895 were
folded into the work item at the `/lrh-execute` plan gate.

# Result

- `src/lrh/steward_snapshot.py`: loaders (`LoadError` for unreadable or
  unparsable files) and `validate_snapshot` / `validate_threads` returning
  `(errors, warnings)` as `Finding(code, location, message)`.
- `src/lrh/cli/main.py`: `lrh steward snapshot validate PATH` and
  `lrh steward threads validate PATH` (`--format text|json`; exit 0 valid,
  1 invalid, 2 usage error or unreadable/unparsable file). They take no
  `--archive-root` and never open the store.
- `docs/reference/schemas/steward-snapshot.md` (new), linked from
  `docs/reference/schemas/README.md`; `docs/reference/cli/steward.md`
  documents both subcommands.
- `tests/fixtures/steward/`: 34 synthetic fixtures. The valid snapshot covers
  every lifecycle value and ask kind; the valid `threads.yaml` nests three
  deep with pins; one fixture per finding code (19 snapshot errors,
  3 snapshot warnings, 9 threads errors, 1 threads warning).
- `tests/steward_snapshot_test.py` and
  `tests/cli_tests/steward_snapshot_test.py`: 56 tests, including one that
  asserts each fixture yields exactly its own code and that the fixture set
  covers every code.
- Work item amended (round-2 findings): acceptance names all seven
  vocabularies and both validators; `thread: {id, assigned_by, candidates}`
  for Unsorted sessions; `ready_reply` required only for `simple_yes` and
  `choose` (a relaxation, called out in the PR). Nits: `assigned_by` wording,
  timestamp definition, thread-id slug rule. `WS-LRH-SESSION-STEWARD` D1 now
  names `threads validate`.
- Prior-art check: present in the work item (follow `pr_brief/render.py`'s
  `validate()`; no new dependency).

# Validation

- `scripts/version tools`: ruff 0.15.12, black 26.3.1 (Python 3.11).
- `scripts/format --check --diff`: pass. `scripts/lint`: pass.
- `scripts/test`: 2588 tests OK.
- `lrh validate`: 0 errors, 1 pre-existing warning
  (`WI-LRH-DURABLE-MANUAL-RUN-STATE` owner not in contributors).
- `lrh work-items readiness WI-LRH-STEWARD-SNAPSHOT-SCHEMA`: prompt_ready yes.
- `lrh steward snapshot validate tests/fixtures/steward/snapshot_valid.json --format json`
  and `lrh steward threads validate tests/fixtures/steward/threads_valid.yaml --format json`:
  both `"valid": true`.
- Diff-mode self-review: see
  `project/executions/AD_HOC/2026_12_11_21_21_41_WI_LRH_STEWARD_SNAPSHOT_SCHEMA_SELFREVIEW.md`;
  its blocking finding (unhashable values crashed the validators) was
  re-verified and fixed before the first push, and validation was re-run.

# Follow-up

- Dashboard track D2–D4 (render, thread resolution, snapshot build) are left
  unfiled, as directed.
- Known, unchanged: a wrong-typed `threads` cascades into per-session
  `unknown_thread` errors; duplicate JSON/YAML keys collapse silently in the
  parsers.

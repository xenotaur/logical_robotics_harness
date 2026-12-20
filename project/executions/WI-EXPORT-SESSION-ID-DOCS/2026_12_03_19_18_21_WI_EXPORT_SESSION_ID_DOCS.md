---
execution_id: 2026_12_03_19_18_21_WI_EXPORT_SESSION_ID_DOCS
prompt_id: PROMPT(WI-EXPORT-SESSION-ID-DOCS:WI_EXPORT_SESSION_ID_DOCS)[2026-12-03T19:04:22+00:00]
work_item: WI-EXPORT-SESSION-ID-DOCS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/883
commit: 30c0a7c1593ccb10dee48dc710929ac825b95e9e
agent: claude-code
instruction_source: project/work_items/proposed/WI-EXPORT-SESSION-ID-DOCS.md
session_transcript: claude-app:c27ef998-e04d-42a9-8a08-410a84652223
created_at: 2026-12-03T19:18:21+00:00
---

# Summary

Implement `WI-EXPORT-SESSION-ID-DOCS` via `/lrh-implement`: user-facing docs for
the `/lrh-export` and `/lrh-session-id` skill families, plus the stale
planning-doc and help-text fixes from the 2026-09-24 audit. Scope additions
approved at the Step 4 plan gate: document `/lrh-session-id-antigravity` as
shipped (`antigravity-app:<conversation-id>`), and fix the stale "once it
ships" line in `src/lrh/skills/lrh-session-id/SKILL.md` with re-rendered
install copies.

# Result

PR: https://github.com/xenotaur/logical_robotics_harness/pull/883 (branch
`xenotaur/feat/wi-export-session-id-docs`, based on `origin/main` `52da0bb9`).

- New: `docs/conversations/claude_export.md`,
  `docs/conversations/antigravity_export.md`,
  `docs/reference/export-and-session-id-skills.md`.
- Updated: `docs/conversations/codex_export.md`, `docs/conversations/README.md`,
  `docs/conversations/conversation-capture-options.md`,
  `docs/reference/README.md`, `docs/reference/cli/conversation.md` (one
  sentence, vendor-neutral `inspect-export`).
- `project/design/backlog.md`: manifest-generalization entry marked resolved,
  linked to `PROP-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES`.
- `project/design/proposals/README.md`: Codex app-server export entry moved to
  `adopted/` (`adopted` / `implemented`); skill-families proposal added.
- `src/lrh/cli/main.py`, `src/lrh/conversations/export_inspector.py`:
  vendor-neutral `inspect-export` help and description.
- `src/lrh/skills/lrh-session-id/SKILL.md`: "once it ships" removed; rendered
  into `.claude/`, `.agents/`, `.gemini/plugins/lrh/` and `plugins/lrh/`.

Prior-art check: present in the WI (Proceed). Demand match: backlog entry
resolved by this item. `WI-SKILLS-TUTORIAL` (PR #558, not on main) not
overlapped.

Self-review (diff-mode): see
`project/executions/AD_HOC/2026_12_03_19_17_41_WI_EXPORT_SESSION_ID_DOCS_SELFREVIEW.md`;
3 inaccuracies and 1 nit fixed before push.

# Validation

All `lrh` commands run from the branch with `PYTHONPATH=src` (the global `lrh`
tracks a stale checkout).

- `scripts/version tools`: Python 3.11.8, ruff 0.15.12, black 26.3.1, pylint
  2.16.2 (pyright not installed).
- `scripts/format --check --diff`: 311 files unchanged.
- `scripts/lint`: all checks passed.
- `scripts/test`: 2483 tests, OK.
- `lrh validate`: 0 errors, 1 pre-existing warning (unrelated resolved WI).
- `lrh conversation inspect-export --help`: vendor-neutral.
- `tests/packaging_tests/skills_mirror_sync_test.py`,
  `skills_claude_plugin_sync_test.py`: OK.

# Follow-up

- Correct "A future `/lrh-session-id` dispatcher" in
  `src/lrh/skills/lrh-session-id-claude/SKILL.md` and re-render.
- Update the manual-only skill list in
  `docs/how-to/use-lrh-with-agent-assistants.md` (lines 241, 295).
- Fix pre-existing stale `proposed/` links (Antigravity exporter, target-aware
  install) and add the adopted Claude exporter entry in
  `project/design/proposals/README.md`.
- After merge: `/lrh-closeout` resolves the WI; the workstream and
  `PROP-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES` adoption can then be closed out.

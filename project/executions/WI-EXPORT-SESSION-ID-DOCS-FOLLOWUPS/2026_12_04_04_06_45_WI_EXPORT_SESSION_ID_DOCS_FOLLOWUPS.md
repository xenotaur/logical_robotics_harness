---
execution_id: 2026_12_04_04_06_45_WI_EXPORT_SESSION_ID_DOCS_FOLLOWUPS
prompt_id: PROMPT(WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS:WI_EXPORT_SESSION_ID_DOCS_FOLLOWUPS)[2026-12-04T02:07:53+00:00]
work_item: WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/887
commit: 54d2c853b00d3d53a5c7a7c6fecb2073d0f33949
agent: claude-code
instruction_source: project/work_items/proposed/WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS.md
session_transcript: claude-app:c27ef998-e04d-42a9-8a08-410a84652223
created_at: 2026-12-04T04:06:45+00:00
---

# Summary

Implemented `WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS` with `/lrh-implement`: five
wording and link fixes left over from the PR #883 reviews. The user approved
the plan at the Step 4 gate. Implementation commit: `97738f02`.

# Result

1. `src/lrh/skills/lrh-session-id-claude/SKILL.md:47` now describes
   `/lrh-session-id` as the shipped dispatcher. The `.claude/`, `.agents/`,
   `.gemini/plugins/lrh/` and `plugins/lrh/` copies were re-rendered with
   `lrh skills install --local --target all --source current-repo --force` and
   `lrh skills export --target claude-plugin --source current-repo --out .`.
2. `docs/conversations/claude_export.md:85` no longer shows `--format json` in
   the skill-verification example.
3. The CLI examples in `claude_export.md`, `antigravity_export.md` and
   `codex_export.md` now set `PRIVATE_DIR` to a placeholder and run
   `mkdir -p "$PRIVATE_DIR"` before using it.
4. In `docs/how-to/use-lrh-with-agent-assistants.md`, both manual-only
   passages now name the three deprecated stubs whose frontmatter sets
   `disable-model-invocation: true`, and the cloud-session bullet points to
   their replacements.
5. In `project/design/proposals/README.md`, the Antigravity exporter and
   target-aware install entries now link to `adopted/` with status `adopted` /
   `implemented`, matching their frontmatter. A Claude conversation exporter
   entry was added.

Self-review (`2026_12_04_04_05_01_WI_EXPORT_SESSION_ID_DOCS_FOLLOWUPS_SELFREVIEW`)
found 0 bugs and 3 nits. The one in-scope nit is fixed.

# Validation

- `scripts/version tools`: Python 3.11 (Anaconda base env).
- `scripts/format --check --diff`: clean.
- `scripts/lint`: clean.
- `scripts/test`: 2483 tests OK in 237s.
- `lrh validate`: 0 errors, 1 warning that predates this change
  (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- The work item's three `git grep` checks return no matches.

# Follow-up

- `project/design/proposals/README.md` still has no entries for several other
  adopted proposals (out of scope; see the self-review record).

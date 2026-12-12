---
id: WI-EXPORT-SESSION-ID-DOCS-FOLLOWUPS
title: "Fix the five PR #883 review follow-ups in the export and session-ID docs"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #887: five PR #883 review follow-ups fixed in the export and session-ID docs and skill.'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES
related_design:
  - project/design/proposals/adopted/lrh-export-session-id-skill-families/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - change_skill_behavior
  - rewrite_adopted_or_resolved_documents
acceptance:
  - "src/lrh/skills/lrh-session-id-claude/SKILL.md no longer calls /lrh-session-id a future dispatcher, and every rendered copy matches the source"
  - "docs/conversations/claude_export.md no longer says the skill verifies with --format json"
  - "The CLI examples in the Claude, Antigravity and Codex export guides set or explain $PRIVATE_DIR before using it"
  - "docs/how-to/use-lrh-with-agent-assistants.md names the manual-only skills that match the disable-model-invocation markers in src/lrh/skills/, or describes them without a stale list"
  - "project/design/proposals/README.md has no proposed/ link to a proposal that lives under adopted/"
  - "lrh validate reports 0 errors and scripts/format --check --diff, scripts/lint and scripts/test pass"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - "src/lrh/skills/lrh-session-id-claude/SKILL.md and its rendered copies"
  - "docs/conversations/claude_export.md"
  - "docs/conversations/antigravity_export.md"
  - "docs/conversations/codex_export.md"
  - "docs/how-to/use-lrh-with-agent-assistants.md"
  - "project/design/proposals/README.md"
---

## Summary

Fix five small wording and link errors found by the PR #883 reviews and left on
main after WS-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES closed.

## Problem / Context

The PR #883 reviews recorded these as non-blocking follow-ups. One is in the
diff-mode self-review record `2026_12_03_19_17_41_WI_EXPORT_SESSION_ID_DOCS_SELFREVIEW`.
The rest are in the PR-mode self-review record
`2026_12_03_20_56_42_WI_EXPORT_SESSION_ID_DOCS_SELFREVIEW`. The parent
workstream is now resolved, so nothing else tracks them. Each was re-checked on
origin/main at `06eb5a6f`:

1. `src/lrh/skills/lrh-session-id-claude/SKILL.md:47` says "A future
   `/lrh-session-id` dispatcher", but that dispatcher has shipped.
2. `docs/conversations/claude_export.md:85` says the skill verifies with
   `inspect-export ... --format json`, but `lrh-export-claude` passes no
   `--format`.
3. `$PRIVATE_DIR` is used without being set or explained in the CLI examples
   of `claude_export.md` (line 121), `antigravity_export.md` (line 118) and
   `codex_export.md` (lines 149-161).
4. `docs/how-to/use-lrh-with-agent-assistants.md` lines 241 and 295 say only
   `lrh-codex-session` is manual-only. Three skills currently set
   `disable-model-invocation: true` in their YAML frontmatter:
   `lrh-antigravity-export`, `lrh-codex-export` and `lrh-codex-session`.
   (`lrh-create-skill` mentions the flag only in its body text.)
5. `project/design/proposals/README.md` line 88 links to
   `proposed/lrh-antigravity-conversation-exporter/` and line 139 links to
   `proposed/lrh-skills-target-aware-install/`. Both proposals are now under
   `adopted/`. The README also has no entry for the adopted
   `lrh-claude-conversation-exporter` proposal.

### Duplication search
- In-repo: No existing fix; all five are still present on origin/main.
- Sibling repos: None identified.
- External libraries: Not applicable.
- Recommendation: Proceed.

### Demand search
- Work items: None found. WI-CLOSEOUT-EXPORT-SCOPE and
  WI-CODEX-EXPORT-RESCUE-CANONICAL-DEST touch export topics but none of these
  files or lines.
- Proposals: None found.
- Backlog: No matching entries.
- Recommendation: No action.

## Scope

- Correct the five stale statements and links listed above.
- Re-render the installed copies of `lrh-session-id-claude`.

## Required Changes

1. `src/lrh/skills/lrh-session-id-claude/SKILL.md`: describe `/lrh-session-id`
   as the shipped dispatcher. Then re-render with
   `lrh skills install --local --target all --source current-repo --force` and
   `lrh skills export --target claude-plugin --source current-repo --out .`.
2. `docs/conversations/claude_export.md`: drop `--format json` from the
   skill-verification example (line 85).
3. The three export guides: set `PRIVATE_DIR` in each CLI example (a private
   directory outside the Git worktree, created with `umask 077`), or add one
   sentence explaining it. Use the same wording in all three.
4. `docs/how-to/use-lrh-with-agent-assistants.md`: correct the manual-only list
   at lines 241 and 295 from the `disable-model-invocation: true` markers in
   each skill's YAML frontmatter under `src/lrh/skills/` (not a plain text
   grep, which also matches body text), or describe manual-only skills without a hard-coded list.
5. `project/design/proposals/README.md`: repoint the two links to `adopted/`,
   and add an entry for the adopted Claude conversation exporter proposal.

## Non-Goals

- Do not change any skill's behavior or any CLI; these are wording and link
  fixes only.
- Do not rewrite adopted or resolved documents (proposals, resolved work items,
  execution records).
- Do not overlap with WI-SKILLS-TUTORIAL.

## Acceptance Criteria

- `lrh-session-id-claude` no longer calls `/lrh-session-id` future, and every
  rendered copy matches the source.
- `claude_export.md` no longer claims the skill verifies with `--format json`.
- Every export guide that uses `$PRIVATE_DIR` sets or explains it.
- The manual-only list in `use-lrh-with-agent-assistants.md` matches the source
  markers, or is no longer a hard-coded list.
- `proposals/README.md` has no `proposed/` link to an adopted proposal.
- `lrh validate` reports 0 errors, and format, lint and tests pass.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `git grep -n "future .*lrh-session-id.* dispatcher" -- src .claude .agents .gemini plugins` (expect no output)
- `git grep -n "proposed/lrh-antigravity-conversation-exporter" -- project/design/proposals/README.md` (expect no output)
- `git grep -n "proposed/lrh-skills-target-aware-install" -- project/design/proposals/README.md` (expect no output)

## Risk Notes

- The manual-only list can go stale again. Describing manual-only skills
  without a list avoids that.
- If a rendered skill copy is missed, the skills mirror tests fail. Re-render
  rather than hand-editing the copies.

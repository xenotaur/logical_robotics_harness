---
id: WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS
title: 'Keep argument substitution from rewriting shell snippets in SKILL.md files'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Merged in PR #1019: snippets use $(0), $(2) and ${1}, with a test that fails on $<digit> in a source SKILL.md'
priority: medium
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - change_snippet_behavior
acceptance:
  - 'No SKILL.md under src/lrh/skills/ contains a dollar sign followed by a digit, escaped or not'
  - 'A test fails if one is added'
  - 'The lrh-execute blocked and status checks give the same results as before'
  - 'The generated skill copies match the source'
required_evidence:
  - test_output
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-execute/SKILL.md
  - src/lrh/skills/lrh-session-id-antigravity/SKILL.md
  - tests/packaging_tests/
---

# WI-SKILLS-ARGUMENT-SUBSTITUTION-SAFE-SNIPPETS: Keep argument substitution from rewriting shell snippets in SKILL.md files

## Summary

Claude Code replaces `$0`, `$1` and so on in a skill body with the skill's
arguments, including inside code blocks. Write LRH's snippets so there is
nothing to replace.

## Problem / Context

- `src/lrh/skills/lrh-execute/SKILL.md` lines 190 and 192 use awk's `$0`. With
  a work item ID as the argument, `$0` becomes a subtraction of undefined awk
  variables. The code still runs, returns no frontmatter, and the check reports
  `verdict=unknown`, so `/lrh-execute` would stop on an unblocked item unless
  the agent notices the rewrite. The rewrite was seen while running
  `/lrh-execute`.
- Lines 163 and 272 of the same file use `$2`, and
  `src/lrh/skills/lrh-session-id-antigravity/SKILL.md` line 95 uses `"$1"`.
  These are replaced only when enough arguments are passed.
- The existing blocked-check test runs the snippet from the file, so it cannot
  see this.
- The substitution rule is documented at https://code.claude.com/docs/en/skills.
  Indexing starts at zero, an unmatched number is left unchanged, and `\$` is
  the escape. Other agent backends read the same source and may keep the
  backslash, so prefer spellings that need no escape.
- Duplication search: no existing work item or open PR uses this ID.
- Demand search: nothing found in the backlog.

## Scope

`SKILL.md` bodies under `src/lrh/skills/`, their generated copies and one test.

## Required Changes

- Use `$(0)` and `$(2)` in awk, and `${1}` in shell.
- Add a test that scans every source `SKILL.md` for `$` followed by a digit.
- Regenerate the four committed skill copies as `CONTRIBUTING.md` describes: the
  three installer targets and the Claude plugin copy under `plugins/lrh/`.

## Non-Goals

- Changing what any snippet does.
- Changing supporting reference files; the docs do not say substitution applies
  to them.
- Changing the skill installer.

## Acceptance Criteria

- No source `SKILL.md` contains `$` followed by a digit, escaped or not.
- A test fails if one is added.
- The `lrh-execute` blocked and status checks give the same results as before.
- The generated skill copies match the source.

## Validation

- `scripts/test`
- `scripts/format --check`
- `scripts/lint`
- `lrh validate`

## Risk Notes

How the Codex and Antigravity backends load skill bodies is unchecked. The
proposed spellings are plain awk and shell, so they do not depend on it.

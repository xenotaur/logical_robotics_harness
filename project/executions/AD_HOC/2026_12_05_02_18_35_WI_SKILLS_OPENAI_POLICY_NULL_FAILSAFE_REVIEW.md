---
execution_id: 2026_12_05_02_18_35_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW)[2026-10-28T08:05:26+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_12_00_41_34_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/830
commit: 7220118c4b3377d7f04bf85ec3b3c3c7c64d4873
created_at: 2026-12-05T02:18:35+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/830
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Review-response round 1 for PR #830, run inline from `/lrh-land` Step 4. The
human confirmed the fix at the Step 4 gate ("Yes, apply the fix"). In the same
reply they asked to bring the branch up to date with main, resolve the
`project/design/backlog.md` conflict, push, and re-run CI.

The prompt ID was minted on 2026-10-28. The fix was applied on 2026-12-05,
after a pause of several weeks.

# Result

**Branch update.**

- Merged `origin/main` (`de9c6b50`, 348 commits ahead) into the PR branch in
  `fbdfa18b`. The user asked for a rebase. A merge was used instead because
  force-pushes, which a rebase of a pushed branch requires, are blocked in this
  environment. The merge resolves the same conflict without rewriting the
  reviewed history.
- The conflict was two entries appended at the end of
  `project/design/backlog.md`. Both are kept: main's "Open questions: how
  claude.ai account plugins reach Claude Code cloud sessions" first, then this
  PR's "ChatGPT export: `## When to use` placement edge cases".

**Fixed in `04fb5dda`:**

1. **Copilot (low severity):** the backlog rationale overstated the title
   format.
   - Verified on main: 26 canonical skills opened with `# <name> Skill`, but
     `lrh-codex-session` opens with `# lrh-codex-session (deprecated)`.
   - Reworded to the real invariant. Every canonical skill's body opens with
     an ATX H1 as its first non-blank line; all 32 skills on the merged tree
     do.
2. **Drift found while re-verifying the same sentence:** the "only three"
   section-path count is four on current main, because `lrh-export-antigravity`
   was added.
   - Replaced with "only a few … (four as of 2026-12-04)".
   - Verified by a real `lrh skills export --target chatgpt` on the merged
     tree. The `when_to_use_section` notice appears on `lrh-config-gates`,
     `lrh-export-antigravity`, `lrh-export-claude` and `lrh-work-remains`.

**Re-checked prior art for the WI after the pause.**

- The null-`policy` gap is still present on main (`exporter.py:729`,
  `installer.py:1117`), and there is no duplicate WI or backlog entry.
- Main added `lrh skills export --target claude-plugin`
  (`WI-SKILLS-CLAUDE-PLUGIN-EXPORT`). It includes every skill, copies
  `SKILL.md` byte for byte, and excludes `agents/`. The gap therefore still
  affects only `--target chatgpt` and the Codex `check`.

Publication: pushed directly to `xenotaur/feat/wi-skills-openai-policy-null-failsafe`.

# Validation

All checks ran on the merged tree with the fix applied.

- `scripts/version tools`: ruff 0.15.12, black 26.3.1 (LRH conda env).
- `scripts/format --check --diff`: clean.
- `scripts/lint`: exit 0.
- `scripts/test`: 2483 tests, OK.
- `lrh validate`: 0 errors. One warning comes from main
  (`WI-LRH-DURABLE-MANUAL-RUN-STATE`, owner not in contributors), not from
  this PR.
- `lrh work-items readiness WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE`: ready.

# Follow-up

- The WI's own text now predates main's `claude-plugin` target. "Fails
  `lrh skills export` validation" could be read to include that target, and
  its "five canonical skills" count is dated 2026-10-11. Raised with the human
  rather than changed here.
- Next: confirm-fixes (`/lrh-land` Step 5) against the new HEAD.

---
execution_id: 2026_12_21_05_54_49_BRANCH_PROTECTION_PROBE_AND_GUIDE
prompt_id: PROMPT(WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE:BRANCH_PROTECTION_PROBE_AND_GUIDE)[2026-12-20T23:42:27+00:00]
work_item: WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/989
commit: 0fcfe49ef8782fe0e3f79977a6e56fff15e6cc75
created_at: 2026-12-21T05:54:49+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE.md
session_transcript: claude-app:ea575c0f-4b51-4e2b-9216-499cfdb514bf
---

# Summary

Implements `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE` (run through `/lrh-execute`): a how-to,
`docs/how-to/project-setup/branch-protection.md`, on the branch protection recommended for
repositories that use the LRH skills, linked from `docs/how-to/project-setup/README.md`. Docs
only: no skill text and no repository settings change.

# Result

- The page explains how `/lrh-land` and `/lrh-closeout` choose the direct-push or closeout-PR
  route from the base branch's rules, as shipped by `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` (PR #965),
  and why a bypass permission does not make a direct push appropriate.
- It covers a recommended ruleset (zero required approvals for a solo maintainer, required
  status checks, strict versus loose), three required-check pitfalls, and the auto-merge opt-in
  (repository setting, then per pull request; the skills enable neither).
- It says plainly that most client repos are unprotected, that the skills work there, and that
  protection is a recommendation.
- External claims were read from GitHub's rendered documentation on 2026-12-21 and are cited on
  the page: plan availability for rulesets, protected branches and auto-merge; the pull-request
  rule with zero approvals; required status checks; `gh pr merge --auto`.
- **Acceptance criterion 3 is only partly met.** GitHub's pages do not describe the
  required-check renaming gotcha, so the page labels it as the writer's inference and tells the
  reader to confirm on a test PR; it is disclosed, not cited.
- Prior-art check: present in the work item; my own search found no existing user-facing
  branch-protection page.
- Diff-mode self-review: see the `_SELFREVIEW` record (one claim rejected after re-reading the
  pages, three wording fixes applied before the first push).
- After landing was approved, two additions were made in one fix commit, from a duplicate PR
  (#990, closed unmerged by the session that opened it) and checked here first: the
  harness-refusal row of the shipped closeout procedure (Step F) was already in the repo; the
  "For pull requests only" bypass option was read on GitHub's rendered "Creating rulesets"
  page before it was written, and that page is now in the Sources list.
- Not tested: the closeout-PR route against a real protected repository.

# Validation

- `scripts/version tools`: ran; pyright is not installed (not needed by this change).
- `scripts/format --check --diff`: exit 0 (re-run after the review fixes).
- `scripts/lint`: exit 0 (re-run after the review fixes).
- `scripts/test --log`: Ran 3127 tests, OK (run before the three wording fixes to the one
  Markdown file).
- `lrh validate --project-dir project`: 0 errors, 1 unrelated warning (OWNER_NOT_IN_CONTRIBUTORS
  on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- The page's claims about this repository were checked: `gh api repos/xenotaur/logical_robotics_harness/rules/branches/main` returns `copilot_code_review,deletion,non_fast_forward,copilot_code_review`; `branches/main` reports `protection.enabled` false; the five check names exist in `.github/workflows/`.

# Follow-up

- `lrh-config-gates` and `lrh-config-skills` still describe the older `tmp-<slug>` push flow
  (carried from PR #965).
- Re-grant skip consent with `/lrh-config-gates` if wanted (invalid after the last re-stamp).

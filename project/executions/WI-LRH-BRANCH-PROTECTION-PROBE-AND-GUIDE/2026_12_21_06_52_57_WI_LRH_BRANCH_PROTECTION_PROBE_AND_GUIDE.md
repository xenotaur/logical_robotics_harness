---
execution_id: 2026_12_21_06_52_57_WI_LRH_BRANCH_PROTECTION_PROBE_AND_GUIDE
prompt_id: PROMPT(WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE:WI_LRH_BRANCH_PROTECTION_PROBE_AND_GUIDE)[2026-12-21T05:53:41+00:00]
work_item: WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/990
commit:
created_at: 2026-12-21T06:52:57+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE.md
session_transcript: pending
---

# Summary

Implemented `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE` through `/lrh-execute`: a
how-to on branch protection for repositories that use the LRH skills, and what
`/lrh-closeout` and `/lrh-land` do on a protected versus an unprotected base
branch.

# Result

Added `docs/how-to/project-setup/branch-protection.md` and one line in
`docs/how-to/project-setup/README.md`; opened PR #990. The page describes the
closeout routes as shipped by `WI-LRH-CLOSEOUT-PRIVATE-WORKTREE` (#965), read
from `src/lrh/skills/lrh-closeout/references/closeout-private-worktree.md`
(Steps E to G) and `src/lrh/skills/lrh-land/SKILL.md` Step 7, and checks the
shipped `lrh vcs merge --help` for the "no auto-merge option" statement. The
"this repository" section was read from the GitHub API on 2026-12-21.

External GitHub claims were read from GitHub's own documentation by
fetch-only subagents on 2026-12-21 and cited in the page's Sources section.
Several points could not be verified and are marked on the page instead of
stated: which plans can use repository rulesets on public versus private
repositories (a second fetch of the creating-rulesets and plans pages did not
settle it), whether a ruleset approval count may be zero, what happens when a
required check is renamed (given as an inference), and what auto-merge does on a
branch with no required checks or reviews.

The work item asked the page to say that "most" client repositories are
unprotected. I could show only this repository, so the page says "many are not
protected; do not assume yours is" and does not claim "most".

# Validation

- `scripts/format --check --diff`, `scripts/lint`, `scripts/test`: clean.
- `lrh validate`: 0 errors, 1 warning (`OWNER_NOT_IN_CONTRIBUTORS` on the
  already-merged `WI-LRH-DURABLE-MANUAL-RUN-STATE`, not part of this change).
- Pre-push review: see the `_SELFREVIEW` record.
- Run from a worktree whose editable `lrh` install points at another checkout,
  so `lrh` and the test scripts ran with `PYTHONPATH=src`.

# Follow-up

- `session_transcript` is `pending` until closeout resolves it.
- Re-check the cited GitHub pages if the page is edited later; they carry no
  last-updated date.

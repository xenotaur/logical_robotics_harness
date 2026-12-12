---
execution_id: 2026_12_11_05_50_33_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_CONFIRM_SELFREVIEW)[2026-12-11T05:50:33+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_10_12_00_41_34_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/830
commit: 7220118c4b3377d7f04bf85ec3b3c3c7c64d4873
created_at: 2026-12-11T05:50:33+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/830
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

PR-mode `/lrh-self-review` for PR #830 at HEAD `00ec4145`, the `_CONFIRM`
commit. It is the `/lrh-confirm-fixes` Step 8 **substitute review signal**:
- no bot reviewed the commits after the PR-open round;
- the round-2 WI refresh (`bc815fcf`) had never been reviewed.

No hosted review bot was retriggered. A cold `general-purpose` subagent did
the review.

# Result

Verdict: **safe to merge as-is**, no P1 or P2.

The reviewer extracted origin/main `1876cf61` and verified every factual claim
in the WI and the backlog entry:
- all six named functions and their behavior;
- exactly six openai.yaml-only manual-only skills;
- 23/9 export counts from a real run;
- the leak, in all three null forms;
- the plugin target ignoring `agents/openai.yaml`;
- the Codex `check` gap;
- the doc sections the WI points to;
- the backlog entry's first-line H1, LF and section-path claims, plus all
  four edge cases by direct calls.

`lrh validate` and readiness both pass.

P3 findings:

1. The PR body says `lrh validate` gives "0 errors, 0 warnings". HEAD shows
   1 warning, which is pre-existing on main.
2. The WI's prior-art paragraph says `WI-EXPORT-SKILL-FAMILY-RENAME` "may
   reduce" an old `openai.yaml` to a stub. That WI is resolved (PR #865), and
   the `lrh-codex-export` stub kept `allow_implicit_invocation: false`.
3. The Validation command `lrh skills check --target codex --source
   current-repo --local` already exits non-zero on canonical skills, because
   of `argument-hint` `unsupported_metadata` issues. An implementer could
   misread the exit code as a regression.
4. Acceptance criterion 2 doesn't name `--target codex`, although
   `_compatibility_issues` only reports for codex.
5. Observation: for a skill with `disable-model-invocation: true`, a blank
   `allow_implicit_invocation:` renders as `null` in the Codex install,
   because `setdefault` keeps an existing `None`. The WI's "fail-safe
   direction" sentence about `_render_openai_yaml` holds only for a null
   `policy`.

The invoking session re-verified each finding directly:
- `check --target codex` exits 1, with 31 `argument-hint` lines;
- `_render_openai_yaml` of a blank `allow_implicit_invocation:` gives
  `allow_implicit_invocation: null`;
- the PR body line;
- the WI line and the rename WI's resolved status.

Disposition, under the P3 policy agreed at the `/lrh-land` Step 2 chain gate
(one verified fix round, then a cold delta review of that fix, then defer the
rest): all five are small text fixes in the WI and the PR body, so all are
fixed in review-response round 3. No thread routing applies.

# Validation

At review time, CI on `00ec4145` showed lint, smoke and workflow checks
passing, with tests and coverage pending. The bounded CI poll was running.

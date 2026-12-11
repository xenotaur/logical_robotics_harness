---
execution_id: 2026_12_11_05_45_08_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW
prompt_id: PROMPT(AD_HOC:WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW)[2026-12-11T05:40:09+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_05_02_18_35_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_REVIEW
pr: https://github.com/xenotaur/logical_robotics_harness/pull/830
commit: 7220118c4b3377d7f04bf85ec3b3c3c7c64d4873
created_at: 2026-12-11T05:45:08+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/830
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Review-response round 2 for PR #830, run inline from `/lrh-land` Step 4. Round
1 (`2026_12_05_02_18_35_..._REVIEW`) flagged that the work item's own text had
drifted behind main. The human chose to fix both points in this PR ("Let's fix
both as you suggest").

The slug check matched round 1's `in_progress` record. That record was
authored earlier in this same land run, so the same-land-run carve-out
applies and `rerun_of` links to it.

# Result

Fixed in `bc815fcf`, in
`project/work_items/proposed/WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE.md`:

1. **Target scope.**
   - Every "fails `lrh skills export` validation" now says
     `--target chatgpt`.
   - A new "Only `--target chatgpt` is affected" paragraph explains the
     newer `--target claude-plugin`:
     - it bundles every skill and excludes `agents/`;
     - its `_prepare_plugin_skill` calls only `_claude_manual_only`, never
       `_codex_manual_only`, as verified in origin/main's `exporter.py`;
     - `docs/reference/cli/skills.md` states that it does not read the Codex
       policy.
   - Required Changes:
     - leave `_prepare_plugin_skill` unchanged;
     - add a test that a null `policy` does not fail the plugin target.
   - Non-Goals, Acceptance and Validation now cover the plugin output staying
     unchanged, including an `lrh skills export --target claude-plugin` run.
2. **Refreshed facts**, measured on origin/main `1876cf61` (2026-12-11):
   - **openai.yaml-only manual-only skills:** six — `lrh-land`, `lrh-execute`,
     `lrh-confirm-fixes`, `lrh-self-review`, `lrh-export`, `lrh-export-codex`.
     The 2026-10-11 list is kept as history; `lrh-codex-export` is now a
     deprecated stub that also carries `disable-model-invocation: true`.
   - **Leak re-reproduced on current main code:** a bare `policy:` makes the
     default chatgpt export bundle `lrh-land` and `lrh-export`.
   - **Canonical chatgpt export:** 23 exported and 9 manual-only skipped
     (20/6 on 2026-10-11). The risk note keeps both figures.
   - The Required Change 4 doc pointer now names the ChatGPT
     (`--target chatgpt`) validation list, which is where it lives on main.

The PR description was also edited (`gh pr edit`) to match the refreshed
facts and the chatgpt-only scope.

Publication: pushed directly to `xenotaur/feat/wi-skills-openai-policy-null-failsafe`.

# Validation

- `scripts/format --check --diff`: clean.
- `scripts/lint`: exit 0.
- `scripts/test`: 2483 tests, OK.
- `lrh validate`: 0 errors. The 1 warning is pre-existing on main
  (`WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh work-items readiness WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE`: ready.

# Follow-up

- Confirm-fixes (`/lrh-land` Step 5) against the new HEAD.

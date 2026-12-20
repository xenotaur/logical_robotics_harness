---
execution_id: 2026_12_15_19_52_22_CLOSEOUT_SLUG_MATCH_WORDING_NITS
prompt_id: PROMPT(AD_HOC:CLOSEOUT_SLUG_MATCH_WORDING_NITS)[2026-12-15T19:51:19+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/937
commit: 832783c9adbb2a6444319960d05121f0de0d58d4
created_at: 2026-12-15T19:52:22+00:00
agent: claude_app
instruction_source: 'Ad-hoc user request ("Fix them here") for the three nits in project/executions/AD_HOC/2026_12_15_06_50_20_WI_LRH_CLOSEOUT_SLUG_MATCH_GAPS_PR_SELFREVIEW.md'
session_transcript: claude-app:9b124995-6973-4902-a226-087b7086037c
---

# Summary

Ad hoc wording fix for the three nits that PR #926's PR-mode self-review
recorded after `WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS` landed. It changes no
behavior.

# Result

PR #937, commit `dc83ddb2`:

- **`src/lrh/skills/lrh-closeout/SKILL.md` Step 5, "Same result" bullet:**
  `--rerun-of` on exit `0` is now the match the tool names in its
  "Non-blocking: most recent match (...)" line, replacing the ambiguous
  "its execution_id". This matches Step 2.
- **`references/closeout-workflow.md` "Prior run under the slug" row:**
  the remote `pr:` rules moved out of the exit-`1` clause, so the row
  applies them on either exit code, consistent with the Commands list.
- **`project/work_items/resolved/WI-LRH-CLOSEOUT-SLUG-MATCH-GAPS.md`
  acceptance item 2:** now reads "never treated as other work before the
  user says it is not this PR's", matching the shipped skill. Status and
  resolution are unchanged.
- **Copies:** `.claude`, `.agents`, `.gemini` and `plugins` were
  regenerated with `lrh skills install` and the `claude-plugin` export.

# Validation

- `scripts/lint`: exit 0.
- `scripts/format --check --diff`: 338 files unchanged.
- `lrh validate`: 0 errors, plus 1 old warning on another work item.
- **Copies:** `diff -r` against `.claude` and `plugins` is identical;
  `diff -r -x SKILL.md` against `.agents` and `.gemini` is identical.
- **Gate regions:** the diff hunks (`SKILL.md:644`,
  `closeout-workflow.md:151`) are outside both GATE-DEFINITION regions.
- `scripts/test`: run locally in the background; CI also runs it.

# Follow-up

- None.

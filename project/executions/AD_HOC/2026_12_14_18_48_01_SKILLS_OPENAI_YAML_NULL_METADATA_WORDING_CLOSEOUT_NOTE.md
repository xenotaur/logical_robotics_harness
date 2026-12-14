---
execution_id: 2026_12_14_18_48_01_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CLOSEOUT_NOTE)[2026-12-14T18:48:01+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_05_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING
pr: https://github.com/xenotaur/logical_robotics_harness/pull/920
commit: f79d2f1ae73a64b2604c860851c548856ee7509b
created_at: 2026-12-14T18:48:01+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/920
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

Closeout note for PR #920 (doc-only fix of the P3 deferred from PR #904's
delta review), landed via `/lrh-land`. Merge commit `f79d2f1a`.

# Result

CHAIN-NOTE: `cycles=1; stops=0; gates=[chain (skip_if_opted_in, displayed), merge+closeout]; friction=none; self_review_rounds=1; note="First run in this session where skip_if_opted_in applied: consent hash valid, no special condition, maintainer typed /lrh-land PR 920. Copilot (551158ab) and Codex (e9a6bb16) found nothing; 0 review threads. No automatic review covered the _CONFIRM head 5580c507, so a PR-mode substitute review ran: safe to merge, 1 P3 about the primary record's own Validation line (corrected below, non-blocking under the stored stop-work condition)."`

Landed with this closeout:
- `2026_12_14_01_19_05_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING` (primary)
- `2026_12_14_18_29_48_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CONFIRM`
- `2026_12_14_18_37_25_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CONFIRM_SELFREVIEW`
  (first committed here, so the merge stayed locked on the reviewed head)

No linked work item, workstream, or proposal (ad-hoc fix).

**Correction to the primary record's Validation section:** its line "Doc
tests (`tests/*doc*_test.py`): OK" is wrong. No `tests/*doc*_test.py` files
exist; the command run, `python -m unittest discover -s tests -p
"*doc*_test.py"`, matched 9 unrelated nested tests (for example
`project_doctor_test.py`) and reported OK. No doc test exercised this change;
its evidence is the seven-shape probe and CI (5/5).

# Validation

- PR CI on the merged head `5580c507`: 5/5 passed.
- `lrh validate` after closeout edits, before commit: 0 errors, 1 pre-existing
  warning (`OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE`).

# Follow-up

- Still open, outside this PR: `lrh skills check --target codex` is silent on
  a falsy non-mapping `agents/openai.yaml` top level (`[]`, `false`, `0`),
  which `--target chatgpt` export rejects. Fixing it changes
  `CodexSkillRenderer._load_openai_yaml`, which install also uses, so it
  needs its own work item.
- Remote branch `xenotaur/docs/skills-openai-yaml-null-metadata-wording` is
  left for the maintainer to delete.

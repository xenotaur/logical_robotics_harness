---
execution_id: 2026_12_14_18_37_25_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CONFIRM_SELFREVIEW)[2026-12-14T18:37:24+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_01_19_05_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING
pr: https://github.com/xenotaur/logical_robotics_harness/pull/920
commit: f79d2f1ae73a64b2604c860851c548856ee7509b
created_at: 2026-12-14T18:37:25+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/920
session_transcript: claude-app:9a96d262-76e5-4e8e-92e0-0e30d7776fbf
---

# Summary

PR-mode `/lrh-self-review` of PR #920 at head `5580c507` (the `_CONFIRM`
commit), dispatched by `/lrh-confirm-fixes` Step 8 as the substitute review
signal: no automatic review covers `5580c507` (Copilot's covers `551158ab`,
Codex's covers `e9a6bb16`), and hosted review bots are not retriggered. This
record is first committed in the closeout commit so the merge stays
SHA-locked to the reviewed head.

# Result

Verdict: safe to merge as-is; no P1 or P2. The reviewer read
`CodexSkillRenderer._load_openai_yaml` and `_codex_manual_only`, and probed 12
`openai.yaml` shapes through `inspect_skills` (Codex) and `export_skills`
(ChatGPT): empty, `null`, `~`, comments-only, whitespace-only, `---`, and a
mapping give no check issue and export; `[]`, `false`, `0`, `""`, `0.0` give
no check issue and fail export. The changed doc text matches; the nearby
"falsy values above" sentence still holds; `git merge-tree` against
origin/main is clean.

Findings:

1. **P3** — the primary record
   (`2026_12_14_01_19_05_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING`) says
   "Doc tests (`tests/*doc*_test.py`): OK", but no such files exist; the
   command run (`unittest discover -s tests -p "*doc*_test.py"`) matched 9
   unrelated nested tests (for example `project_doctor_test.py`).
   **Re-verified directly**: `ls tests/*doc*_test.py` finds nothing, and the
   discover command reports "Ran 9 tests ... OK". Routed to the closeout note
   as a correction (the primary record's body stays immutable); non-blocking
   under the stored stop-work condition.
2. Optional nit (not a defect): "empty" in the doc could also name
   whitespace-only and bare `---` files, which behave the same. Not acted on.

# Validation

- Top finding re-verified by the invoking session (above).
- CI at `5580c507`: 5/5 passed (SHA-locked bounded poll: "CI green").
- PR at `5580c507`: MERGEABLE / CLEAN, 0 review threads.

# Follow-up

Correction for finding 1 is recorded in the PR #920 closeout note.

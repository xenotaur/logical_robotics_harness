---
execution_id: 2026_12_22_20_57_33_WI_SKILLS_CHATGPT_RELEASE_BUNDLES
prompt_id: PROMPT(AD_HOC:WI_SKILLS_CHATGPT_RELEASE_BUNDLES)[2026-11-14T01:42:51+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1003
commit:
created_at: 2026-12-22T20:57:33+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-SKILLS-CHATGPT-RELEASE-BUNDLES.md
session_transcript: pending
---

# Summary

`/lrh-work-item` run that created the planning work item
`WI-SKILLS-CHATGPT-RELEASE-BUNDLES`. The human asked whether ChatGPT bundles
are saved anywhere, and whether publishing them could be part of the release,
then chose "File a work item". This record covers creating the work item, not
implementing it.

# Result

- Created `project/work_items/proposed/WI-SKILLS-CHATGPT-RELEASE-BUNDLES.md`,
  opened as PR #1003.
- The human saw a summary of the draft, with a path to the full text, on
  2026-11-13 and confirmed it with "Write it" on 2026-12-22. The scratchpad
  copy had been cleaned up by then, so the file was recreated from the same
  text in the session.
- Three small changes from the confirmed draft, made after rechecking `main`:
  - Validation uses `scripts/check-workflows` instead of `actionlint`, which
    `scripts/README.md` says is intentionally deferred here. The last
    acceptance criterion names it too.
  - One risk note was added: nothing in CI runs the new release job before
    a real tag.
  - The duplication verdict now says no workflow *or script* uses
    `gh release`.
- Prior art: no duplicate found. `PROP-TAG-PUSH-PYPI-PUBLISHING` §12 lists
  attaching release artifacts to GitHub Releases as an open choice; the work
  item settles it for ChatGPT bundles only.

# Validation

- `lrh validate`: 0 errors, 1 warning. The warning is about an unrelated
  resolved item, `WI-LRH-DURABLE-MANUAL-RUN-STATE`.
- `lrh work-items readiness WI-SKILLS-CHATGPT-RELEASE-BUNDLES`:
  `prompt_ready: yes`, no warnings.
- Rechecked against `main` on 2026-12-22: 0 GitHub Releases, latest tag
  `v0.2.4`, no `contents: write` in any workflow, `release.yml` unchanged
  since the draft.
- `lrh skills export --target chatgpt --source current-repo` ran cleanly:
  25 ZIPs, 344 KB.

# Follow-up

- Land PR #1003 before executing the work item; `/lrh-execute` checks that
  it is on `main`.
- Two open questions remain in the work item: rehearsing the release job in
  `testpypi-rehearsal.yml`, and whether the release carries notes.
- Replace `session_transcript: pending` at closeout.

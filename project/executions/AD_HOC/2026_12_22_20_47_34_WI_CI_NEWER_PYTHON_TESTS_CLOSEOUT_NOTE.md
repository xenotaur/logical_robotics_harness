---
execution_id: 2026_12_22_20_47_34_WI_CI_NEWER_PYTHON_TESTS_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:WI_CI_NEWER_PYTHON_TESTS_CLOSEOUT_NOTE)[2026-12-22T20:47:34+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_19_21_58_54_WI_CI_NEWER_PYTHON_TESTS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/979
commit: 35992c6f95056885db6f94245722192e55ddf004
created_at: 2026-12-22T20:47:34+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/979
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

Closeout note for PR 979, which filed `WI-CI-NEWER-PYTHON-TESTS`: run the test
suite on Python 3.14 in CI and fix the failures there.

# Result

Merged as `35992c6f95056885db6f94245722192e55ddf004`, locked to the reviewed
head `f59c7115c5573996a12cd4c367228bcfd22f7193`. Three execution records
landed. The work item stays `proposed`, because the PR only files it.

CHAIN-NOTE: cycles=1; stops=0; gates=[chain, fix-or-merge, merge-and-closeout]; friction=none; note="The first substitute review found that the item treated a real Python 3.14 crash in lrh steward snapshot validate as a test-only problem. The owner chose to fix the item before merging. The second review found nothing blocking."

# Validation

- All 5 CI checks passed on the merged head, and there were no review threads.
- `lrh validate`: 0 errors. The 1 warning is already on `main`.

# Follow-up

For whoever implements `WI-CI-NEWER-PYTHON-TESTS`:

- **Depth limit:** keep the `load_snapshot` limit well below what `repr()` can
  handle. On macOS with Python 3.14.6, `repr()` was safe at every sampled depth
  up to 60,000 and crashed at 80,000. A few hundred levels is enough.
- **Wording:** the Scope section lists the snapshot crash as one of the two
  test failures. It is a separate problem behind one of them.

Not filed as a work item:

- `lrh steward threads validate` can hit an uncaught `RecursionError` through a
  long chain of YAML aliases used as a thread `id`. It also happens on Python
  3.11 and needs a contrived file.

---
execution_id: 2026_12_22_19_29_41_WI_CI_NEWER_PYTHON_TESTS_CONFIRM_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_CI_NEWER_PYTHON_TESTS_CONFIRM_SELFREVIEW)[2026-12-22T19:26:28+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_19_21_58_54_WI_CI_NEWER_PYTHON_TESTS
pr: https://github.com/xenotaur/logical_robotics_harness/pull/979
commit: 35992c6f95056885db6f94245722192e55ddf004
created_at: 2026-12-22T19:29:41+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/979
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---

# Summary

PR-mode `/lrh-self-review` passes for PR 979, run inline from `/lrh-land`
Step 5. The hosted bots normally review only a PR's first push, so a
cold-context subagent reviewed each later head instead.

# Result

## Round 1: head `d2d64df3`, no blocking findings

1. **Non-blocking, fixed in `f59c7115`.** The item treated deep JSON nesting
   as a test-only problem. On Python 3.14, `lrh steward snapshot validate`
   ends in an uncaught `RecursionError` when the nesting sits inside an object
   field. The invoking session reproduced it. The owner chose to fix the item
   before merging.
2. **Non-blocking, fixed in `f59c7115`.** "Newest supported Python" was not
   backed by the package classifiers.
3. **Non-blocking, fixed in `f59c7115`.** The `resolve()` and `is_dir()`
   changes arrived in different Python versions.
4. **Non-blocking, no change.** The `_CONFIRM` record says there are no
   top-level comments to triage. There is one, the Codex summary with no
   findings, which the record reports in its next bullet.

## Round 2: head `f59c7115`, no blocking findings

The subagent confirmed the crash claim on 3.11.16 and 3.14.6, and the version
claims on 3.11 to 3.14. It prototyped the `load_snapshot` depth check, and the
steward test modules passed on both versions with it.

Non-blocking findings, left for whoever implements the item:

1. The risk note warns about a depth limit that is too low, but not one that
   is too high. On macOS with 3.14.6, `repr()` was safe at every sampled depth
   up to 60,000 and crashed at 80,000. A limit of a few hundred is enough.
2. `lrh steward threads validate` can hit a related `RecursionError` through a
   long chain of YAML aliases used as a thread `id`. It also happens on 3.11
   and is outside the item's scope.
3. The Scope section words the snapshot crash as one of the two test failures.
   It is a separate problem behind one of them.

# Validation

- `lrh validate`: 0 errors. The 1 warning is already on `main`.
- `lrh work-items readiness WI-CI-NEWER-PYTHON-TESTS`: ready.

# Follow-up

- See the round 2 findings above.

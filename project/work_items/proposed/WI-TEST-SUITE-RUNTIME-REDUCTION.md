---
id: WI-TEST-SUITE-RUNTIME-REDUCTION
title: 'Profile the LRH test suite and cut its wall-clock runtime'
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design: []
depends_on: []
blocked_by: []
expected_actions:
  - run_tests
  - edit_file
  - write_docs
forbidden_actions:
  - force_push
  - delete_branch
  - 'delete_or_skip_tests_to_save_time'
  - 'weaken_assertions_to_save_time'
acceptance:
  - 'A baseline wall-clock time for scripts/test on main is recorded in the execution record, with the machine, Python version and number of tests run'
  - 'The ten slowest test modules or cases are listed with their durations, and each is labelled with a cause (subprocess spawn, sleep or timeout, real git/gh setup, filesystem fixture, or other)'
  - 'On the same machine, scripts/test wall-clock time drops by at least 30% from the baseline, or the execution record shows with measurements why that target cannot be reached without the forbidden actions'
  - 'The number of tests run is unchanged or higher, and no test is skipped, deleted or weakened to save time'
  - 'CI (.github/workflows/tests.yml) passes, and its test-step duration before and after the change is reported'
required_evidence:
  - test_result
  - manual_review
artifacts_expected:
  - 'tests/ (targeted edits to the slowest tests)'
  - 'scripts/test (only if a runner change is chosen)'
---

## Summary

Measure where the LRH test suite spends its time, fix the biggest offenders,
and cut the wall-clock runtime of `scripts/test` by at least 30% without
dropping, skipping or weakening any test.

## Problem / Context

`scripts/test` runs 144 `*_test.py` modules serially through
`unittest discover` (`scripts/test:59`) and takes about 190 seconds. Every agent
session runs it before opening or landing a PR, so the delay compounds across
sessions. The user asked for the suite to be sped up during the PR #843 session
("we should speed them up"). The PR #843 closeout record lists it under
Follow-up as "discussed but not started"
(`project/executions/AD_HOC/2026_10_27_05_05_30_SCRIPT_TESTS_INTERPRETER_LAYOUT_CLOSEOUT.md`).
Nothing has been measured yet, so the first deliverable is a baseline and a
ranked list of slow tests. Fixes follow from that evidence.

### Duplication search
- In-repo: Related: several open bot PRs (#866, #752, #667, #659, #559, #537) speed up file traversal in `lrh.control.test_guardrails`. That is a lint-time scan, not test runtime, so it does not overlap.
- Sibling repos: None identified
- External libraries: Consider: a parallel runner such as pytest-xdist, only if this work item decides that changing the runner is worth it. Targeted fixes inside the current unittest runner come first.
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: None found
- Backlog: No matching entries
- Recommendation: No action

## Scope

In scope:

- Measure the baseline runtime and per-module and per-test durations.
- Fix the slowest tests: share expensive fixtures (`setUpClass`), avoid
  repeated `git init` and subprocess launches where one would do, replace real
  sleeps and timeouts with injected clocks or shorter bounds, and mock network
  calls.
- Optionally, run tests in parallel behind the existing `scripts/test`
  interface, if measurements show a clear gain and the tests are isolated
  enough to allow it.

Out of scope:

- Replacing the test framework wholesale.
- Changing the CI matrix or the coverage workflow (`coverage.yml`).

## Required Changes

- Record the baseline (`time scripts/test`) and per-test timings in the
  execution record.
- Make targeted edits to the slowest tests, keeping what each test checks
  exactly the same.
- If a runner change is made, keep the `scripts/test` command line and its
  `PYTHON` handling unchanged for callers, and document the change in the
  script's header comment.

## Non-Goals

- Deleting, skipping or loosening tests to save time.
- Adding Docker, uv or pre-commit (excluded by
  `project/design/dev_toolchain_reconciliation.md`).

## Acceptance Criteria

See the frontmatter `acceptance` list. Each criterion can be measured and
checked on its own. The 30% target is a default the implementer may challenge,
with measurements, in the execution record.

## Validation

- `scripts/test`
- `scripts/lint`
- `lrh validate`

## Risk Notes

- Running tests in parallel can expose shared state: temporary directories,
  environment variables such as `PYTHON` (which
  `tests/scripts_tests/desktop_modes_test.py` sets to a fake interpreter), and
  the working directory. Isolate these before turning parallelism on.
- Tests that start subprocesses or real `git` repositories dominate the
  runtime, but they also give real coverage. Speed them up without mocking
  away what they verify.

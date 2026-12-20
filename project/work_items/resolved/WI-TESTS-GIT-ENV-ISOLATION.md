---
id: WI-TESTS-GIT-ENV-ISOLATION
title: 'Keep inherited GIT_* variables out of the git calls tests make'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Merged in PR #971: scripts/test, smoke and coverage and the tests package remove inherited GIT_* variables, with a guardrail test; reproduced first in throwaway clones.'
priority: medium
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
  - edit_file
  - run_tests
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - run_reproduction_against_a_real_repository
acceptance:
  - 'The exposure is reproduced or ruled out per file, using a throwaway clone and a throwaway GIT_DIR target'
  - 'Running scripts/test and scripts/smoke with GIT_DIR pointing at a throwaway repository leaves that repository unchanged'
  - 'A test or guardrail fails when the isolation is removed'
required_evidence:
  - test_output
  - lrh_validate
artifacts_expected:
  - tests/
---

# WI-TESTS-GIT-ENV-ISOLATION: Keep inherited GIT_* variables out of the git calls tests make

## Summary

Tests that run `git` in temporary directories should not be redirected to
another repository by `GIT_DIR` and related variables inherited from the caller.

## Problem / Context

`GIT_DIR` overrides both the working directory and `git -C`. Git sets it for
hooks, so a test run started from a hook could make test commands, including
commits and configuration changes, act on the real repository.

Read on `main` while filing this: 19 files under `tests/` invoke `git`. Some
build an environment from a copy of `os.environ` without removing `GIT_*` (for
example `tests/cli_tests/main_tests/steward_test.py` and
`tests/steward_evidence_test.py`); many pass no environment at all, which
inherits everything. `tests/cli_tests/main_tests/sessions_test.py` already isolates its
newer tests. This is an inference from the code: it has not been reproduced,
and which files actually mutate anything has not been established.

Some of those files are `tests/smoke/*_smoke.py`. `scripts/test` discovers only
`*_test.py`, so they run only through `scripts/smoke`.

Prior art: no work item or backlog entry covers it. PR #949 fixed the same
problem in production code (`_repository_name` in
`src/lrh/prompt_workflow_sessions.py`).

## Scope

- Establish which test files are exposed.
- Remove inherited `GIT_*` variables in one shared place where practical,
  rather than in each call. Check that the shared place takes effect for both
  runners: `unittest discover -s tests` without `-t` does not import
  `tests/__init__.py`.

## Required Changes

- Reproduce first, in a throwaway clone with `GIT_DIR` set to a throwaway
  repository.
- Add the shared isolation and use it in the exposed files.
- Add a test or guardrail that keeps it in place.

## Non-Goals

- Changing how `lrh` itself treats `GIT_*` variables.
- Refactoring test fixtures beyond what isolation needs.

## Acceptance Criteria

- The exposure is reproduced or ruled out per file, using a throwaway clone and
  a throwaway `GIT_DIR` target.
- Running `scripts/test` and `scripts/smoke` with `GIT_DIR` pointing at a
  throwaway repository leaves that repository unchanged.
- A test or guardrail fails when the isolation is removed.

## Validation

- `scripts/test`
- `scripts/smoke`
- `scripts/format --check`
- `scripts/lint`
- `lrh validate`

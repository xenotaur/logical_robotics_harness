---
id: WI-SCRIPTS-PYTHON-INTERPRETER-UNIFY
title: 'Use ${PYTHON:-python3} in scripts/version, scripts/lint and scripts/clean'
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
related_design:
  - project/design/proposals/adopted/dev-toolchain-env-resolution.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - 'implement_taurworks_environment_resolution'
acceptance:
  - 'scripts/version, scripts/clean, and the test_guardrails call in scripts/lint invoke the interpreter as "$PYTHON", with PYTHON="${PYTHON:-python3}" set the same way as scripts/test'
  - 'No bare `python` invocation remains under scripts/ (checked by the grep in Validation)'
  - 'tests/scripts_tests/desktop_modes_test.py still passes, and wherever it injects a fake PYTHON, that fake cannot mask a real failure in these scripts'
  - 'Each changed script works with PYTHON unset on a machine where only python3 is on PATH'
  - 'scripts/test, scripts/lint and lrh validate pass'
required_evidence:
  - test_result
  - manual_review
artifacts_expected:
  - scripts/version
  - scripts/lint
  - scripts/clean
---

## Summary

Make `scripts/version`, `scripts/lint` and `scripts/clean` choose their Python
interpreter the same way `scripts/test` already does
(`PYTHON="${PYTHON:-python3}"`), so all canonical scripts run under the same,
overridable interpreter.

## Problem / Context

Three canonical scripts still call a bare `python`:

- `scripts/version:7` (`python -m lrh.dev.versioning`)
- `scripts/lint:110` (`python -m lrh.control.test_guardrails tests`)
- `scripts/clean:7` (`python -m lrh.dev.clean`)

Meanwhile `scripts/test:8` uses `${PYTHON:-python3}` and, since PR #843, warns
when `$PYTHON` does not come from the active environment. On a machine where
Homebrew comes first on PATH, `python` may be missing or may be a different
interpreter from `python3`, so these scripts can fail or quietly run under
the wrong environment. PR #843 deferred this change on purpose, because the
desktop script tests inject a fake `PYTHON` in every run (see
`project/executions/AD_HOC/2026_10_27_05_05_30_SCRIPT_TESTS_INTERPRETER_LAYOUT_CLOSEOUT.md`,
Follow-up). The adopted `PROP-DEV-TOOLCHAIN-ENV-RESOLUTION`
(`project/design/proposals/adopted/dev-toolchain-env-resolution.md`, section 3)
names bare-interpreter calls as part of the unsolved environment-resolution
problem. This work item is a small, local step toward fixing that. It is not
the Taurworks resolver.

### Duplication search
- In-repo: Related: `scripts/test:8` already uses this pattern. `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` touches the same scripts, but only to check tool versions.
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: Found: WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS — "Native Black/Ruff runtime-version guardrails in canonical scripts" (related; it does not cover this)
- Proposals: Found: PROP-DEV-TOOLCHAIN-ENV-RESOLUTION (adopted; this partly addresses its environment-resolution half)
- Backlog: No matching entries
- Recommendation: No action (link only)

## Scope

In scope:

- Switch the three bare `python` calls to `"$PYTHON"`, setting
  `PYTHON="${PYTHON:-python3}"` in each script, or in the shared
  `scripts/_env.sh` if `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` has added it by
  the time this is implemented.
- Adjust `tests/scripts_tests/desktop_modes_test.py` and other script tests
  only as far as needed to keep them honest about these scripts.

Out of scope:

- Detecting the environment through Taurworks (deferred by the adopted
  proposal).
- Black and Ruff version checks (`WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS`).

## Required Changes

- `scripts/version`, `scripts/clean`: add the `PYTHON` default and call
  `"$PYTHON" -m …`.
- `scripts/lint`: the same change for the `lrh.control.test_guardrails` call.
- Script tests: confirm the fake-`PYTHON` injection in `desktop_modes_test.py`
  does not now cover these scripts in a way that hides real breakage, and
  adjust if it does.

## Non-Goals

- Changing how `scripts/test` picks its interpreter.
- Adding a hard dependency on Taurworks.

## Acceptance Criteria

See the frontmatter `acceptance` list.

## Validation

- `grep -nE '(^|[^A-Za-z_$"{-])python ' scripts/version scripts/lint scripts/clean` (expect no matches)
- `scripts/test`
- `scripts/lint`
- `lrh validate`

## Risk Notes

- `desktop_modes_test.py` sets `PYTHON` to a fake interpreter. Any script it
  runs that now honours `$PYTHON` will run the fake. This is the reason the
  change was deferred, so check it first.
- If `WI-DEV-TOOLCHAIN-VERSION-GUARDRAILS` lands first and adds
  `scripts/_env.sh`, put the `PYTHON` default there to avoid duplicating it.

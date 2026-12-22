---
id: WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV
title: 'Carry LRH_SESSION_ARCHIVE_ROOT into the scheduled session sync'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Merged in PR #988: lrh sessions schedule writes the root in effect (flag, else LRH_SESSION_ARCHIVE_ROOT) into the plist as an absolute path; a relative flag is made absolute too.'
priority: medium
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/lrh-session-archive-sync/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - change_existing_archive_root_default
  - load_or_unload_launchd_jobs
acceptance:
  - 'With LRH_SESSION_ARCHIVE_ROOT set and no --archive-root, the generated schedule passes that directory as --archive-root'
  - 'An explicit --archive-root still wins over the environment variable'
  - 'A relative value from the environment variable is written to the schedule as an absolute path'
  - 'With neither set, the generated schedule passes no --archive-root'
  - 'docs/reference/cli/sessions.md says the schedule fixes the archive root at generation time'
required_evidence:
  - test_output
  - lrh_validate
artifacts_expected:
  - src/lrh/sessions_workflow.py
  - tests/cli_tests/main_tests/sessions_test.py
  - docs/reference/cli/sessions.md
---

# WI-SESSION-SYNC-SCHEDULE-ARCHIVE-ROOT-ENV: Carry LRH_SESSION_ARCHIVE_ROOT into the scheduled session sync

## Summary

`lrh sessions schedule` should record the archive root that is in effect when
the launchd plist is generated, including one set through
`LRH_SESSION_ARCHIVE_ROOT`.

## Problem / Context

`build_launchd_plist` in `src/lrh/sessions_workflow.py` adds `--archive-root`
only when the flag was passed. The job runs `/bin/sh -lc`, so it sees the
variable if a file that shell reads (such as `~/.profile`) exports it, or if it
was set with `launchctl setenv`; one set only in `~/.zshrc` or in the current
terminal is not seen. The scheduled sync
then writes to the default archive root and reads the default exports folder,
while interactive runs use the chosen one.

This was found by reading the code during the self-review of PR #949 and
predates that PR. No scheduled run has been observed doing it.

Prior art: no work item or backlog entry covers it.
`WI-SESSION-ARCHIVE-CLOSEOUT-SAFETY` also touches archive-root handling and the
`schedule` documentation; check it before editing either.

## Scope

- Resolve the archive root when the plist is generated, with the existing
  precedence: flag, then environment variable, then default.
- Leave the argument out when only the default applies, as today.
- Make a relative value from the variable absolute at generation time. The job
  runs with the project root as its working directory, so a relative path could
  otherwise name a different directory.

## Required Changes

- Use the environment variable in `_run_schedule` or `build_launchd_plist` when
  `--archive-root` is absent.
- Add tests for the cases in the acceptance list.
- Update the `schedule` section of `docs/reference/cli/sessions.md`.

## Non-Goals

- Changing the default archive root.
- Installing, loading or changing any launchd job already on a machine.

## Acceptance Criteria

- With `LRH_SESSION_ARCHIVE_ROOT` set and no `--archive-root`, the generated
  schedule passes that directory as `--archive-root`.
- An explicit `--archive-root` still wins over the environment variable.
- A relative value from the variable is written as an absolute path.
- With neither set, the generated schedule passes no `--archive-root`.
- The CLI reference says the schedule fixes the archive root at generation time.

## Validation

- `scripts/test`
- `scripts/format --check`
- `scripts/lint`
- `lrh validate`

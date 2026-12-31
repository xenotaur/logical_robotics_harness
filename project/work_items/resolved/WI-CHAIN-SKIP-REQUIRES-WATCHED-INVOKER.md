---
resolution: 'Implemented and merged in PR #1040'
blocked_reason: null
blocked: false
id: WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER
title: "Require the invoking agent's skill installation to be watched before skip_if_opted_in applies"
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams:
  - WS-INVOCATION-AND-GATE-RESET
related_design:
  - project/design/proposals/proposed/chain-defaults-multi-clone/00_proposal.md
  - project/memory/decisions/DEC-GATE-POLICY-CASCADE.md
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - weaken_fail_closed_staleness
  - modify_closeout_with_merge
  - auto_watch_unconfigured_installations
  - edit_agent_skills_config_without_confirm
acceptance:
  - "`lrh chain-defaults status --invoker {claude,codex,antigravity} [--invoker-scope {user,project}] [--invoker-skills-dir DIR]` reports `invoker_watched` in text and JSON, and omits it when `--invoker` is not given"
  - "When `--invoker-skills-dir` is given it decides the result: a directory that is not a watched installation reports false even if that agent's standard installation is watched, as with the LRH Claude plugin"
  - "Requirement 6 in `_shared/chain-defaults.md` and its inlined copy is met when `invoker_watched` is true, or null for the harness repository; false makes that run use `always_confirm` and name the unwatched installation"
  - "If the installed CLI does not accept `--invoker`, the run uses `always_confirm` and says the CLI is older than the skills"
  - "In the harness repository `invoker_watched` is null with a stated reason, and skip eligibility there is unchanged"
  - "`/lrh-config-gates` Step 2 offers, as its own question with declared valid replies, to hand an unwatched target to `/lrh-config-skills`, and never edits `project/agent_skills.yaml` itself"
  - "`lrh validate` reports 0 errors, the test suite passes, and rendered skill copies are up to date"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/gate_staleness.py
  - src/lrh/chain_defaults_status.py
  - src/lrh/cli/main.py
  - src/lrh/skills/_shared/chain-defaults.md
  - src/lrh/skills/lrh-land/references/land-workflow.md
  - src/lrh/skills/lrh-config-gates/SKILL.md
  - project/memory/decisions/DEC-GATE-POLICY-CASCADE.md
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
  - docs/reference/cli/chain-defaults.md
  - tests/chain_defaults_status_test.py
  - tests/cli_tests/main_tests/chain_defaults_test.py
  - rendered copies of the changed skills under .claude/skills, .agents/skills, .gemini/plugins/lrh/skills and plugins/lrh
---

# WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER
## Summary

Let `skip_if_opted_in` apply only when the agent running the chain is executing
gate text that is actually watched. A chain started from an unwatched
installation, such as Antigravity in LCATS, falls back to `always_confirm`.

## Problem / Context

Only the targets in `project/agent_skills.yaml` are watched.
`describe_watch_coverage` (`src/lrh/gate_staleness.py:566`) lists installations
that are present but unwatched, and `status` and `restamp` print them, but
nothing acts on the list. LCATS watches Claude and Codex. The owner also runs
chains from Antigravity, so a chain started there, in a clone with valid
consent, skips the chain gate while running gate text nobody confirmed.

Of the gaps `PROP-CHAIN-DEFAULTS-MULTI-CLONE` covers, this is the only one that
can skip a confirmation that should have happened, so it lands first.

Naming the agent is not enough to identify the copy it runs. Claude Code can load
LRH skills from `~/.claude/skills` or from the LRH plugin (`plugins/lrh/`), and
only the first is an installer target that can be watched.

### Duplication search
- In-repo: No existing implementation found. `describe_watch_coverage` reports the gap; requirement 6 is at `src/lrh/skills/_shared/chain-defaults.md:170`
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: PROP-CHAIN-DEFAULTS-MULTI-CLONE, Decision 4 (this item implements it)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- An invoker check in `lrh chain-defaults status`.
- One new condition in the skip evidence, in every place that states it.
- An offer in `/lrh-config-gates` to bring an unwatched target under watch.

## Required Changes

1. `src/lrh/gate_staleness.py` and `src/lrh/chain_defaults_status.py`: add an
   invoker check over `describe_watch_coverage`.
   - With a skills directory, compare its resolved path with the watched
     directories. Without one, match on target and scope.
   - Return null with a reason when coverage is unavailable: the harness
     repository, where coverage is None by design. When coverage is None
     because target resolution failed, return false.
2. `src/lrh/cli/main.py`: add `--invoker`, `--invoker-scope` (default `user`)
   and `--invoker-skills-dir` to `status`.
3. Skill text, keeping the shared file and its inlined copy in sync:
   - Requirement 6 gains the condition: `invoker_watched` is true, or null for
     the harness repository; false falls back. It also says how an agent
     identifies itself: its backend, plus the directory its skill was loaded
     from when it can see one.
   - An older CLI rejects `--invoker`. The "CLI/skill preflight" paragraph lists
     subcommands, so it cannot detect a missing option: say in requirement 6
     that a rejected `--invoker` or a missing `invoker_watched` means
     `always_confirm`, never a skip.
   - `/lrh-config-gates` Step 2 offers `/lrh-config-skills` for each unwatched
     target that the installer supports. The plugin is not one; say so instead
     of offering.
4. The same evidence list is stated in `DEC-GATE-POLICY-CASCADE.md` Decision 4
   and `PROP-LRH-GATE-POLICY` (`lrh-gate-policy/00_proposal.md`, from line 109).
   Add the condition to both.
5. `docs/reference/cli/chain-defaults.md`: document the new options.
6. Re-render the changed skills for every target.
7. Tests: watched and unwatched, user and project scope; a skills directory
   that contradicts the agent's standard installation; no
   `agent_skills.yaml`; the harness repository; failed target resolution; and
   no `--invoker`.

## Non-Goals

- Do not watch installations that are not configured.
- Do not make the LRH Claude plugin a watchable target.
- Do not change fingerprinting, re-stamping or consent.
- Do not change skip eligibility in the harness repository.

## Acceptance Criteria

- `status --invoker` reports `invoker_watched`, and a given skills directory
  decides it.
- An unwatched invoker falls back to `always_confirm` for that run.
- The harness repository reports null and behaves as it does today.
- A CLI without `--invoker` falls back to `always_confirm`.
- `/lrh-config-gates` offers the hand-off as its own question.
- `lrh validate` reports 0 errors, tests pass, rendered copies are up to date.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `lrh chain-defaults status --project-root . --invoker claude --format json`
- `lrh skills check --target all --local --source current-repo`

## Risk Notes

- An agent reports its own identity, so this guards honest agents only. That is
  the same trust model as the rest of requirement 6.
- In the harness repository the watched files are the sources, while the agent
  runs an installed copy that may lag them. This item reports that as null and
  does not fix it.
- Until this lands, adding `antigravity` to the LCATS `targets:` and
  re-confirming there closes the gap for LCATS.
- The edits touch GATE-DEFINITION regions, so this repository reads stale once
  after merge.

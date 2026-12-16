---
id: WI-SKILLS-PLANNING-ID-PROPOSAL
title: Make lrh-work-item, lrh-proposal, and lrh-workstream propose IDs instead of requiring them
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - add_cli_command
  - write_docs
  - run_tests
forbidden_actions:
  - force_push
  - delete_branch
  - auto_allocate_id_without_model_proposal
  - change_step5_confirmation_gate
  - modify_prompt_slug_idempotence_mechanism
acceptance:
  - lrh-work-item, lrh-proposal, and lrh-workstream Inputs sections make the ID/slug argument optional; a supplied value is used unchanged and keeps today's already-exists handling (report the match, ask overwrite, extend, or abort)
  - when the argument is omitted, each skill derives a candidate ID/slug after its existing interview and research steps and before its Step 4 slug derivation, without repeating those steps
  - a colliding proposed candidate is reported to the user (it may signal duplicate work) and replaced with a different candidate
  - a new deterministic CLI check (e.g. lrh work-items check-id, lrh workstreams check-id, an equivalent for proposals) replaces each skill's inlined find (both the Step 1 lookup and the Step 7 pre-write re-check) as the collision check, searching local buckets and open PRs (including forks) and reusing the cross-PR search in src/lrh/prompt_workflow_slug.py without changing its behavior
  - each new CLI check has unit tests covering no-match, local-match, and cross-PR-match cases
  - the existing Step 5 confirmation gate is unchanged - the proposed ID is shown and confirmed before any write, exactly as a user-supplied ID is today
  - every tracked copy of the three skills (.claude/skills, .agents/skills, .gemini/plugins/lrh/skills, plugins/lrh/skills) is regenerated with lrh skills install and lrh skills export, and skills_mirror_sync_test.py and skills_claude_plugin_sync_test.py pass
  - lrh validate passes with 0 errors and the full test suite passes via scripts/test
required_evidence:
  - code_diff
  - unit_tests
  - manual_review
  - lrh_validate
artifacts_expected:
  - src/lrh/skills/lrh-work-item/SKILL.md
  - src/lrh/skills/lrh-proposal/SKILL.md
  - src/lrh/skills/lrh-workstream/SKILL.md
  - the matching SKILL.md for each of the three skills under .claude/skills/, .agents/skills/, .gemini/plugins/lrh/skills/ and plugins/lrh/skills/, regenerated with lrh skills install and lrh skills export rather than hand-edited
  - src/lrh/cli/main.py
  - tests/ (new test module(s) for the candidate-ID check command(s))
blocked: false
blocked_reason: null
resolution: "Implemented and merged in PR #911 (commit 307588a3). lrh-work-item, lrh-proposal and lrh-workstream now treat the ID or slug as optional: a supplied value is used unchanged, an omitted one is proposed after the interview and research, and either is checked with the new check-id commands against the local checkout, origin's default branch and open PRs."
---

# Make lrh-work-item, lrh-proposal, and lrh-workstream propose IDs instead of requiring them

## Summary

`lrh-work-item`, `lrh-proposal`, and `lrh-workstream` each currently require
the user to supply a `WI-*`/`WS-*`/slug identifier as an argument before the
skill will proceed ([SKILL.md:31-38](../../../src/lrh/skills/lrh-work-item/SKILL.md),
and the identical pattern in `lrh-proposal`/`lrh-workstream`). This work item
makes the identifier optional. A supplied identifier is used unchanged. When
it is omitted, the agent runs the skill's existing interview and research,
derives a collision-checked candidate ID, and presents it at the existing
confirmation gate - the behavior the owner reports Claude sessions already
default to, now made explicit, reliable, and uniform across agents instead of
resting on prose compliance.

## Problem / Context

Investigation grounded directly against the repo established:

- The "ask for the ID if missing" instruction has been present since each
  skill's first commit - `5f85fcb9` (2026-06-23) for `lrh-work-item`,
  `09368ad5` and `f5feabdd` (both 2026-06-26) for `lrh-proposal` and
  `lrh-workstream` - so it is not a recent regression. For `lrh-work-item`
  only, a `diff` of the canonical source against the live global Claude and
  Codex installs (2026-09-22) showed the Inputs-section text byte-identical,
  so stale installs do not explain it; the other two skills were not
  diffed.
- Per the owner's report, Claude sessions have not followed that instruction
  literally - they propose a scope-derived ID rather than asking - while
  Codex followed the written contract as phrased. That points to
  inconsistent compliance with an instruction that was always there, not a
  broken or drifted skill; this work item did not independently observe the
  Claude behavior.
- Formalizing Claude's observed behavior as prose alone reproduces the same
  reliability problem just diagnosed - prose compliance is exactly what
  varied between agents. The decisive option is a deterministic CLI
  collision check, reusing the architecture this codebase already
  validated once for a sibling problem:
  `project/memory/decisions/DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT.md` and
  `WI-SLUG-IDEMPOTENCE-CLI-TOOLING`'s `lrh prompt check-execution --slug`
  (shipped in #443, `src/lrh/prompt_workflow_slug.py`), which searches the
  local checkout **and open PRs (including forks)** via
  `refs/pull/<N>/head` rather than trusting an inlined `find`.
- `lrh work-items validate` already flags duplicate frontmatter IDs
  project-wide (`validate_work_items`,
  `src/lrh/work_items/validate.py:231-242`), but only after a
  file is written - a necessary backstop, not a substitute for a pre-write
  check.
- No ID-allocation or candidate-naming logic exists anywhere in the
  codebase today (checked `references/work-item-schema.md` and grepped for
  `next-id`/allocator commands - none found).

Prior-art check performed 2026-09-22 and re-run 2026-12-11 against `main` at
`72cb796e`:

- **Duplication search:** No existing work item covers this.
  `WI-SLUG-IDEMPOTENCE-CLI-TOOLING` is architecturally adjacent - it
  replaces inlined shell (`find`/`gh pr list`/`merge-base`) with a tested
  `lrh prompt check-execution --slug` CLI command - but it checks for a
  **prior execution record** (has this task already run), not whether a
  **candidate planning-artifact ID already exists** (`project/work_items/`,
  `project/workstreams/`, `project/design/proposals/`). Different question,
  same architecture. Its CLI already shipped in #443 (`a4d57038`,
  2026-08-02) and the three skills already call it from Step 4, although
  the item is still filed under `active/`, so this item builds on shipped
  code rather than racing it. The 2026-12-11 re-run found no work item,
  proposal, workstream, or backlog entry covering candidate-ID proposal, no
  `check-id`/`check-slug` command, and all three skills still saying "ask
  for one before proceeding". Verdict: no duplicate.
- **Demand search:** No prior work item, proposal, or backlog entry
  requests this. Demand is this conversation's own finding (a Codex vs.
  Claude instruction-compliance divergence on the ID-required contract).
  No existing WI/proposal to close or link.

## Scope

Replace each skill's local-only `find` existing-item check with a two-part
flow: (1) when the argument is omitted, the agent proposes a semantically
meaningful candidate ID/slug from the scope its existing Step 2 interview
and Step 3 research already gathered, and (2) a new deterministic `lrh`
command verifies the value is actually free, checking local status-bucket
directories and open PRs. The same check runs on a supplied value, which is
never replaced: a match is handled as today (report it, ask overwrite,
extend, or abort), and only a colliding *proposed* candidate is swapped for
a new one. Deriving the candidate after Step 3 and before Step 4 (which
derives its slug from the ID) avoids repeating the interview and research.
The existing `lrh work-items`/`lrh workstreams` CLI groups already exist
(`src/lrh/cli/main.py:434`, `src/lrh/cli/main.py:1082`, as of `main` at
`72cb796e`; these line numbers drift as `main` moves, so the implementer
should re-derive them rather than trust them); a `proposals`-scoped
equivalent does not yet exist and will need to be added or folded into an
adjacent group. The existing `prompt_workflow_slug.py` search matches
execution-record filenames by trailing segment, so reusing its cross-PR
search for planning-artifact IDs will likely need a small shared helper
rather than a direct call.

Explicitly not in scope: an algorithm that invents the ID from a title
without model involvement (a fully automated allocator was evaluated and
disqualified in the design discussion preceding this work item - good
WI/WS names are a summarization judgment call, not a string transform),
and any change to `WI-SLUG-IDEMPOTENCE-CLI-TOOLING`'s own mechanism or to
the Step 5 confirmation gate in any of the three skills.

## Required Changes

- `lrh-work-item`, `lrh-proposal`, `lrh-workstream` Inputs sections: make
  the ID/slug an optional argument, and state that a supplied value is used
  as given and only an omitted one is derived.
- When the argument is supplied, keep Step 1's existing-item handling as
  today, with the new CLI check as its search. When it is omitted, skip
  Step 1's lookup, run the existing Step 2 interview and Step 3 research
  without repeating them, then derive a candidate ID/slug and run the new
  CLI check on it before Step 4 derives its slug. A colliding candidate is
  reported (it may signal duplicate work) and a different one proposed.
- Each skill carries a second inlined `find` in its Step 7 (Write file)
  pre-write re-check, which exists because main may advance after Step 1
  ran. Replace it with the same CLI check, so no inlined `find` remains in
  any of the three skills.
- Add the new collision-check CLI surface: extend `lrh work-items` and
  `lrh workstreams` with a `check-id` (or similarly named) subcommand; add
  an equivalent for proposals (new `proposals` subparser group or an
  existing adjacent one). Each checks local status buckets plus open PRs
  (including forks) for a colliding ID/slug, reusing the cross-PR search in
  `src/lrh/prompt_workflow_slug.py` without changing the behavior or tests
  of `lrh prompt check-execution --slug`.
- Add unit tests for each new check command: no match, local match,
  cross-PR match.
- Update `src/lrh/skills/` first, then regenerate every tracked copy of the
  three skills - `.claude/skills/`, `.agents/skills/`,
  `.gemini/plugins/lrh/skills/` and `plugins/lrh/skills/` - with
  `lrh skills install --local --target all --source current-repo` and
  `lrh skills export --target claude-plugin --source current-repo --out .`,
  following CONTRIBUTING.md's "Claude Code skills" section. Regenerate only
  the three affected skills, not repo-wide with `--force`.
- Leave the Step 5 confirmation gate, and everything downstream of it
  (branch creation, write, validate, PR, execution record), unchanged -
  this work item only changes how the ID reaches that gate.

## Non-Goals

- No fully automated ID allocation from a title with no model involvement.
- No change to `WI-SLUG-IDEMPOTENCE-CLI-TOOLING`'s prompt-slug idempotence
  mechanism, scope, or the `lrh-review-response`/`lrh-confirm-fixes`
  skills it also touches. Reusing its cross-PR search without altering its
  behavior is in scope.
- No change to the Step 5 confirmation gate's behavior or placement in any
  of the three skills.
- No change to `lrh work-items validate`'s existing post-write duplicate-ID
  detection - it remains the backstop, unmodified.

## Acceptance Criteria

- `lrh-work-item`, `lrh-proposal`, and `lrh-workstream` Inputs sections
  make the ID/slug argument optional; a supplied value is used unchanged and
  keeps today's already-exists handling (report the match, ask overwrite,
  extend, or abort).
- When the argument is omitted, each skill derives a candidate ID/slug after
  its existing interview and research steps and before its Step 4 slug
  derivation, without repeating those steps.
- A colliding proposed candidate is reported to the user and replaced with a
  different candidate.
- A new deterministic CLI check replaces each skill's inlined `find` as the
  collision check, searching local buckets and open PRs (including forks)
  and reusing the cross-PR search in `src/lrh/prompt_workflow_slug.py`
  without changing its behavior.
- Each new CLI check has unit tests covering no-match, local-match, and
  cross-PR-match cases.
- The existing Step 5 confirmation gate is unchanged - the proposed ID is
  shown and confirmed before any write, exactly as a user-supplied ID is
  today.
- Every tracked copy of the three skills (`.claude/skills`, `.agents/skills`,
  `.gemini/plugins/lrh/skills`, `plugins/lrh/skills`) is regenerated with the
  installer and the plugin export, and
  `tests/packaging_tests/skills_mirror_sync_test.py` and
  `tests/packaging_tests/skills_claude_plugin_sync_test.py` pass.
- `lrh validate` passes with 0 errors and the full test suite passes via
  `scripts/test`.

## Validation

- `scripts/test` on the new CLI check command's test module(s), then
  `scripts/test` for the full suite.
- `scripts/test tests/packaging_tests/skills_mirror_sync_test.py` and
  `scripts/test tests/packaging_tests/skills_claude_plugin_sync_test.py`
  pass for all three migrated skills.
- `scripts/version tools`, `scripts/format --check --diff` and
  `scripts/lint` pass.
- `lrh validate` reports 0 errors.
- Manual dogfood: invoke each migrated skill with no ID/slug argument and
  confirm it proposes a candidate, checks it, and stops at the same Step 5
  gate a user-supplied ID would reach; invoke it with an existing ID and
  confirm the supplied value is kept and the already-exists prompt appears.

## Risk Notes

Reuse risk: the new check should reuse the cross-PR search in
`src/lrh/prompt_workflow_slug.py` (shipped in #443) rather than re-implement
it, and any refactor into shared helpers must leave
`lrh prompt check-execution --slug` and its tests unchanged.
`WI-SLUG-IDEMPOTENCE-CLI-TOOLING` is still filed under `active/` although its
CLI shipped; closing it out is separate housekeeping, not part of this work.

Regeneration risk: a repo-wide `lrh skills install ... --force` rewrites
every stale skill target and would sweep unrelated changes into the
implementation PR; regenerate only the three affected skills as
CONTRIBUTING.md's "Claude Code skills" section describes.

Per the pattern that produced roughly 18 combined review rounds across
PRs #438, #440 and #441, the earlier shell-based attempts at slug
idempotence (per that work item's own Risk Notes), keep this bounded to the
collision-check and prose changes specified above; if new edge cases surface
mid-implementation, file them as follow-up rather than expanding scope
in-flight.

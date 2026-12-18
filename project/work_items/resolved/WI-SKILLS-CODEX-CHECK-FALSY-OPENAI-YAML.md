---
id: WI-SKILLS-CODEX-CHECK-FALSY-OPENAI-YAML
title: 'Report a falsy non-mapping agents/openai.yaml in lrh skills check (PR #920 follow-up)'
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #948 (commit d801d85f)'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/lrh-skills-target-aware-install/00_proposal.md
depends_on:
  - WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - change_canonical_skill_sources
  - change_codex_renderer_output
acceptance:
  - 'lrh skills check --target codex and lrh skills status --target codex report exactly one invalid_codex_metadata issue for an agents/openai.yaml whose top level is a falsy non-mapping value (for example [], false, 0, 0.0, an empty quoted string, or the YAML 1.1 booleans no and off)'
  - 'An empty, null (null or ~), whitespace-only, comments-only, or bare --- agents/openai.yaml still reports no issue, and a truthy non-mapping top level still reports exactly one issue (no duplicate): invalid_codex_metadata for a skill without disable-model-invocation: true, and source_error for a skill with it'
  - 'lrh skills install --target codex output is unchanged for every openai.yaml shape covered above, including the falsy ones, for skills with and without disable-model-invocation: true'
  - 'docs/reference/cli/skills.md no longer says check is silent on a falsy non-mapping top level, and still states that install reads the falsy values as no metadata'
  - 'scripts/format --check --diff, scripts/lint, scripts/test, and lrh validate complete successfully, and no canonical skill gains a new check issue'
required_evidence:
  - lrh_validate
  - test_output
  - validation_output
artifacts_expected:
  - src/lrh/skills/installer.py
  - tests/skills_installer_test.py
  - docs/reference/cli/skills.md
---

## Summary

Make `lrh skills check --target codex` (and `status --target codex`) report a
falsy non-mapping `agents/openai.yaml` top level (such as `[]`, `false`,
`0`, `""`, `0.0`, or the YAML 1.1 booleans `no` and `off`) as
`invalid_codex_metadata`. `lrh skills export --target chatgpt`
already rejects these files, but `check` reads them as "no metadata", so
`check` passes a skill that export then refuses. Fix only the `check` path;
leave the shared loader and `install` untouched.

## Problem / Context

Two code paths read `agents/openai.yaml`:

- **Export** (`_codex_manual_only` in `src/lrh/skills/exporter.py`) treats
  only a `None` parse result (empty, `null`, `~`, comments-only) as "no
  policy". Any other non-mapping top level fails with "cannot read invocation
  policy from agents/openai.yaml".
- **Check and install** go through `CodexSkillRenderer._load_openai_yaml` in
  `src/lrh/skills/installer.py`, which does `yaml.safe_load(...) or {}`. The
  `or {}` turns every falsy value into an empty mapping, so `[]`, `false`,
  `0`, `""`, `0.0`, and the YAML 1.1 booleans `no` and `off` (which PyYAML
  parses as `False`) never reach its "must be a mapping" error. The loader
  has two callers: `_render_openai_yaml` (install, only for skills with
  `disable-model-invocation: true`) and `_compatibility_issues` (`check` and
  `status`).

Result, verified on origin/main `52ef9ca9` (2026-12-14) by a 12-shape probe
during PR #920's review; the `no` and `off` row was added after PR #934's
review and re-verified on the same code:

| `openai.yaml` top level | `check --target codex` | `export --target chatgpt` |
|---|---|---|
| empty, `null`, `~`, whitespace, comments, bare `---` | no issue | exports |
| `[]`, `false`, `0`, `""`, `0.0`, `no`, `off` | **no issue** | **fails** |
| other non-mapping (`- x`, `hello`) | `invalid_codex_metadata` | fails |

**Low risk, but a real gap.** It fails safe: export refuses these files, and
install with `disable-model-invocation: true` renders a correct manual-only
policy from `{}`. All 13 canonical `agents/openai.yaml` files on
origin/main `52ef9ca9` parse as mappings. The cost is a confusing
`check`-passes-then-export-fails experience for hand-edited or third-party
skill sources. PR #920 documented the gap in `docs/reference/cli/skills.md`
rather than fixing it.

**Why only `check`.** Changing `_load_openai_yaml` to treat only `None` as
"no metadata" would also make `install` fail with a `source error` for these
files instead of rendering a safe policy. The predecessor item
`WI-SKILLS-OPENAI-POLICY-NULL-FAILSAFE` kept install behavior unchanged as a
Non-Goal; this item keeps that line.

**Prior art check.**

- **Duplication: none found.** No work item, proposal, or backlog entry
  covers a falsy `openai.yaml` top level. The only related code is
  `_load_openai_yaml`, `_compatibility_issues`, and `_codex_policy_issues` in
  `installer.py`, which this item extends. Open PR #559 touches
  `installer.py` (directory traversal) but not this path. No sibling repos or
  external libraries apply.
- **Demand: found.** The follow-up sections of the PR #904 closeout note
  (`project/executions/AD_HOC/2026_12_13_17_38_42_WI_SKILLS_OPENAI_POLICY_NULL_FAILSAFE_IMPL_CLOSEOUT_NOTE.md`)
  and the PR #920 closeout note
  (`project/executions/AD_HOC/2026_12_14_18_48_01_SKILLS_OPENAI_YAML_NULL_METADATA_WORDING_CLOSEOUT_NOTE.md`)
  both record this gap as needing its own work item. Link both from the
  implementation PR.

## Scope

- `installer.py` `_compatibility_issues`: report a falsy non-mapping
  `openai.yaml` top level as `invalid_codex_metadata`.
- Regression tests for each falsy shape, the still-silent `None` shapes, the
  no-duplicate truthy case, and unchanged install output.
- Remove the falsy-value caveat from `docs/reference/cli/skills.md`.

## Required Changes

1. In `src/lrh/skills/installer.py`, `_compatibility_issues`:
   - when `agents/openai.yaml` parses to a value that is not `None` and not a
     mapping, report one `invalid_codex_metadata` issue whose message says
     the top level must be a mapping (match the existing loader message,
     "Codex metadata in agents/openai.yaml must be a mapping");
   - a `None` parse result (empty, `null`, `~`, whitespace-only,
     comments-only, bare `---`) still reports nothing;
   - a truthy non-mapping and an unreadable file (bad UTF-8, YAML syntax
     error) still report exactly one issue each, not two. For a skill
     without `disable-model-invocation: true` that issue is
     `invalid_codex_metadata`; with it, `inspect_skills` renders the skill
     first and reports one `source_error` instead, and that stays as is;
   - the rule is "not `None` and not a mapping", not a fixed list: it must
     also catch the other falsy values PyYAML produces, including `no` and
     `off` (YAML 1.1 booleans);
   - do not change `CodexSkillRenderer._load_openai_yaml`,
     `_render_openai_yaml`, or install's write behavior.
2. Tests in `tests/skills_installer_test.py` (extend the existing
   `_codex_policy_issues` helper cases):
   - each falsy shape (`[]`, `false`, `0`, `""`, `0.0`, `no`, `off`) reports
     exactly one `invalid_codex_metadata` issue containing "must be a
     mapping", with and without `disable-model-invocation: true`;
   - each `None` shape reports no issue;
   - a truthy non-mapping (`- x`) still reports exactly one issue:
     `invalid_codex_metadata` without `disable-model-invocation: true`,
     `source_error` with it;
   - `install_skills(target=CODEX)` output for a falsy-shape source is
     byte-identical to origin/main's, with and without
     `disable-model-invocation: true`.
3. `docs/reference/cli/skills.md`:
   - in the Codex `status`/`check` list, drop the sentence saying a falsy
     non-mapping top level "is also read as no metadata and is not
     reported, although export rejects it";
   - reword the later install paragraph's "a non-mapping top level other
     than the falsy values above" so it names the falsy values itself
     (for example `[]`, `false`, `0`), since install still reads them as no
     metadata;
   - state the resulting asymmetry for a skill with
     `disable-model-invocation: true`: a falsy top level installs and gets
     an `invalid_codex_metadata` issue, while a truthy non-mapping one is a
     `source error`.

## Non-Goals

- Do not change `CodexSkillRenderer._load_openai_yaml` or anything install
  renders or writes.
- Do not change `lrh skills export` (either target).
- Do not change any canonical `agents/openai.yaml` or `SKILL.md`.
- Do not change how `policy` or `policy.allow_implicit_invocation` values are
  checked (`_codex_policy_issues`).

## Acceptance Criteria

- `lrh skills check --target codex` and `status --target codex` report
  exactly one `invalid_codex_metadata` issue for an `openai.yaml` whose top
  level is a falsy non-mapping value, such as `[]`, `false`, `0`, `""`,
  `0.0`, `no`, or `off`.
- An empty, `null`, `~`, whitespace-only, comments-only, or bare `---` file
  still reports no issue, and a truthy non-mapping top level still reports
  exactly one issue: `invalid_codex_metadata` without
  `disable-model-invocation: true`, `source_error` with it.
- `lrh skills install --target codex` output is unchanged for every shape
  above, with and without `disable-model-invocation: true`.
- `docs/reference/cli/skills.md` no longer says `check` is silent on a falsy
  non-mapping top level, and still says install reads those values as no
  metadata.
- `scripts/format --check --diff`, `scripts/lint`, `scripts/test`, and
  `lrh validate` complete successfully, and no canonical skill gains a new
  `check` issue.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh validate`
- `lrh skills check --target codex --source current-repo --local` (already exits non-zero on canonical skills because of existing `argument-hint` `unsupported_metadata` issues; compare the issue list against origin/main rather than reading the exit code)

## Risk Notes

- **Third-party skill sources** with a falsy `openai.yaml` top level gain a
  `check` issue. Export already rejects them, so this only moves the error
  earlier; install still works.
- **Double reporting.** Adding a raw-parse check next to the existing loader
  call can report an unreadable or truthy non-mapping file twice. Required
  Change 1 and the tests pin exactly one issue per file.

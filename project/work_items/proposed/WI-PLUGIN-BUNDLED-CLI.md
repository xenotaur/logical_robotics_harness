---
resolution: null
blocked_reason: null
blocked: false
id: WI-PLUGIN-BUNDLED-CLI
title: "Bundle the lrh CLI in the Claude plugin under scripts/, called by path through CLAUDE_PLUGIN_ROOT and pre-approved by the skill's allowed-tools"
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-04
related_workstreams: []
related_design:
  - project/design/proposals/proposed/lrh-cloud-session-capture/00_proposal.md
  - project/audits/2026-11-06-cloud-session-export-audit.md
  - project/work_items/resolved/WI-SKILLS-CLAUDE-PLUGIN-EXPORT.md
depends_on:
  - WI-CLOUD-SESSION-PROBE
  - WI-LRH-CLI-RESOLUTION-REFERENCE
  - WI-EXPORT-ALLOWLIST-READY
blocked_by: []
expected_actions:
  - edit_file
  - create_file
  - run_tests
  - write_docs
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - publish_package
  - skills_install_force
  - install_or_clone_at_runtime
  - weaken_human_gate
acceptance:
  - "WI-CLOUD-SESSION-PROBE has resolved and confirmed that ${CLAUDE_PLUGIN_ROOT} is substituted in a synced plugin's SKILL.md text in cloud sessions and that python3 -I runs a script under the plugin's scripts/; if it did not, this item is abandoned or rescoped instead of implemented"
  - "lrh skills export --target claude-plugin writes a bootstrap (plugins/lrh/scripts/lrh_cli.py, or a name recorded in the execution record) and a copy of the lrh package under plugins/lrh/scripts/, from the same source tree; it writes no top-level bin/, and the exporter's existing refusal of a top-level bin/ (exporter.py:596-597) and its test stay in place"
  - "The launcher path ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py appears in each consuming SKILL.md body (the line WI-LRH-CLI-RESOLUTION-REFERENCE adds), never only in a references/ file, because Claude Code substitutes it only in SKILL.md content and allowed-tools rules; skills run the CLI as python3 -I <that path> <subcommand> ..., so nothing depends on the executable bit, and nothing is installed, cloned, or downloaded at run time"
  - "The bootstrap puts the copied package first on sys.path from inside Python, computed from its own resolved location; it never relies on PYTHONPATH, which -I ignores. Tests show it imports the copy, not another lrh, when the working directory contains its own lrh/ package and when PYTHONPATH points at a different lrh"
  - "If the probe confirmed the grant holds in cloud auto mode for a rule ending in a trailing ' *' (probe skill E, the shape shipped here), lrh-export-claude's frontmatter declares allowed-tools rules for exactly python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py conversation followed by current-claude-session-id *, export-claude-session * and inspect-export *, written in the quoting form the probe showed matches the SKILL.md command; the skill's --force and model-initiated confirmation gates are unchanged; the docs say the grant lasts until the user's next message, so it covers a user-typed invocation without --force, while a run that waits for confirmation (model-initiated, including the closeout and work-remains refresh offer, or any --force) goes to the classifier in auto mode; if the probe showed the grant doesn't hold, no launcher rules are added, and the docs say that in a hosted cloud session on a personal account no pre-approval channel remains for the launcher (an organization's server-managed allow rules can't practically name its account-specific path either), while a local trusted session can use the setup-script route's repository rules"
  - "WI-EXPORT-ALLOWLIST-READY has landed, so lrh-export-claude Step 4 runs the export as one plain command with no '( umask 077 ... )' subshell; Claude Code splits compound commands on newlines and requires every subcommand to be allowed (permissions.md, Compound commands), so the subshell form would not match the launcher rule"
  - "The plugin export keeps allowed-tools in the plugin copy of lrh-export-claude (only the portable-bundle target strips it, exporter.py:36-48), shown by a test"
  - "The project-installed Claude copy (.claude/skills) doesn't carry the launcher rules: Claude Code substitutes ${CLAUDE_PLUGIN_ROOT} only in plugin skills, so there the rule would name an unsubstituted path; the item strips the launcher rules (keeping the lrh conversation rules) for that target, shown by a test, or records why the literal rule is harmless"
  - "The Codex (.agents) and Antigravity (.gemini) copies of lrh-export-claude don't carry the Claude-only allowed-tools rules: the renderers copy frontmatter unchanged today (lrh-self-review's disallowed-tools appears in all four copies), so the item either strips allowed-tools for those targets, shown by a test, or records why leaving the literal placeholder there is harmless for each client"
  - "The execution record confirms or revises Decision 2's order (launcher before lrh on PATH), stating all three costs: the launcher also beats a newer local install on desktop; in a local trusted session a team with lrh on PATH and the repository allow rules loses pre-approval for confirmed runs (model-initiated or --force), because those rules match only lrh conversation ... and the skill grant has cleared by then; and in a hosted cloud session an organization relying on server-managed allow rules for lrh conversation ... loses the same pre-approval, because account plugins load in cloud and the skill picks the launcher; it records the file names and the PyYAML decision (bundle it or rely on the image)"
  - "The packaging test fails when the committed plugin's copied CLI differs from src/lrh, the export stays within claude.ai's 5,000-file and 200 MB limits, and claude plugin validate passes"
  - "A manual cloud-session check runs /lrh:lrh-export-claude's resolution step with no setup script, shows it reaching the bundled launcher through the SKILL.md path line (not falling through to PATH or stop), and records whether the export commands ran without a permission prompt or classifier check, both for a user-typed invocation and for a model-initiated one run after the user's confirming reply"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/skills/exporter.py
  - tests/skills_exporter_test.py
  - tests/packaging_tests/skills_claude_plugin_sync_test.py
  - src/lrh/skills/lrh-export-claude/SKILL.md
  - plugins/lrh/scripts/lrh_cli.py
  - "plugins/lrh/scripts/<vendored lrh package path>"
  - plugins/lrh/skills/lrh-export-claude/SKILL.md
  - docs/how-to/use-lrh-with-agent-assistants.md
  - docs/reference/cli/skills.md
---

# WI-PLUGIN-BUNDLED-CLI: Bundle the CLI in the Claude plugin, called by path

## Summary

Make the claude-plugin export ship a small Python bootstrap plus a copy of
the `lrh` package, both under `plugins/lrh/scripts/` and taken from the same
commit as the skills. Skills run it by a path written in their SKILL.md,
`python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py …`, and
`lrh-export-claude` pre-approves exactly those commands with its own
`allowed-tools`. Cloud sessions then find a matching CLI with no setup
script, no install, no clone, and no repository settings.

## Problem / Context

The plugin syncs skills but not the CLI they call. A setup-script install
works, but it has to be configured for each environment and lags the
skills: by up to about two days unpinned, because setup is cached, and
until the pin is bumped when pinned. A mid-session
clone triggers the classifier (audit §1.1–1.2).

Three documented facts shape the design (audit §1.1–1.2):

- **No top-level `bin/`.** claude.ai and Cowork don't install a plugin
  that has one (`plugins-reference`, Executables row; claude.ai
  `plugins/org-sync`). The repo's exporter already refuses it
  (`src/lrh/skills/exporter.py:596-597`). claude.ai's documented
  alternative is a script in another folder, referenced as
  `${CLAUDE_PLUGIN_ROOT}/scripts/<name>`.
- **Substitution reaches SKILL.md only.** Claude Code substitutes
  `${CLAUDE_PLUGIN_ROOT}` in a plugin skill's SKILL.md content and its
  `allowed-tools` Bash rules, and nowhere else (`skills.md`, Available
  string substitutions). A path in a `references/` file stays literal. A
  2026-10-26 probe saw the variable resolve for a synced plugin in a cloud
  session (`WI-SKILLS-CLAUDE-PLUGIN-EXPORT`).
- **A skill can pre-approve its own script.** `allowed-tools` with the same
  variable "lets a skill run a bundled script without a permission prompt".
  But in auto mode "the classifier can block a Bash or PowerShell command
  listed in `allowed-tools`", so unlike a settings allow rule the grant
  isn't documented to skip the classifier. Auto mode also drops broad
  allow rules, including wildcarded interpreters and some wildcarded
  paths. In the main conversation, "the grant clears when you send a
  message after the turn that invokes the skill ends", so it doesn't reach
  a run that first waits for the user's confirmation. A repository's exact
  rule can't name the launcher, because its cloud path contains the
  account ID, and a hosted cloud session doesn't apply the repository's
  allow rules anyway. A wildcard can't stand
  in for the account segment, because a `*` "matches any text, including
  spaces" (`permissions.md`).

The package is small: about 2.84 MiB and 287 tracked files (2026-12-10), against claude.ai's limits of
200 MB and 5,000 files. `PROP-LRH-CLOUD-SESSION-CAPTURE` Decisions 1–3.
This item is gated on `WI-CLOUD-SESSION-PROBE`, because substitution and the
grant are documented in general but not yet checked for a synced plugin in
a cloud session.

### Duplication search
- In-repo: Related: `src/lrh/skills/exporter.py` (the `claude-plugin` target), which this extends, and its top-level `bin/` refusal, which this keeps.
- Sibling repos: None identified
- External libraries: None identified. PyPI publishing would be the conventional route, but LRH is unpublished (`scripts/publish`).
- Recommendation: Proceed, once the probe confirms substitution and the grant.

### Demand search
- Work items: None found
- Proposals: Found: PROP-LRH-CLOUD-SESSION-CAPTURE (Decisions 1–3)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- Extend the `claude-plugin` export target with a bootstrap and a copied
  package under `scripts/`.
- `allowed-tools` rules in `lrh-export-claude`, gated on the probe.
- Packaging tests and docs.

## Required Changes

1. Extend the `claude-plugin` target in `src/lrh/skills/exporter.py`:
   - write the `lrh` package (minus tests and anything the CLI doesn't
     need) under `plugins/lrh/scripts/`, for example
     `plugins/lrh/scripts/vendor/lrh/`;
   - write a bootstrap, `plugins/lrh/scripts/lrh_cli.py`. It resolves its
     own location, inserts the copied package's root at the front of
     `sys.path`, and runs `lrh.cli.main` (for example through
     `runpy.run_module(..., run_name="__main__")`) with the original
     arguments;
   - keep the existing refusal of a top-level `bin/`.

   Skills run it as `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py`:
   - `-I` keeps the working directory, `PYTHONPATH` and user site-packages
     from supplying a different `lrh`.
   - Running the file through `python3` avoids depending on the executable
     bit, whose survival through claude.ai upload or sync isn't documented.
   - Don't pass the copy through `PYTHONPATH`: `-I` ignores it.
2. Fill the launcher step of the shared resolution reference. The path line
   `WI-LRH-CLI-RESOLUTION-REFERENCE` adds to each consuming SKILL.md body
   names `${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py`. Use the quoting form
   the probe showed matches the `allowed-tools` rule. Never move the path
   into a `references/` file, where it would stay literal and the step
   would always fall through.
3. If the probe confirmed the grant holds in cloud auto mode, add
   `allowed-tools` to `src/lrh/skills/lrh-export-claude/SKILL.md` for
   exactly three commands. Each is
   `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py conversation`
   followed by `current-claude-session-id *`, `export-claude-session *` or
   `inspect-export *`.
   - Keep the skill's `--force` and model-initiated confirmation gates
     unchanged.
   - Rely on `WI-EXPORT-ALLOWLIST-READY` having removed the
     `( umask 077 … )` subshell from Step 4. Claude Code splits compound
     commands on newlines, and "Every subcommand must be allowed"
     (`permissions.md`, Compound commands). `umask` isn't among the
     read-only commands the docs list, so the subshell form would still
     prompt or go to the classifier even with the launcher rule.
   - Document the grant's scope. It covers a user-typed invocation
     without `--force`. A run that waits for confirmation (model-initiated,
     including the closeout and work-remains refresh offer, or any
     `--force`) runs after the grant has cleared, so in auto mode it goes
     to the classifier.
   - Don't make the skill re-invoke itself to regain the grant without
     a design decision. That's an open question in the proposal, and a
     re-invocation must never count as its own confirmation.
   - A repository ask rule for `--force` still prompts, since rules
     evaluate deny, then ask, then allow, but only if it matches the
     launcher form. `WI-EXPORT-ALLOWLIST-READY` publishes it with a
     leading wildcard for that reason; check that it matches the launcher
     command the skill runs.
   - Confirm with a test that the plugin export keeps `allowed-tools`.
     Only the portable-bundle target strips it (`exporter.py:36-48`).
   - Add the rules only if probe skill E showed that a rule ending in
     ` *` runs without review. The shipped rules need that trailing
     wildcard, because the export's arguments vary. If only the exact
     rules (skills A and B) worked, or the grant doesn't hold at all, add
     no launcher rules. Say in the docs that a hosted cloud session on a
     personal account then has no pre-approval for the launcher, since the
     repository's allow rules don't apply there, and an organization's
     server-managed allow rules can't practically name the launcher's
     account-specific path; and that a local trusted session can use the
     setup-script route's repository rules.
   - Add the launcher rules next to the `lrh conversation …` rules that
     `WI-EXPORT-ALLOWLIST-READY` may already have added; don't replace
     them.
   - Keep the rules out of the Codex (`.agents`) and Antigravity
     (`.gemini`) copies. Their renderers copy frontmatter unchanged, as
     `lrh-self-review`'s `disallowed-tools` shows, so the Claude-only rules
     and their literal placeholder would land there too. If
     `WI-EXPORT-ALLOWLIST-READY` already strips `allowed-tools` for those
     targets, reuse that; otherwise strip it here with a test, or record
     per client why the literal rule is harmless.
   - Keep the launcher rules out of the project-installed Claude copy
     (`.claude/skills`, from `lrh skills install`) as well. Claude Code
     substitutes `${CLAUDE_PLUGIN_ROOT}` "only in plugin skills"
     (`skills.md`), and the claude target copies frontmatter unchanged, so
     that copy would carry a rule naming an unsubstituted path. Strip only
     the launcher rules there, keeping the `lrh conversation …` rules,
     with a test.
4. Decide and record:
   - the bootstrap and vendor-folder names;
   - whether to bundle PyYAML, informed by the probe's image findings.
     Every launcher command needs it, not just `inspect-export`:
     `lrh.cli.main` imports `lrh.agent_skills_status` at top level, and
     that module imports `yaml` (`src/lrh/agent_skills_status.py:29`). If
     the bundle relies on the image and PyYAML is missing, the resolution
     step's file test still picks the launcher, which then crashes rather
     than falling through. Either bundle PyYAML, or have the resolution
     step treat a launcher that fails to import as unavailable, and test
     that path;
   - whether Decision 2's order (launcher before `lrh` on PATH) stands,
     given three costs. On desktop, the launcher also beats a newer local
     install. In a local session in a trusted repository,
     a team with `lrh` on PATH and the published repository allow rules
     loses pre-approval for confirmed runs: those rules match only
     `lrh conversation …`, the skill picks the launcher instead, and the
     skill grant has cleared by the time a model-initiated or `--force`
     run goes ahead. And in a hosted cloud session, where account plugins
     load, an organization relying on server-managed allow rules for
     `lrh conversation …` loses the same pre-approval, because the skill
     picks the launcher.
5. Extend `tests/skills_exporter_test.py` and
   `tests/packaging_tests/skills_claude_plugin_sync_test.py` so they catch
   drift in the copied CLI and check the size and file limits. Keep the
   top-level `bin/` refusal test.
6. Regenerate `plugins/lrh/`. Update the docs (§5 of
   `docs/how-to/use-lrh-with-agent-assistants.md`, and
   `docs/reference/cli/skills.md`):
   - the bundled launcher and how skills reach it;
   - the `allowed-tools` grant and its `--force` caveat, or its absence;
   - the setup script as the other route;
   - that repository allow rules don't cover the launcher's
     account-specific path, and don't apply in a hosted cloud session at
     all.

## Non-Goals

- Do not publish LRH to PyPI.
- Do not install, clone, or download anything at run time.
- Do not ship a top-level `bin/`, or put the launcher on PATH.
- Do not grant broad rules such as `Bash(python3 *)`. Auto mode drops them,
  and they would approve any Python.
- Do not weaken the skill's `--force` or model-initiated confirmation
  gates.
- Do not change the Codex (`.agents`) or Antigravity (`.gemini`) skill
  targets, except to keep the Claude-only `allowed-tools` rules out of
  them.

## Acceptance Criteria

- The plugin ships a working bootstrap under `scripts/` and no top-level
  `bin/`, and its copied CLI matches `src/lrh`, enforced by test.
- The launcher path lives in each consuming SKILL.md body, and the
  resolution step reaches the launcher in the plugin and falls through
  outside it.
- The bootstrap imports the copy, not another `lrh`, in isolated mode, as
  shown by tests with a shadowing working directory and `PYTHONPATH`.
- `lrh-export-claude` carries exactly the three `allowed-tools` rules,
  only if the probe confirmed them, and its confirmation gates are
  unchanged.
- The export stays within claude.ai's limits, and `claude plugin validate`
  passes.
- A cloud session reaches the bundled launcher through the real resolution
  step, with no setup script. The record says whether it prompted.
- `lrh validate`, `scripts/test`, `scripts/lint` and
  `scripts/format --check --diff` pass.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh skills export --target claude-plugin --source current-repo --out .`
- `claude plugin validate plugins/lrh`

## Risk Notes

- Every CLI change now changes the committed plugin tree, which makes the
  diffs noisier. The sync test keeps them honest.
- The `allowed-tools` grant lasts only until the user's next message. A
  closeout or work-remains refresh offer invokes `lrh-export-claude` as a
  model-initiated run, which waits for the user's confirmation. That
  reply clears the grant, so the export runs without it and, in auto mode,
  goes to the classifier. Only a user-typed invocation without `--force`
  is covered.
- An organization that sets `allowManagedPermissionRulesOnly` makes Claude
  Code ignore `allowed-tools` in project and personal skills, and in synced
  skills (`skills.md`). Check whether it covers plugin skills too. Those
  users get prompts either way.
- The repo has no `python3 -I` precedent for the bootstrap. `-I` drops the
  script's directory, the working directory, `PYTHONPATH` and user
  site-packages from `sys.path`, which is why the bootstrap must add the
  copy's root itself. The tests above guard this.
- Directory submission, which LRH doesn't use, would hold plugins over 512
  files or with any file over 256 KiB for review. The bundled plugin would
  be about 270 files, with no file over 256 KiB.
- The copy must keep `src/lrh/skills/__init__.py`, `exporter.py` and
  `installer.py`. `lrh.cli.main` imports `lrh.agent_skills_status` at top
  level, and that imports `lrh.skills.installer`, so a copy without them
  fails with `ModuleNotFoundError`. It may leave out the skill sources
  under `src/lrh/skills/`, which the plugin already carries. Re-check if LRH is ever
  submitted.

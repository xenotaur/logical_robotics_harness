---
resolution: null
blocked_reason: null
blocked: false
id: WI-EXPORT-ALLOWLIST-READY
title: "Make the Claude export commands pre-approvable: CLI-owned 0700 directories, no subshell, a local settings snippet, and skill allowed-tools rules for cloud"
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
  - project/design/proposals/adopted/lrh-claude-conversation-exporter/00_proposal.md
depends_on:
  - WI-CLOUD-SESSION-PROBE
blocked_by: []
expected_actions:
  - edit_file
  - run_tests
  - write_docs
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - weaken_human_gate
  - print_transcript_text
  - skills_install_force
  - write_settings_without_confirmation
acceptance:
  - "export-claude-session creates any missing output and archive parent directories with mode 0700, regardless of the process umask, and leaves existing directories' modes unchanged; a unit test covers a permissive umask (022)"
  - "The export file is still created 0600 from the first write, with the existing os.open(..., 0o600) behavior unchanged"
  - "export-claude-session's argument parser rejects abbreviated options (allow_abbrev=False), so --forc or --f can't act as --force without matching the published ask rule; a unit test shows an abbreviation is rejected"
  - "lrh-export-claude Step 4 runs plain 'lrh conversation export-claude-session ...' commands with no '( umask 077 ... )' subshell"
  - "Documentation publishes a client-repo .claude/settings.json snippet that allows exactly lrh conversation current-claude-session-id *, lrh conversation export-claude-session * and lrh conversation inspect-export *, plus an ask rule that matches --force in both the lrh conversation ... form and the plugin launcher form (so it starts with a wildcard, which auto mode drops only for allow rules), and states that its allow rules apply only in a trusted repository: an Anthropic-hosted cloud session doesn't apply them, because they need workspace trust, though it does apply the ask rule; multi-repo cloud sessions and cloud threads in a project apply none of the repo's permission rules; a plugin's settings.json can't grant permissions; and an organization's server-managed settings do reach cloud sessions, so on Team and Enterprise plans an Owner can add these allow rules there"
  - "If WI-CLOUD-SESSION-PROBE showed that a project skill's or the plugin skill's allowed-tools grant runs an lrh conversation command without a denial in a hosted cloud session, lrh-export-claude's frontmatter declares allowed-tools rules for exactly lrh conversation current-claude-session-id *, lrh conversation export-claude-session * and lrh conversation inspect-export *; its --force and model-initiated confirmation gates are unchanged; the docs say the grant covers only a user-typed invocation without --force and that the classifier may still review the commands in auto mode; if the probe showed no grant holds in cloud, no rules are added and the docs say hosted cloud sessions on a personal account have no pre-approval for these commands, while an organization can use server-managed allow rules"
  - "If rules are added, the Codex (.agents) and Antigravity (.gemini) copies of lrh-export-claude don't carry them: the item strips allowed-tools for those targets, shown by a test, or records per client why the rules are harmless there"
  - "The documented snippet states that its repository allow rules match only the lrh conversation ... command form (the setup-script route), while its --force ask rule starts with a wildcard and matches every form: the allow rules don't match the PYTHONPATH=src python3 -m lrh.cli.main form used inside an LRH checkout, or the plugin launcher (WI-PLUGIN-BUNDLED-CLI), which runs by an absolute, account-specific path and is covered by the skill's own allowed-tools instead"
  - "If /lrh-config-skills, or a sibling skill, offers to write the snippet, it shows the exact diff and writes only after explicit confirmation; otherwise the item documents the snippet only"
  - "lrh validate, scripts/test, scripts/lint and scripts/format --check --diff pass, and rendered skill copies are regenerated without --force"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/conversations/claude_export.py
  - tests/conversations_tests/claude_export_test.py
  - src/lrh/skills/lrh-export-claude/SKILL.md
  - docs/how-to/use-lrh-with-agent-assistants.md
  - docs/reference/cli/conversation.md
  - docs/conversations/claude_export.md
  - plugins/lrh/skills/lrh-export-claude/SKILL.md
---

# WI-EXPORT-ALLOWLIST-READY: Make the export commands pre-approvable

## Summary

Let LRH's Claude export commands be pre-approved with narrow rules, so
auto mode's classifier doesn't have to judge them. The CLI creates its own
directories as 0700, so the skill can drop the `( umask 077 … )` subshell
and run plain commands. For local sessions in a trusted repository, a
settings snippet is published. For hosted cloud sessions, where the
repository's allow rules don't apply, `lrh-export-claude` declares the same
rules in its own `allowed-tools`, if the probe shows that works there.

## Problem / Context

In the taurworks cloud session, auto mode denied running the LRH CLI against
the session's Claude data until the user authorized it by hand. Claude Code
documents that allow rules skip the classifier. But in an Anthropic-hosted
cloud session the repository's `.claude/settings.json` `allow` rules don't
apply: they need workspace trust, "which the session starts without"
(`cloud-environments.md`). Its `ask` and `deny` rules still apply. A
project skill's `allowed-tools`, by contrast, applies "even in a `-p` run
in a folder you've never trusted" (`skills.md`), so the skill's own grant
is the only candidate cloud channel LRH controls; `WI-CLOUD-SESSION-PROBE`
tests it (audit §1.2). An organization's server-managed settings also reach
cloud sessions and can carry allow rules, but LRH can only document that. Locally, in a trusted repository, the allow rules work.

Either way, the skill wraps the export in a multi-line `( umask 077 … )`
subshell, which an exact `Bash(lrh conversation export-claude-session *)`
rule doesn't cover: Claude Code splits compound commands on newlines, and
"Every subcommand must be allowed" (`permissions.md`, Compound commands),
while `umask` isn't among the read-only commands the docs list. The same holds for the plugin
launcher's `allowed-tools` rules, so `WI-PLUGIN-BUNDLED-CLI` depends on
this item. The wrapper exists only for directory
modes: the file is already opened 0600 (`claude_export.py:180`), but
`out.parent.mkdir(parents=True, exist_ok=True)` (`claude_export.py:144`)
follows the umask. `PROP-LRH-CLOUD-SESSION-CAPTURE` Decision 3.

### Duplication search
- In-repo: No existing implementation found. This repo's own `.claude/settings.json` allows other `lrh` subcommands, but not `lrh conversation`.
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: PROP-LRH-CLOUD-SESSION-CAPTURE (Decision 3)
- Backlog: No matching entries
- Recommendation: No action

## Scope

- Directory-mode hardening in the Claude exporter.
- Remove the subshell from `lrh-export-claude`.
- Publish the allow/ask settings snippet for local, trusted sessions.
- Add `allowed-tools` rules for the `lrh conversation …` form to
  `lrh-export-claude`, for cloud, gated on the probe.

## Required Changes

1. In `src/lrh/conversations/claude_export.py`, create missing parent
   directories with mode 0700. Use a helper that creates each missing level
   with an explicit mode and chmods only the directories it created, so a
   permissive umask can't widen them. In the same module, build the
   `export-claude-session` parser with `allow_abbrev=False`: argparse
   accepts unambiguous prefixes by default
   (`src/lrh/conversations/claude_export.py:387`), so `--forc` acts as
   `--force` without matching the `--force` ask rule. Test that an
   abbreviation is rejected. `WI-CLAUDE-EXPORT-LOCAL-IMPORT` also
   creates 0700 folders in this module: share one helper. If that item
   landed first, reuse its helper. Add tests in
   `tests/conversations_tests/claude_export_test.py`.
2. In `src/lrh/skills/lrh-export-claude/SKILL.md` Step 4, replace the
   subshell blocks with plain commands. Note that the CLI now owns the file
   and directory modes. Update `docs/conversations/claude_export.md` the
   same way: its private-directory example starts with `umask 077` and a
   `mkdir -p`, which the CLI's 0700 directories make unnecessary.
3. Document the settings snippet in
   `docs/how-to/use-lrh-with-agent-assistants.md` §5 (and, if it fits there,
   `docs/reference/cli/conversation.md`), with its limits stated. Exact
   Bash rules match the whole command line, so say that the allow rules
   cover the `lrh conversation …` form only (the `--force` ask rule below
   is written to match every form). The allow rules don't cover:
   - the `PYTHONPATH=src python3 -m lrh.cli.main` form that Decision 2
     uses inside an LRH checkout;
   - the plugin launcher from `WI-PLUGIN-BUNDLED-CLI`. It runs as
     `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/lrh_cli.py`, whose path is
     absolute and contains the account ID in cloud. claude.ai's skills
     guide warns that a wildcard before such a path approves more than
     intended. That route is pre-approved instead by `lrh-export-claude`'s
     own `allowed-tools`, if the probe confirms it.

   Also state the snippet's other limits:
   - Its allow rules apply only once the repository is trusted. A hosted
     cloud session starts without workspace trust, so it doesn't apply
     them (`cloud-environments.md`, What carries over from your setup).
     It does apply the `ask` rule for `--force`.
   - Write the `ask` rule so it matches the plugin launcher form as well
     as `lrh conversation …`. Step 1 also turns off argparse
     abbreviations, so `--forc` can't slip past it. For example
     `Bash(*export-claude-session*--force*)`. A rule scoped to the
     `lrh conversation …` prefix wouldn't match
     `python3 -I <path>/lrh_cli.py conversation export-claude-session … --force`.
     Auto mode drops wildcard-led allow rules, not ask rules
     (`permission-modes.md`).
   - On Team and Enterprise plans, an Owner can put the same allow rules
     in server-managed settings, which do reach cloud sessions
     (`cloud-environments.md`, `server-managed-settings.md`).
   - Multi-repo cloud sessions, and cloud threads in a project, apply
     none of a repo's `.claude/settings.json` permission rules
     (`settings.md`, Settings in cloud sessions).
4. If the probe showed that a project skill's or the plugin skill's
   `allowed-tools` grant runs an `lrh conversation` command without a
   denial in a hosted cloud session, add `allowed-tools` to
   `src/lrh/skills/lrh-export-claude/SKILL.md` for exactly
   `lrh conversation current-claude-session-id *`,
   `lrh conversation export-claude-session *` and
   `lrh conversation inspect-export *`.
   - A project-installed copy (`lrh skills install` into the client's
     `.claude/skills/`) and the plugin copy both carry them.
   - Keep the `--force` and model-initiated confirmation gates unchanged.
     Document that the grant covers only a user-typed invocation without
     `--force`, and that in auto mode the classifier may still review the
     commands.
   - Keep the rules out of the Codex (`.agents`) and Antigravity
     (`.gemini`) copies, whose renderers copy frontmatter unchanged: strip
     `allowed-tools` for those targets with a test, or record per client
     why the rules are harmless. `WI-PLUGIN-BUNDLED-CLI` later adds the
     launcher rules beside these and reuses the stripping.
   - If no grant held in cloud, add no rules, and say in the docs that a
     hosted cloud session on a personal account has no pre-approval for
     these commands; an organization can use server-managed allow rules.
5. Optional, decided at implementation time: have `/lrh-config-skills`
   offer to add the snippet, behind a confirm gate that shows the exact
   diff.
6. Regenerate rendered skill copies and the plugin tree.

## Non-Goals

- Do not change the Codex or Antigravity exporters or skills.
- Do not add `autoMode` configuration. It isn't read from project settings.
- Do not write any settings file without explicit confirmation.

## Acceptance Criteria

- New directories are 0700 under umask 022, as shown by a test, and the file
  stays 0600.
- Step 4 has no subshell.
- The snippet and its limits are documented, including which command forms
  it covers, that the plugin launcher isn't one of them, and that a hosted
  cloud session doesn't apply its allow rules.
- `lrh-export-claude` carries the three `lrh conversation …` rules only if
  the probe showed a skill grant holds in cloud, and the Codex and
  Antigravity copies don't carry them.
- `lrh validate`, `scripts/test`, `scripts/lint` and
  `scripts/format --check --diff` pass.

## Validation

- `scripts/version tools`
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `lrh skills check --target claude --local`

## Risk Notes

- Changing directory creation affects the shared archive layout. Only newly
  created directories should change; existing directories must not be
  chmodded.
- An allow rule for `export-claude-session *` also allows `--out` anywhere.
  The skill's own gates still govern `--force` and exports the model starts
  on its own, and the `ask` rule adds a harness-level checkpoint for
  `--force`. "Anywhere" includes a path inside the repository working tree,
  where a later commit could pick up the export. Only the skill's text
  guards against that, so the documented snippet must say so.
- A skill's `allowed-tools` rule for `export-claude-session *` also
  matches `--force`. A `--force` run always follows a confirmation, which
  clears the grant, and the repository's `ask` rule still prompts where one
  exists, including in hosted cloud sessions.
- In auto mode the classifier can still block a command that a skill's
  `allowed-tools` lists (`skills.md`), so the cloud rules may remove a
  prompt without preventing a denial. The CLI and skill changes are worth
  keeping either way.

# Use LRH with AI Agent Assistants

## Purpose

Use this guide to set up and operate Logical Robotics Harness (LRH) skills across different AI agent assistants, including **Claude Code**, the **Codex App**, **Google Antigravity**, **ChatGPT Online**, and **Claude Code cloud sessions** on claude.ai.

LRH maintains a single canonical skill source (`src/lrh/skills/`) that can be rendered or discovered across multiple agent environments.

## Prerequisites

- LRH installed so the `lrh` command is available.
- An LRH-managed project repository (or a repository configured with
  `project/agent_skills.yaml`). Use the `/lrh-config-skills` LRH skill to
  set this file up without hand-editing YAML (`lrh agent-skills status`
  inspects the current resolved defaults but does not write the file) —
  see the
  [agent skills config schema](../reference/schemas/agent-skills-config.md).

## Agent Assistant Setup & Usage Patterns

```
                               CANONICAL SOURCE
                              (src/lrh/skills/*)
                                      │
           ┌──────────────────────────┼──────────────────────────┐
           ▼                          ▼                          ▼
    CLAUDE CODE                   CODEX APP                 ANTIGRAVITY
 (~/.claude/skills/)          (~/.agents/skills/)    (~/.gemini/.../lrh/)
```

---

### 1. Claude Code

Claude Code discovers skills placed in its local filesystem skills directories (`~/.claude/skills/` or `./.claude/skills/`).

#### Installation
To install or update LRH skills for Claude Code:

```bash
# Global user-scope install (~/.claude/skills/)
lrh skills install --target claude

# Project-scope install (./.claude/skills/)
lrh skills install --local --target claude
```

#### Usage in Session
Once installed, Claude Code automatically indexes skills. You can trigger them via slash commands (e.g., `/lrh-work-item`, `/lrh-implement`, `/lrh-land`) or ask Claude to execute a workflow step.

---

### 2. Codex App

Codex discovers Agent Skills located in `.agents/skills/` (user-scope `~/.agents/skills/` or project-scope `./.agents/skills/`).

#### Installation
LRH renders skills for Codex by stripping Claude-only frontmatter (e.g. `argument-hint`) and translating invocation rules into a sibling `agents/openai.yaml` file:

```bash
# Global user-scope install (~/.agents/skills/)
lrh skills install --target codex

# Project-scope install (./.agents/skills/)
lrh skills install --local --target codex
```

Check whether the rendered Codex install is current:

```bash
lrh skills status --scope user --target codex
lrh skills status --scope project --target codex
```

Project scope changes where LRH writes the rendered skills; it does not, by
itself, change which source tree LRH copies from. LRH maintainers checking this
repository's canonical source checkout should add `--source current-repo`, or
set the equivalent source default in `project/agent_skills.yaml`.

Restart Codex after creating `~/.agents/skills/` for the first time or after
updating global Codex skills so the app re-discovers the installed skills.

Use global installs when you want skills to appear across unrelated repositories
or worktrees. Use project-scope installs when you want a checkout-specific
destination; combine project scope with `--source current-repo` or repo config
when the installed copy should reflect that checkout's current source.

#### Usage in Session
Once Codex discovers the skills, invoke LRH workflows by naming the skill
directly, such as `lrh-work-item`, `lrh-implement`, or `lrh-land`. The rendered
skill prose includes backend-aware execution-record and session-transcript
guidance for Codex app sessions.

#### Multi-Target Install
To update skills for Claude Code, Codex, and Antigravity simultaneously:

```bash
lrh skills install --target all
```

---

### 3. Google Antigravity

Antigravity supports both **Direct In-Repo Discovery** (zero-install via project rules) and **Native Plugin Installation**.

#### Pattern A: Direct In-Repo Discovery (Zero-Install / Rules-Based)
Antigravity automatically loads workspace `AGENTS.md` and user-level `~/.gemini/GEMINI.md` files as system rules (`<user_rules>`).

*Note on Skill Discovery*: In downstream repositories where LRH is installed as a package, agent skills live in project-local skills directories (installed via `lrh skills install --local`) or in the repository's source tree. Direct in-repo discovery reads these local skill files when present in the workspace.

1. **Project-Wide Rules (`AGENTS.md`)**: Add the following directive to your project's `AGENTS.md`:
   ```markdown
   ## Agent Skill Rules
   When asked to perform workflow tasks (e.g. lrh-work-item, lrh-implement, lrh-land), inspect and read the corresponding `SKILL.md` in `.claude/skills/`, `.agents/skills/`, `.gemini/plugins/lrh/skills/`, or `src/*/skills/` before proceeding.
   ```

2. **Global Rules (`~/.gemini/GEMINI.md`)**: To enable this discovery across all repositories on your system, add to `~/.gemini/GEMINI.md`:
   ```markdown
   # Global Agent Skill Rules
   If the current workspace contains an `src/*/skills/`, `.claude/skills/`, `.agents/skills/`, or `.gemini/plugins/lrh/skills/` directory, actively discover and utilize those skills by inspecting their `SKILL.md` files.
   ```

#### Pattern B: Native Plugin Installation
For ambient prompt indexing via plugin manifests (`plugin.json`), install the
Antigravity target:

```bash
# Global user-scope install (~/.gemini/config/plugins/lrh/)
lrh skills install --target antigravity

# Project-scope install (./.gemini/plugins/lrh/)
lrh skills install --local --target antigravity
```

This renders skills to `~/.gemini/config/plugins/lrh/skills/` or
`./.gemini/plugins/lrh/skills/` alongside a generated `plugin.json` at the
plugin root. The Antigravity renderer strips Claude-only frontmatter such as
`disable-model-invocation` and `argument-hint`.

Use the global Antigravity install when you want LRH skills available across
worktrees. Project-scope installs are intentionally checkout-local, so another
worktree will not see them unless it also has a project-scope install or the
global plugin is installed.

---

### 4. ChatGPT Online

ChatGPT online is a **hosted** assistant: there is no local skills directory to
install into, so `chatgpt` is not an `lrh skills install` target. Instead,
export upload bundles and upload them to ChatGPT yourself.

#### Export
Export one deterministic ZIP per skill into a directory of your choice:

```bash
# Export the default set (all public skills except manual-only ones)
lrh skills export --target chatgpt --out ./chatgpt-skills

# Export specific skills; repeat --skill as needed
lrh skills export --target chatgpt --out ./chatgpt-skills --skill lrh-design --skill lrh-work-item
```

Each `<skill-name>.zip` contains exactly one top-level `<skill-name>/` folder
with `SKILL.md` plus any `references/`, `scripts/`, and `assets/` from the
canonical source. `--source` works as it does for `install`. The export never
modifies canonical sources or local Claude, Codex, or Antigravity installs, and
the bundles are generated outputs, not a new source of truth.

#### Upload and Invocation
Upload each ZIP through ChatGPT's skills upload flow; see OpenAI's
[Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
help article for the current steps. Once uploaded, invoke a skill explicitly
with `@skill-name` (for example `@lrh-design`), or let ChatGPT select it
automatically when your request matches the skill's `description`.

#### What changes in the bundle
- Frontmatter is reduced to portable fields (`name`, `description`, `license`,
  `compatibility`, `metadata`); agent-specific keys such as `argument-hint` are
  dropped and reported.
- `when_to_use` guidance is kept. When it fits, it is appended to the
  `description` (within the 1024-character limit), so it still steers automatic
  selection. When it does not fit, the `description` is left as is and the
  guidance becomes a generated `## When to use` section after the skill's
  title, with a notice.
- Codex metadata (`agents/`) is not bundled.
- Existing skill instructions are exported unchanged; the generated
  `## When to use` section is the only addition.

#### Capability limits
Skill instructions do not grant tools. Most LRH workflows run local `git`, the
GitHub `gh` CLI, the `lrh` CLI, or other shell commands against your
repository. ChatGPT online may run commands in its own hosted environment, but
it cannot run them against your local repository or machine. The export reports
these as notices rather than rewriting the
workflow; such skills remain useful for planning and drafting, but steps that
need local tools must be carried out elsewhere. Instruction-centric skills such
as `lrh-design`, `lrh-proposal`, and `lrh-work-item` are the best fit.

Manual-only skills (`lrh-land`, `lrh-execute`, `lrh-confirm-fixes`,
`lrh-self-review`, `lrh-export-codex`) are left out of the default export.
ChatGPT has no known equivalent of their explicit-only invocation policy, so an
uploaded copy could be selected automatically. Export one only by naming it
with `--skill`, which also prints a manual-only notice.

The export checks the upload limits documented by the OpenAI Skills API guide
(50 MB per ZIP, 500 files, 25 MB per uncompressed file); ChatGPT's own limits
may differ.

#### Updating
Bundles do not update themselves. When canonical skills change (for example
after upgrading LRH), re-run `lrh skills export` and re-upload the changed
bundles. On the same machine and toolchain, identical sources produce
byte-identical ZIPs, so an unchanged file means an unchanged skill.

---

### 5. Claude Code Cloud Sessions (claude.ai)

Claude Code cloud sessions (claude.ai/code) do not read `~/.claude/skills/`,
and they do not install plugins declared in a repository's
`.claude/settings.json`. They load the skills committed to the cloned
repository plus what is enabled on your claude.ai account. A cloud session on
a repository without committed LRH skills has none, so LRH publishes its
skills as a Claude plugin marketplace instead.

#### The committed marketplace
The LRH repository commits a marketplace at its root:
`.claude-plugin/marketplace.json` lists one plugin, `lrh`, at `plugins/lrh/`.
It is generated from `src/lrh/skills/` and regenerated whenever a skill
changes:

```bash
lrh skills export --target claude-plugin --source current-repo --out .
```

A packaging test fails when the committed tree no longer matches the
canonical source. The plugin carries every LRH skill with its Claude
frontmatter unchanged, so a skill marked `disable-model-invocation: true`
(today the deprecated stubs `lrh-antigravity-export`, `lrh-codex-export`, and
`lrh-codex-session`) stays manual-only. Skills that are manual-only only
through Codex's `agents/openai.yaml` policy, such as `lrh-land` and
`lrh-execute`, are not: the plugin doesn't include that file, so Claude can
start them on its own, as it can from a local Claude install. See the
[`lrh skills` CLI reference](../reference/cli/skills.md#claude-plugin---target-claude-plugin)
for exactly what the export writes.

#### Add the marketplace on claude.ai
1. In claude.ai, open **Customize > Plugins** and add a marketplace from
   GitHub: `xenotaur/logical_robotics_harness`.
2. Turn on **Sync automatically** when the add flow offers it, so the plugin
   follows the repository's default branch. On a personal account it was a
   step in the add flow, and the flow may ask for the repository a second
   time. In our test the plugin's page had no separate sync button afterward
   (see "Updating" below for the update action Anthropic describes).
3. Enable the `lrh` plugin. It then appears under "From marketplaces you
   added", with every LRH skill listed.

Menu names may change; Anthropic's plugin documentation is authoritative.
claude.ai's own limits apply to the plugin (5,000 files and 200 MB), and the
export checks them.

#### Use it in a cloud session
Start a new session at claude.ai/code, or a cloud session from the Claude
desktop app. Plugin skills are namespaced by plugin, so LRH skills appear as
`lrh:<skill-name>`, for example `/lrh:lrh-design`.

- **Use a session created after you enabled the plugin.** In testing, a
  cloud session got your account's plugins when it was created, and resuming
  an older session did not add them; Anthropic's documentation doesn't
  cover this for cloud sessions. A desktop-started cloud session created
  before the plugin existed, and resumed since, had your account skills
  (those do refresh) but no plugins at all: `claude plugin list` reported
  "No plugins installed". A new session on the same repository and
  environment had the `lrh:` skills at once. `/reload-plugins` is refused
  in cloud sessions ("isn't available over a remote connection"), so there
  is no in-place refresh: start a new session.
- **Type the prefixed name.** In a cloud session only `/lrh:lrh-design`
  runs the plugin skill. The short `/lrh-design` is not a command there,
  even though the composer offers the prefixed name as a completion. In a
  session on a repository that commits LRH skills, both names are listed;
  `/lrh-design` should run the repository's copy, as project skills do, but
  that was not tried in the cloud test.
- **The composer lists plugin skills only after the session starts.** Before
  the first message, typing `/lrh:` shows nothing. To check that the plugin
  is enabled before then, type `/skills`, which opens a list of your skills
  including the plugin's. Once the session is running, `/lrh:` autocompletes
  with descriptions.
- **To check what loaded**, ask Claude in the session to run
  `claude plugin list`. The plugin shows as `lrh@synced` with status loaded.
  Anthropic's
  [cloud-session docs](https://code.claude.com/docs/en/claude-code-on-the-web.md)
  list `/plugin` among the terminal-only commands that aren't available
  there.
- **Manual-only skills** (today the deprecated stubs
  `lrh-antigravity-export`, `lrh-codex-export`, and `lrh-codex-session`) are
  left out of Claude's skill list, as intended. Use their replacements,
  `/lrh:lrh-export-antigravity`, `/lrh:lrh-export-codex`, and
  `/lrh:lrh-session-id-codex`.

What is known so far, from a probe on 2026-10-26 and a test of this
marketplace on 2026-11-06, both on a personal claude.ai account:

- The plugin loads in cloud sessions with and without a repository attached.
  Anthropic's documentation lists only Cowork and terminal sessions for
  synced plugins, so this behavior is real but undocumented, and could
  change.
- In a session on the LRH repository itself, the committed
  `.claude/skills/lrh-*` copies and the plugin's `lrh:*` copies both load,
  under different names. The doubled list can exceed Claude Code's skill-listing budget, which then drops
  descriptions and makes Claude less likely to pick a skill on its own.
- Skill texts cite `src/lrh/skills/_shared/` files by repository path. Those
  files aren't in the plugin, but no skill needs them to run: each citation
  either has an inlined copy in the plugin (in the same skill, or in
  `lrh-land`'s references for `chain-defaults.md`) or is a background pointer
  only.
- Whether a personally added marketplace re-syncs on every push is untested.

#### Install the `lrh` CLI in the cloud environment
Skill instructions do not install tools. Most LRH workflows run the `lrh`
CLI, and many also run `git` and the GitHub `gh` CLI. Install `lrh` in the
cloud environment's setup script, for example:

```bash
pip install "git+https://github.com/xenotaur/logical_robotics_harness.git"
```

Without it, instruction-centric skills such as `lrh-design`, `lrh-proposal`,
and `lrh-work-item` still help with planning and drafting, but steps that call
`lrh` fail.

#### Updating
Every merge to `main` that changes a skill also changes the committed plugin.
The plugin has no `version` to pin it, so with Sync automatically on, a
change can reach cloud sessions as soon as it merges, broken skills included;
the packaging test and `claude plugin validate` are the guard. claude.ai's
plugin page labels it `v1` (inside a session, `claude plugin list` reports
"Version: unknown"); whether later syncs change that label is not yet
confirmed.

In testing, a cloud session got the plugin as claude.ai had synced it when
the session was created, and resuming an older session did not add a plugin
enabled later. Picking up a later change to an already-enabled plugin has
not been tried. `/reload-plugins` is not available in cloud sessions, so
starting a new session after claude.ai has synced a change is the expected
way to get it.
`/reload-skills` works there, but whether it picks up a plugin change is
untested. The plugin's page under **Customize > Plugins** shows when it was
last updated. Anthropic's
[plugin overview](https://claude.com/docs/plugins/overview) also describes a
**Check for updates** action for a marketplace you added. Our test didn't
look for it, so where it appears in the current UI is unconfirmed.

---

### 6. Extending for Other Assistants

Because LRH decouples canonical skill sources (`src/lrh/skills/`) from
target-rendered copies, new assistants can be added cleanly: local assistants
that discover skills on disk get an `lrh skills install --target <name>`
target, while hosted assistants get an `lrh skills export --target <name>`
target.

---

## Related Documentation

- [LRH skills](../reference/skills.md) — complete register of every skill, its invocation tier, and its argument.
- [Keep skills up to date](keep-skills-up-to-date.md) — check status, diffs, and force-updates.
- [`lrh skills` CLI reference](../reference/cli/skills.md) — exact command behavior and target paths.
- [Agent skills config reference](../reference/schemas/agent-skills-config.md) — repository-local configuration schema (`project/agent_skills.yaml`).
- [Antigravity Interoperability Decision](../../project/memory/decisions/DEC-AGENT-SKILL-INTEROPERABILITY-ANTIGRAVITY.md) — architectural decision record.

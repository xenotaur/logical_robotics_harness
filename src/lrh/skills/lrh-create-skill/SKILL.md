---
name: lrh-create-skill
description: >
  Create a new project-local Claude Code skill following the LRH pattern.
  Use when the user wants to add a skill to this project, automate a
  recurring workflow, capture domain knowledge for reuse, or asks
  "can we make a skill for X?" Produces SKILL.md and references/ under
  src/lrh/skills/<name>/, renders it into the .claude/, .agents/, and
  .gemini/ install targets, and adds an index entry to CLAUDE.md.
when_to_use: >
  Invoke when the user wants to add a project-local skill, automate a
  recurring workflow as a skill, capture domain knowledge for reuse, or
  explicitly asks "can we make a skill for X?" Do not invoke when the
  user is only discussing, reading, or asking about existing skills. The
  Step 4 confirm-before-write gate is the write-protection regardless of
  invocation route.
argument-hint: [skill-name]
---

# lrh-create-skill Skill

This skill creates a new project-local Claude Code skill following LRH
conventions: structured frontmatter, numbered execution steps, domain
knowledge in `references/`, a quality checklist, and a mandatory
confirm-before-write gate. All output is shown to the user for review
before any files are written.

---

## Inputs

The user provides a skill name as the argument to `/lrh-create-skill`. Example:

```
/lrh-create-skill lrh-work-item
```

The name must be kebab-case (lowercase letters, digits, and hyphens only).
If the name is not provided, ask for it before proceeding.

---

## Reference Knowledge

Load these before running any step:

1. **`references/lrh-skill-pattern.md`** — LRH skill structure pattern:
   required frontmatter, recommended body sections, size constraints,
   `disable-model-invocation` guidance, and the confirm-before-write rule.
   Read this to understand what a well-formed LRH skill looks like.

2. **`references/frontmatter-guide.md`** — Official SKILL.md frontmatter
   field reference. Read this to know which fields are valid, their types,
   and their constraints (especially the 1024-character description limit).

3. **`references/worked-example.md`** — The `new-scenario` skill from the
   prosoc project, annotated as a reference implementation. Read this to
   see how the LRH pattern applies in a real skill.

---

## Execution Steps
### Restricted network recovery

For local-only work—file reads and edits, local Git inspection, parsing,
formatting, linting, tests, and `lrh validate`—use normal execution. For
commands contacting GitHub or a remote Git server, use this bounded procedure:

1. Confirm the absolute project root with `git rev-parse --show-toplevel` and
   `pwd`, and preserve the short, redacted error category.
2. For a read-only or otherwise idempotent remote command that failed because
   of DNS, HTTPS, or sandbox networking, request approved network execution
   and retry that exact command once.
3. For a mutating remote command, do not blindly retry: first reconcile remote
   state to determine whether the request was accepted (for example, check
   whether the PR or ref already exists). Retry only when the evidence shows
   that no mutation was accepted; otherwise report the resulting state.
4. If approval is unavailable, reconciliation is inconclusive, or the bounded
   retry fails, report a blocker rather than looping, broadening the command,
   or silently substituting `--no-remote`.

Do not refresh, replace, expose, or reauthorize credentials for DNS,
connection, or sandbox-policy failures. Diagnose authentication separately
only after the execution path can reach GitHub. The canonical maintainer
procedure is `src/lrh/skills/_shared/github-network-execution.md`; this
section is self-contained for installed client skills.


Work through these steps in order. Do not skip the confirmation gate (Step 4).

### 1. Check for existing skill

List `.claude/skills/` to see whether `<name>/` already exists.

If the directory exists:
- Report this to the user.
- Ask whether to overwrite, extend, or abort.
- Do not silently overwrite existing work.

If `.claude/skills/` does not exist, note that it will be created and that
a Claude Code session restart will be needed to discover skills in the
current session.

### 2. Interview

Ask the user these five questions. Collect all answers before proceeding.

1. **Purpose:** What should this skill do? Describe it in one sentence
   suitable for the frontmatter `description` field.

2. **Invocation:** Should Claude invoke this skill automatically when
   relevant keywords appear in conversation, or should auto-triggering be
   narrowed? Most skills, including ones that write files, should stay
   model-invocable — narrow the auto-trigger surface with a `when_to_use`
   field and rely on an explicit confirm-before-write gate inside the
   skill's own steps for write-protection (see
   `references/lrh-skill-pattern.md`'s "When to use
   `disable-model-invocation: true`" section — reserve that flag for a
   specific, confirmed gap the confirm-gate pattern doesn't cover, not as
   a default for "explicit intent only").

3. **Arguments:** What arguments does the user pass when invoking the skill?
   Include a usage example.

4. **Reference knowledge:** What domain-specific knowledge should live in
   `references/`? Name each file and describe its purpose. If the skill is
   simple enough to need no references, say so.

5. **Execution context:** Should the skill run inline in the current
   conversation, or in a subagent with an isolated context (`context: fork`)?
   Use `fork` when the skill performs many file reads that would pollute the
   main conversation context.

### 3. Research the project

Read the following before proposing the skill structure:

- `CLAUDE.md` (if it exists) — understand existing conventions and the
  current skills index.
- `.claude/skills/` contents — note naming patterns and any similar skills
  that this new skill should complement or supersede.
- Any project files directly relevant to the skill's domain (e.g., schema
  files, template files, style guides).

Then propose:

- The exact frontmatter (name, description, when_to_use,
  disable-model-invocation only if a specific gap requires it,
  argument-hint, context if needed).
- The body section outline (Inputs, Reference Knowledge, Execution Steps,
  Quality Checklist, What This Skill Does Not Do).
- The list of `references/` files, each with a one-line description of
  its purpose.

Present this proposed structure to the user before writing anything.

### 4. User confirms

Show the user the proposed structure from Step 3 in a readable summary.

Wait for explicit confirmation before writing any files.

If the user redirects or declines, adjust the proposal and show it again.
Do not skip this gate — it is the key LRH addition that prevents
over-specified or incorrectly-scoped skills from being written to disk.

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Write it" · "Revise" · "Stop".

### 5. Create branch from main

```bash
git checkout main && git pull
git checkout -b <branch-name>
```

Branch naming: `<username>/feat/<skill-name>`. Get the username:

```bash
gh api user --jq .login
```

Use the skill name (the argument to `/lrh-create-skill`) as the slug.
Example: `xenotaur/feat/lrh-work-item`

Always use `feat` — skills are deliverables.

### 6. Write files

Re-check that the skill does not already exist on the freshly pulled main —
the Step 1 check may be stale if main advanced since the session started:

```bash
ls -d src/lrh/skills/<name>/ .claude/skills/<name>/ .agents/skills/<name>/ \
  .gemini/plugins/lrh/skills/<name>/ 2>&1
```

If any path exists, stop and report — ask the user to overwrite, extend,
or abort before proceeding.

Create files under `src/lrh/skills/<name>/` first — this is the authoritative
location per CONTRIBUTING.md:

- **`SKILL.md`** — frontmatter from Step 4, body following the LRH pattern
  from `references/lrh-skill-pattern.md`. Each execution step should have
  a numbered heading and concrete instructions. End with a quality checklist
  and a "What This Skill Does Not Do" section.

- **`references/<file>.md`** — one file per reference item from Step 4.
  Keep reference files factual and load-on-demand; do not repeat content
  that is already in `SKILL.md`.

If `src/lrh/skills/<name>/` does not exist, create it.

Then render the new skill into the three committed install targets —
`.claude/skills/<name>/` (byte-identical), `.agents/skills/<name>/` (Codex),
and `.gemini/plugins/lrh/skills/<name>/` (Antigravity) — with the installer.
Do not hand-copy: the Codex and Antigravity renderers rewrite frontmatter.
Run these from the repository root (`--local` and `current-repo` both resolve
from the current directory). Preview first; only the new skill should show as
`would install`:

```bash
lrh skills install --local --target all --source current-repo --dry-run
lrh skills install --local --target all --source current-repo
```

In the LRH repository itself, also regenerate the committed Claude plugin
marketplace (`.claude-plugin/marketplace.json` and `plugins/lrh/`), which the
installer does not touch. Skip this in a repository with no
`.claude-plugin/marketplace.json`:

```bash
lrh skills export --target claude-plugin --source current-repo --out .
```

Verify all targets match `src` with the sync tests (CI runs them too, so a
skill missing from any target fails the PR):

```bash
scripts/test tests/packaging_tests/skills_mirror_sync_test.py
scripts/test tests/packaging_tests/skills_claude_plugin_sync_test.py
```

Without `--force`, the installer never overwrites a skill that differs from
`src`; it prints `warning: <skill> has local modifications — skipped`. If
the warnings name many unrelated skills, first rerun the install with
`PYTHONPATH=$PWD/src`: an `lrh` installed from a different checkout may
render differently, and then nothing is actually out of sync. Then read
which item each remaining warning names:

- **Your own skill.** On a first install of a brand-new skill this cannot
  happen — the existence check above confirmed it had no target directories,
  so the non-forced run installs it. It does happen when the user chose to
  overwrite or extend an existing skill, or when you edit
  `src/lrh/skills/<name>/` again after installing (for example, a Step 7
  frontmatter fix). Regenerate just that skill with the scratch-source recipe
  in CONTRIBUTING.md's "Claude Code skills" section, then re-run the plugin
  export above so `plugins/lrh/` picks up the edit too. That recipe runs with
  `--force`, which also rewrites a stale Antigravity `plugin.json`; if its
  preview lists `plugin.json` too, treat that as the next case and keep the
  rewritten manifest out of your commit.
- **Anything else** — another skill, or the Antigravity `plugin.json`. That
  item is already out of sync, either on your base branch or through an
  uncommitted edit in your working tree. Leave it alone and do not add
  `--force` to the repo-wide command — that would rewrite unrelated items
  into this PR. Revert your own stray edit if that is the cause; otherwise
  report the out-of-sync item so it can be fixed separately. The mirror sync
  test fails until that item is back in sync.

If this repository has no `tests/packaging_tests/skills_mirror_sync_test.py`
or no `lrh skills install` (an older or client checkout), fall back to
copying into `.claude/skills/<name>/` and verifying with
`diff -r src/lrh/skills/<name>/ .claude/skills/<name>/`.

### 7. Validate frontmatter

After writing, check these conditions. Fix any failure before proceeding.

- `name` matches the directory name and is kebab-case.
- `description` is ≤ 1024 characters (count them).
- `when_to_use` reflects the answer from Step 2, narrowing auto-trigger
  surface. `disable-model-invocation` is present only if Step 2 identified
  a specific gap the confirm-before-write gate doesn't cover — absent
  otherwise.
- `argument-hint` is present when the skill takes arguments.
- No unknown keys are present (valid keys: `name`, `description`,
  `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`,
  `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`,
  `context`, `agent`, `hooks`, `paths`, `shell`).

### 8. Update CLAUDE.md

- If `CLAUDE.md` exists: add or update a `## Skills` section with a bullet
  for the new skill: `` - `/<name>` — one-line description ``.
- If `CLAUDE.md` does not exist: create a minimal stub containing only a
  `## Skills` section with the new skill entry. Do not invent other content.

### 9. Commit and open PR

Stage and commit all skill files and the CLAUDE.md update. In the LRH
repository, also stage `plugins/lrh/` (the regenerated plugin):

```bash
git add src/lrh/skills/<name>/ .claude/skills/<name>/ .agents/skills/<name>/ \
  .gemini/plugins/lrh/skills/<name>/ CLAUDE.md
git add plugins/lrh/   # LRH repository only
git commit -m "Add /<name> skill"
git push -u origin <branch-name>
gh pr create --title "Add /<name> skill" --body "..."
```

Include in the PR body: what the skill does, the files created, and a test
plan describing how to verify the skill works after merge.

Note: the skill is not discoverable by Claude Code until the PR is merged
and the session is restarted.

### 10. Report

- What files were created and where.
- What each `references/` file contains and when it will be loaded.
- The PR URL.
- Any caveats or judgment calls made during generation.
- Whether the user would like to invoke `anthropic-skills:skill-creator`
  to evaluate and iterate on the new skill.
- Next steps: run `/lrh-review-response <pr-url>` to address reviewer
  comments (repeat as needed), then `/lrh-confirm-fixes <pr-url>` to verify
  the fixes against the current diff and resolve the review threads before
  merge. This skill creates no execution record itself, but
  `/lrh-review-response` and `/lrh-confirm-fixes` do — so after merging, run
  `/lrh-closeout <pr-url>` to land any records the review rounds created
  (skip it only if the PR merged with no review activity). Then run
  `lrh skills install` to copy the new skill into `~/.claude/skills/` —
  merging alone does not install it.

---

## Gate presentation

**Gate presentation** (`WI-GATE-CONFIRM-RENDERING`; canonical text:
`_shared/gate-presentation.md`). Show each gate in this skill the same way:

- Put the ask at the end of your final top-level message for the turn, after
  the material it asks about. Never leave it inside intermediate tool output,
  a collapsible log or a progress note, and end the turn there.
- Offer the gate's declared valid replies as a structured choice when the
  environment provides one, with the recommended reply first. In the Claude
  desktop app this is the closing next-step box: its question is the gate's
  ask and its buttons are the first replies, as many as the box allows; name
  any others in the closing text. Elsewhere use the environment's own choice
  prompt (for example `AskUserQuestion`), or list the replies in the closing
  text when there is none.
- Always leave a way to stop and ask for guidance: a declared "Stop" or "Not
  now" reply, or the free-text answer the choice allows.
- A reply outside the list is still a reply. Read it under the gate's own
  rules; do not force it into the nearest listed option.

The declared replies change how the ask is shown, not what it covers or who
may answer it.

---

## Quality Checklist

Before reporting completion, verify:

- [ ] Branch created from a fresh `git pull` of main
- [ ] `.claude/skills/<name>/SKILL.md` exists with valid YAML frontmatter
- [ ] `src/lrh/skills/<name>/SKILL.md` exists and is byte-for-byte identical
      to the `.claude/skills/<name>/` copy
- [ ] The skill was rendered into `.agents/skills/<name>/` and
      `.gemini/plugins/lrh/skills/<name>/` by the installer, and
      `scripts/test tests/packaging_tests/skills_mirror_sync_test.py` passes
- [ ] `name` is kebab-case and matches the directory name
- [ ] `description` is ≤ 1024 characters
- [ ] `when_to_use` reflects the intended invocation mode;
      `disable-model-invocation` is present only if a specific,
      confirmed gap requires it (not by default for "explicit intent only")
- [ ] All proposed `references/` files exist and contain substantive content
- [ ] The skill body includes: Inputs, Reference Knowledge, Execution Steps,
      Quality Checklist, What This Skill Does Not Do
- [ ] The confirm-before-write gate (Step 4) was honoured
- [ ] `CLAUDE.md` has been updated with a skills index entry
- [ ] PR opened and URL reported to the user

---

## What This Skill Does Not Do

- Does not evaluate skill quality or run evals — hand off to
  `anthropic-skills:skill-creator` for evaluation and iteration.
- Does not install skills globally to `~/.claude/skills/` — that requires
  `lrh skills install`.
- Does not modify existing skills — only creates new ones.
- Does not create a full `CLAUDE.md` — only adds or updates the `## Skills`
  section; broader project CLAUDE.md content is a separate concern.

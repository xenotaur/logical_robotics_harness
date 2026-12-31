---
name: lrh-config-skills
description: >
  Inspect and set project/agent_skills.yaml install policy (sources,
  targets, scope) for lrh skills install. Presents whether the file
  exists, each editable field's resolved effective value and provenance
  (from-config vs. conventional-default), and install.overwrite's raw
  configured value (read-only, no conventional default) -- all in one
  read, via `lrh agent-skills status` -- before asking anything. May
  create project/agent_skills.yaml from scratch when absent, since no
  other mechanism in the codebase ever creates it. Use instead of
  manually reading the raw YAML and re-deriving
  CLI-over-config-over-default precedence by hand.
when_to_use: >
  Invoke when the user wants to inspect or change this repository's
  lrh skills install defaults -- e.g. "what's our current skills-install
  config", "set the skill source to current-repo for this repo", "make
  codex the default target here". Do not use to change any other project
  config, and do not use it to make install.overwrite editable -- that
  field is display-only in this skill.
argument-hint: "[--project-root <path>]"
disable-model-invocation: false
---

# lrh-config-skills Skill

A thin, CLI-backed skill: `lrh agent-skills status` computes the full
read (see `src/lrh/agent_skills_status.py`), reusing
`src/lrh/skills/installer.py`'s existing `load_agent_skills_config`/
`resolve_agent_skills_install_plan` functions rather than
re-implementing their CLI-over-config-over-default precedence logic;
this skill presents that state and elicits confirmed changes to the 3
editable fields.

The installed CLI and its structured `--format json` output are the
operational authority in every repository. LRH's schema documentation under
`docs/reference/` is an optional maintainer reference and may be absent from
an independent client repository. Do not block a status read or configuration
change because that client-relative path is missing; use
`lrh agent-skills status --help` and the command's actual output to check the
installed capability and version instead.

This is architecture Option C from `WI-SKILLS-LRH-CONFIG-GATES`
(`chain_defaults_status.py` / `lrh chain-defaults status` /
`/lrh-config-gates`), applied here to a different, already-built config
mechanism (`WI-SKILLS-REPO-CONFIG`) that never got a human-facing
status/confirm layer.

---

## Inputs

```
/lrh-config-skills
/lrh-config-skills --project-root <path>
```

`--project-root` defaults to the current directory. There is no other
argument -- this skill always starts from a full status read.

---

## Execution Steps

### Step 1 — Read status

**First decide where this run reads and writes, called `<config-root>`.**
**Do not assume `origin`/`main`** -- unlike `/lrh-land`, this skill is
explicitly meant to run against an arbitrary `<project-root>` (any client repo
`lrh` is installed into), which may use a different remote name or default
branch (`master`, `trunk`, etc.).

Derive the remote, the default branch, the current branch and the project's
path inside the repository:

```bash
REMOTE=$(git -C <project-root> remote | grep -qx origin && echo origin || git -C <project-root> remote | head -1)
DEFAULT_BRANCH=$(git -C <project-root> symbolic-ref "refs/remotes/$REMOTE/HEAD" 2>/dev/null | sed "s@^refs/remotes/$REMOTE/@@")
echo "remote=$REMOTE default=$DEFAULT_BRANCH branch=$(git -C <project-root> branch --show-current) prefix=$(git -C <project-root> rev-parse --show-prefix)"
```

- **Feature branch already tied to an open PR:** the branch is neither empty
  nor the default branch, and this prints a PR, run from `<project-root>` so
  that `gh` asks about that repository:

  ```bash
  cd <project-root> && gh pr list --head <branch> --state open --json number
  ```

  Then `<config-root>` is `<project-root>`. Nothing else changes for this path.
  If the command fails, ask the user which path applies.
- **Otherwise** (the default branch, a detached `HEAD`, or no open PR):
  `<config-root>` is a private detached worktree at the freshly fetched default
  branch, so the status shown, the diff and the pushed file are the same copy.
  The session checkout is never switched and no local branch is created.

If `<project-root>` is not a git repository, the remote or default branch is
empty (`git remote set-head <remote> --auto` fixes a missing `HEAD`), or the
block below fails, read status from `<project-root>`, say that a change cannot
be pushed from here, and ask which remote and branch to use before changing
anything. If the user wants only a local edit, `<config-root>` is
`<project-root>` and nothing is committed or pushed.

Create the worktree. The timestamp keeps the name unique, so a worktree kept
from an earlier declined or failed push never blocks this run:

```bash
tag="config-skills-$(date -u +%Y%m%dT%H%M%SZ)"
wt="$(git -C <project-root> rev-parse --show-toplevel)-closeout-$tag"
git -C <project-root> fetch <remote> <default-branch> --quiet &&
  git -C <project-root> worktree add --detach "$wt" <remote>/<default-branch> &&
  git -C "$wt" rev-parse HEAD > "$(git -C "$wt" rev-parse --git-dir)/lrh-closeout-base-$tag" &&
  echo "tag=$tag worktree=$wt"
```

`<tag>` is the printed tag. `<config-root>` is the printed worktree path, or
`<worktree>/<prefix>` when the printed prefix is not empty. Write them out
literally; shell variables do not carry between calls. **Any stop after this
point** first removes the worktree if nothing was committed (Step 5), or
reports its path and commit SHA if something was.

If `project/agent_skills.yaml` is untracked in `<project-root>` and absent
from `<config-root>`, copy it there, so its existing keys are preserved, and
leave the original in place until a push is confirmed. If it is untracked in
`<project-root>` and the default branch has its own copy with different
content, stop and report; with the same content, carry on with the worktree
copy.

```bash
lrh agent-skills status --project-root <config-root> --format json
```

Say which copy was read.

Parse the structured output. Do not read `project/agent_skills.yaml`
directly or re-derive CLI-over-config-over-default precedence by hand --
`compute_status` already computed all of this in one read
(`src/lrh/agent_skills_status.py`), reusing `installer.py`'s own
functions rather than duplicating their logic.

### Step 2 — Present the full status table

<!-- GATE-DEFINITION -->
Before asking anything, show one table covering the entire status read:

- **Whether `project/agent_skills.yaml` exists** (`profile_exists`).
- **Editable fields** (`sources`, `targets`, `scope`): each field's
  effective resolved value and its provenance -- `from-config` (the file
  supplied this value) or `conventional-default` (no file, or the file
  didn't set this key).
- **Read-only field** (`install_overwrite`): its raw configured value, or
  `null`/`None` meaning "not set." Label this explicitly as read-only and
  explain why the installed CLI exposes no conventional default for this
  field (unlike the other three), and `installer.py`'s data model doesn't
  expose a resolved value for it -- only its raw configured value is ever
  shown, never an effective value. If an LRH maintainer schema reference is
  available, it may provide additional explanation, but its absence in an
  independent client repository must not block the status read.
  Never present this as something the user can change here.

This presentation itself is not a question -- it is shown in full before
Step 3 asks anything, matching the "propose, then confirm" shape every
other gate in this codebase follows.
<!-- /GATE-DEFINITION -->

### Step 3 — Offer field-value changes (its own confirm)

Ask the user whether they want to change any of the 3 editable fields
(`sources`, `targets`, `scope`). If not, remove any private worktree this run
created (Step 5) and stop -- there is nothing else this skill does.

If yes, collect the desired new value(s). Valid values (also documented in
the optional LRH schema reference) are:

- `sources`: exactly one of `lrh-package`, `current-repo`, or a
  filesystem path
- `targets`: `all`, or one or more of `claude`, `codex`, `antigravity`
- `scope`: `user` or `project`

`install.overwrite` is never offered here or anywhere else in this
skill -- it is display-only (Step 2). A human who wants to set it edits
`project/agent_skills.yaml` by hand.

<!-- GATE-DEFINITION -->
**Confirm gate.** Show the proposed diff (old value → new value, per
field, or "creating project/agent_skills.yaml" if it doesn't exist yet)
and wait for explicit confirmation before writing anything. Never write
`project/agent_skills.yaml` on an inferred or assumed "yes."
<!-- /GATE-DEFINITION -->

Once confirmed, first check the session checkout on the private-worktree path:
if `git -C <project-root> status --short --untracked-files=no` shows any
change, stop and report, because the pushed commit would not include it. Then
write `<config-root>/project/agent_skills.yaml` with
only the confirmed field changes. **Always write under `<config-root>`,
never a bare relative path** -- `<config-root>` may differ from the
current directory. If the file does not yet exist, create it fresh with
`schema_version: 1` plus only the confirmed fields -- do not invent
values for fields the user didn't confirm; an omitted field falls back
to its conventional default, which is the behavior reported by the
installed CLI's resolved status output. Consult the optional LRH schema
reference when working in the LRH checkout, but do not require it in a
client repository.
If it already exists, edit only the confirmed keys, leaving everything
else (including any `install.overwrite` value already present)
untouched. Then:

```bash
lrh validate --project-dir <config-root>/project
```

(`lrh validate` takes `--project-dir`, not `--project-root` -- point it
at `<config-root>/project`, not the bare repo root.)

**`lrh validate` does not load or check `project/agent_skills.yaml` at
all** -- it validates work items and other control artifacts
(`src/lrh/control/validator.py`), never the agent-skills config. A
malformed edit here (e.g. `sources` written as a bare string instead of
a one-item list) would pass `lrh validate` with 0 errors and only fail
later, at the next `lrh skills install`. Re-run the actual status read
to confirm the file this skill just wrote still parses and resolves as
intended, before committing:

```bash
lrh agent-skills status --project-root <config-root> --format json
```

If this raises an error, the edit was malformed -- fix it and re-run
both checks before proceeding to Step 4's commit. If it succeeds, confirm
the printed effective values match what was just confirmed in Step 3.

**Valid replies** (Step 3 gate; shown per Gate presentation below):
"Apply change" · "Keep as is".

### Step 4 — Commit and push

**Feature-branch path** (a branch already tied to an open PR): commit and push
as an additional commit to that branch -- `git -C <project-root> add ...`,
`git -C <project-root> commit ...`, `git -C <project-root> push`.

**Private-worktree path:** pushing directly to the default branch always
requires its own explicit confirmation, even for a small change -- this is a
standing project constraint, not specific to this skill. Follow
`lrh-closeout/references/closeout-private-worktree.md` Steps D to H from inside
the worktree, with `<remote>` and `<default-branch>` where it says `origin` and
`<base>`, and these differences for a config run:

- **Commit:** stage only `<prefix>project/agent_skills.yaml`, with a message
  such as `chore(config): update agent-skills install policy`.
- **Step D:** that file is the only path allowed; the closeout path set does
  not apply.
- **Step E:** read the protection of the repository behind the remote being
  pushed to, not `gh`'s default repository:

  ```bash
  url=$(git remote get-url --push <remote>)
  gh repo view "$url" --json url --jq .url    # https://<host>/<owner>/<repo>
  ```

  Pass `--hostname <host>` to each `gh api` call and use `<owner>/<repo>` as
  `$repo`. If this cannot be read, including for a remote that is not on
  GitHub, stop and report: no direct push.
- **Step F:** ask before the push. Its "Do not ask the human again" refers to
  closeout's earlier approval and does not apply here. After any rebase, show
  the new SHA and ask again.
- **Step G:** pass `--repo <host>/<owner>/<repo>` to `gh pr create`, with a
  `chore(config): ...` title; there is no PR number to put in it.
- **Step H:** remove the worktree only after the push is confirmed or the pull
  request reads `MERGED`. Before removing it, re-read status from
  `<config-root>` for the report. Run
  `git -C <project-root> worktree remove <worktree>`, without `--force`. When
  the push was declined or failed, keep the worktree and report its path and
  commit SHA; the next run uses a new name.

**An untracked `project/agent_skills.yaml` copied in Step 1.** After a confirmed push (or
once the closeout pull request reads `MERGED`), and only if the original still
has the content you copied:

- `<project-root>` has the default branch checked out: delete the original,
  then fast-forward. If the fast-forward fails, write the pushed file back
  with `git -C <project-root> show <sha>:<prefix>project/agent_skills.yaml` and report it.
- Otherwise: overwrite the original with the pushed content, from the same
  command, so this checkout does not keep the old policy.

```bash
git -C <project-root> fetch <remote> <default-branch> --quiet
git -C <project-root> merge --ff-only <remote>/<default-branch>
```

Run those two commands whenever `<project-root>` has the default branch checked
out, so it carries the pushed file. If the original changed since the copy,
leave it and tell the user.


State the exact commit(s) about to be pushed and wait for explicit
confirmation before the push, whichever path applies.

**Valid replies** (Step 4 push gate; shown per Gate presentation below):
"Push it" · "Not now".

### Step 5 — Report

Report to the user:

- The full status table as it now stands: the last re-read from
  `<config-root>`, taken before any worktree was removed.
- Which fields changed, if any, and whether `project/agent_skills.yaml`
  was created fresh or edited.
- The commit(s) pushed, if any, and the path and commit SHA of any worktree
  left in place.

If this run created a private worktree and committed nothing, remove it: delete
the copy of an untracked file first if Step 1 made one, then
`git -C <project-root> worktree remove <worktree>` without `--force`. If it
refuses, report why.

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

## What This Skill Does Not Do

- Does not change `lrh skills install`'s own precedence or loading logic
  -- `WI-SKILLS-REPO-CONFIG` already built and validated that; this skill
  only adds a read/confirm-write presentation layer on top.
- Does not let `install.overwrite` be edited through this skill at all,
  destructive or not -- it is display-only. A human who wants to set it
  edits `project/agent_skills.yaml` by hand. `--force` for an actual
  destructive install remains CLI-only.
- Does not decide this repo's own `agent_skills.yaml` policy on the
  user's behalf -- every change is proposed and confirmed, never inferred
  or applied by default.
- Does not require the file to already exist -- unlike `/lrh-config-gates`
  and `chain-defaults.yaml` (which is always created by the chain-
  authorization gate's own first-encounter flow), no other mechanism in
  this codebase ever creates `project/agent_skills.yaml`, so this skill
  is the one place a human can bring it into existence.

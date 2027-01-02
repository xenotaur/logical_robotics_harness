---
name: lrh-config-gates
description: >
  Inspect and change the chain-defaults gate policy in
  project/config/chain-defaults.yaml. Presents the 4 human-decidable fields
  (chain_init_confirmation, confirm_fixes_batch, completion_condition,
  stop_work_condition), closeout_with_merge shown read-only, the local
  git-config skip-consent hash's validity, and the gate-definition staleness
  status -- all in one read, via `lrh chain-defaults status` -- before asking
  anything. Field-value changes, the re-confirm of stale gates (which
  re-stamps confirmed_commit and records user-scope installed-target
  fingerprints via `lrh chain-defaults restamp`), and the separate
  skip-consent grant each require their own explicit confirm; a consent
  grant is never bundled into or implied by another confirm. Use instead of
  manually running
  `git config --get`, hashing the file, `lrh chain-defaults check-staleness`,
  and reading the raw YAML across several turns.
when_to_use: >
  Invoke when the user wants to inspect or change chain-authorization gate
  behavior for /lrh-land or /lrh-execute -- e.g. "what's our current gate
  config", "flip confirm_fixes_batch", "grant consent for skip_if_opted_in",
  "clear the stale gates / record the installed-skill fingerprints".
  Do not use to change any other project config, and do not use it to make
  a gate decision on the user's behalf -- every change is presented and
  confirmed, never inferred.
argument-hint: "[--project-root <path>]"
disable-model-invocation: false
---

# lrh-config-gates Skill

A thin, CLI-backed skill: `lrh chain-defaults status` computes the full
read (see `src/lrh/chain_defaults_status.py`); this skill presents it,
elicits confirmed changes to the 4 human-decidable fields, offers a
separately confirmed re-confirm of stale gates (`lrh chain-defaults
restamp`), and separately handles the skip-consent grant -- never two of
these in the same confirm.

This is architecture Option C from the session that filed
`WI-SKILLS-LRH-CONFIG-GATES`: compute in a tested Python module behind a CLI
subcommand, gate on a human confirm in skill prose -- the same pattern
`confirm_fixes_batch.py` / `lrh confirm-fixes check-batch-routine` and
`gate_staleness.py` / `lrh chain-defaults check-staleness` already
established. No ad hoc bash computes gate-relevant state in this skill's
own prose.

---

## Inputs

```
/lrh-config-gates
/lrh-config-gates --project-root <path>
```

`--project-root` defaults to the current directory. There is no other
argument -- this skill always starts from a full status read, never a
pre-selected field.

---

## Execution Steps

### Step 1 — Read status

**First decide where this run reads and writes, called `<config-root>`.**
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
tag="config-gates-$(date -u +%Y%m%dT%H%M%SZ)"
wt="$(git -C <project-root> rev-parse --show-toplevel)-closeout-$tag"
git -C <project-root> fetch <remote> <default-branch> --quiet &&
  git -C <project-root> worktree add --detach "$wt" <remote>/<default-branch> &&
  git -C "$wt" rev-parse HEAD > "$(git -C "$wt" rev-parse --git-dir)/lrh-closeout-base-$tag" &&
  echo "tag=$tag worktree=$wt"
```

`<tag>` is the printed tag. `<config-root>` is the printed worktree path, or
`<worktree>/<prefix>` when the printed prefix is not empty. Write them out
literally; shell variables do not carry between calls. **Any stop after this
point** first removes the worktree if nothing was committed (Step 6), or
reports its path and commit SHA if something was.

If `project/config/chain-defaults.yaml` is untracked in `<project-root>` and
absent from `<config-root>`, copy it there and leave the original in place
until a push is confirmed. If it is untracked in `<project-root>` and the
default branch has its own copy with different content, stop and report; with
the same content, carry on with the worktree copy.

Treat an untracked `project/agent_skills.yaml` in `<project-root>` the same
way, because its targets decide which installed skills the status read and the
re-stamp watch: copy it into `<config-root>` only when it is absent there, and
never commit that copy. If the default branch has its own copy with different
content, stop and report; with the same content, use the worktree copy and copy
nothing.

```bash
lrh chain-defaults status --project-root <config-root> --format json
```

Say which copy was read.

Parse the structured output. Do not read `project/config/chain-defaults.yaml`
directly, run `git config --get`, or hash the file by hand --
`compute_status` already computed all of this in one read
(`src/lrh/chain_defaults_status.py`), and duplicating it in skill-prose bash
is exactly the ad hoc-bash risk this WI was filed to avoid (this session's
own worktree-`.git/` capture bug is the concrete precedent).

If `profile_exists` is `false`, present that plainly: no
`chain-defaults.yaml` exists yet at this project root, so there is nothing
to inspect or change here. Remove a private worktree this run created (Step 6),
then stop -- do not offer to create the file; that is
`/lrh-land`'s or `/lrh-execute`'s own first-encounter propose-and-confirm
flow (`chain-defaults.md`), not this skill's job.

### Step 2 — Present the full status table

<!-- GATE-DEFINITION -->
Before asking anything, show one table covering the entire status read:

- **Human-decidable fields** (`fields`): `chain_init_confirmation`,
  `confirm_fixes_batch`, `completion_condition`, `stop_work_condition`,
  with their current values.
- **Read-only** (`read_only_fields.closeout_with_merge`): labeled
  explicitly as not a user-facing toggle -- per `chain-defaults.md:40-46`,
  it is the shipped, unconditional `/lrh-land` merge+closeout behavior.
  Never present this as something the user can change here.
- **Consent** (`consent`): `stored_hash`, `current_hash`, `valid`,
  `legacy_hash_present`. If `valid` is `false`, state plainly which it is: no
  hash is stored yet, or a stored hash no longer matches the profile's current
  policy values (every field except the confirmation stamp). These are
  different situations even though both read as "not valid." If no hash is
  stored and `legacy_hash_present` is `true`, say that consent granted under
  the earlier file-hash key no longer counts and one regrant (Step 4) is
  needed.
- **Staleness** (`staleness` / `staleness_error`): if `staleness` is
  present, show `stale` and, when `true`, the `files` list verbatim (path
  and reason per file) -- the same "show the actual stale-files payload,
  not a generic note" requirement `chain-defaults.md` states for the
  chain-authorization gate itself. If `staleness` is `null`, show
  `staleness_error` as-is (e.g. "no prior confirmation on record").
- **Installed-target fingerprints** (from the same `files` list): say how
  many watched files are user-scope installed targets (paths qualified like
  `claude:lrh-land/SKILL.md`) and, if any are stale because the fingerprint
  store is missing ("no persisted content fingerprint") or bound to a
  different stamp ("different confirmation stamp"), say so plainly -- that
  is the client-repo case Step 3b clears.
- **Watched installations** (`coverage`): list `watched_installations` and
  `unwatched_installations`, and say that `skip_if_opted_in` never applies to a
  chain started from an unwatched one. `coverage` is `null` in the LRH harness
  repository and when the install targets cannot be resolved; say which.

This presentation itself is not a question -- it is shown in full before
the offer below or Step 3 asks anything, matching the same "propose, then
confirm" shape every other gate in this codebase follows.

**Then offer to bring unwatched installations under watch, as its own
question.** Never combine it with Step 3's, 3b's or 4's ask. Offer each entry
of `unwatched_installations` whose `scope` matches the watched installations'
scope, naming each one's `target` and directory. `project/agent_skills.yaml`
has one `scope` for all targets, so list an entry in the other scope but do not
offer it: changing the scope would stop watching the current installations. If
no entry can be offered, skip the question.

The change goes through `/lrh-config-skills`, which shows and confirms its own
diff; this skill never edits `project/agent_skills.yaml`. That skill sets the
whole `targets` list, so show the full new value here: every currently watched
target plus the ones to add. Naming only the new target would stop watching the
others, including `claude` when it is watched only by default. Say too that
`targets` also sets where `lrh skills install` installs by default.

The LRH Claude plugin cannot be watched, because it is not an installer target.
If this skill was itself loaded from the plugin, say so and do not offer the
plugin; still offer the entries above.
<!-- /GATE-DEFINITION -->

**Valid replies** (Step 2 watch offer; shown per Gate presentation below):
"Add all listed" · "Leave unwatched" · "Stop". A reply that names some of the
offered targets adds only those.

On a reply that adds targets, remove a private worktree this run created
(Step 6), then run `/lrh-config-skills` for `<project-root>` with the full list.
The new targets have no baseline until Step 3b records one, so once that change
has landed on the default branch, start this skill again from Step 1. On "Leave
unwatched", continue to Step 3.

### Step 3 — Offer field-value changes (its own confirm)

Ask the user whether they want to change any of the 4 human-decidable
fields. If not, skip to Step 3b.

If yes, collect the desired new value(s) for one or more of the 4 fields.
Valid values:

- `chain_init_confirmation`: `always_confirm` | `skip_if_opted_in`
- `confirm_fixes_batch`: `always_confirm` | `auto_unless_unusual`
- `completion_condition`, `stop_work_condition`: free-text

<!-- GATE-DEFINITION -->
**Confirm gate.** Show the proposed diff (old value → new value, per
field) and wait for explicit confirmation before writing anything. This is
the same confirm-then-commit-then-push pattern every other config change
this session used -- never write `chain-defaults.yaml` on an inferred or
assumed "yes."

Do not fold a skip-consent grant/regrant into this confirm, even if the
user's reply also mentions consent -- Step 4 is a categorically separate,
explicit action per `chain-defaults.md:117-123`'s two-separate-affirmative-
actions requirement. If the user's reply is ambiguous about whether it
covers both, ask which one(s) they mean rather than inferring the more
permissive reading -- inferring action-authorization from an ambiguous
reply is a documented anti-pattern in this project's own session history.
<!-- /GATE-DEFINITION -->

Once confirmed, first check the session checkout on the private-worktree path:
if `git -C <project-root> status --short --untracked-files=no` shows any
change, stop and report, because the pushed commit would not include it. Then
edit `<config-root>/project/config/chain-defaults.yaml`
with only the confirmed field changes (leave `confirmed_commit`/
`confirmed_at` and `closeout_with_merge` untouched here -- this step never
re-stamps confirmation state or touches the read-only field). **Always
edit the file under `<config-root>`, never a bare relative path** --
`<config-root>` may differ from the current directory, and editing the
wrong clone's file both misses the intended change and can leave a stale
edit behind in whatever directory happens to be current. Then:

```bash
lrh validate --project-dir <config-root>/project
```

(`lrh validate` takes `--project-dir`, not `--project-root` -- point it at
`<config-root>/project`, not the bare repo root.)

Fix any error before proceeding to Step 5's commit.

**Note on `confirmed_commit`/`confirmed_at`:** Step 3 never re-stamps
them. A field-value change made here will show as stale (or, if
`chain_init_confirmation` was just set to `skip_if_opted_in` for the first
time, as no-prior-confirmation) until a human re-confirms -- either live at
the next `/lrh-land`/`/lrh-execute` chain gate, or in Step 3b below once
the change has landed on the default branch.

**Valid replies** (Step 3 gate; shown per Gate presentation below):
"Apply change" · "Keep as is".

### Step 3b — Offer to re-confirm stale gates (its own, separate confirm)

Recommend this step when Step 2 showed `stale: true`; otherwise offer it as
optional, or skip it if the user has no interest. Ask it as its own
question -- never combined with Step 3's or Step 4's ask.

If Step 3 made field changes in this run that are not yet on the default
branch, do not offer this step now: the stamp must cover the values there. Say so, and
tell the user to re-confirm after those changes land.

Before the first `chain-defaults` call in this skill, run the CLI/skill
preflight (`lrh chain-defaults --help` must list `restamp` and
`grant-consent`; see
`lrh-land/references/land-workflow.md`, "CLI/skill preflight"). A stale entry
with category `no_baseline` means no fingerprint was recorded, not that the
file changed. Also read the `coverage` block: a clean result verifies only the
configured targets, and any `unwatched_installations` (e.g. Codex's
`~/.agents/skills`) are not verified until added to `targets:`.

The re-stamp always lands on the default branch through Step 5's
private-worktree path, never on a feature branch: a stamp committed onto a PR
branch would name a commit that is not on the default branch and mix policy
state into an unrelated PR. So, if Step 1 used `<project-root>` as
`<config-root>`, create the private worktree now (Step 1's commands), re-read
status there, and use it for everything below. Check for uncommitted tracked
changes as Step 3 does.

```bash
lrh chain-defaults restamp --project-root <config-root> --dry-run
```

The dry run sees only what the worktree holds. If it reports a project-scope
installed target as missing only because that copy is untracked in
`<project-root>`, stop and report.

Keep the `plan_digest` it prints. The real run below passes it back with
`--expect-digest` and refuses if the plan changed in between (e.g. an
installed file changed), so it can only record what was shown here. The
`confirmed_at` time shown is indicative: the real run stamps the moment it
runs, and the digest deliberately excludes it.

<!-- GATE-DEFINITION -->
**Confirm gate.** Before re-stamping, show:

- The `Stale files being re-confirmed` list from the dry run, verbatim
  (path and reason per file) -- the same payload the chain-authorization
  gate would show (`chain-defaults.md`'s re-stamp condition).
- The fingerprint plan: each user-scope installed target with its
  comparison (`new` / `unchanged` / `changed` / `removed`) and path.
- The new stamp (`confirmed_commit` and `confirmed_at`) and the
  `plan_digest`.
- Plainly: this accepts the **current** gate text of every watched file as
  confirmed. For a `changed` user-scope entry, LRH stores only hashes, so it
  can say the installed content differs but not what changed -- inspect the
  file yourself if that matters.
- Plainly: re-stamping does not change skip consent, which is bound to the
  policy values and not to the stamp. Consent that is valid now stays valid,
  here and in every other clone with these values.

Wait for explicit confirmation before running the re-stamp. A confirm here
covers only the re-stamp -- never the consent grant.
<!-- /GATE-DEFINITION -->

Run, against the private worktree:

```bash
lrh chain-defaults restamp --project-root <config-root> --expect-digest <plan_digest>
```

If it exits 2, report the error verbatim and stop this step -- nothing was
written. That covers an unresolved, missing, or unreadable installed
target, a failed staleness check, an identical stamp, and a plan that no
longer matches the approved digest; in the last case, offer to start this
step again from the dry run. Otherwise commit
the profile change and continue through Step 5's private-worktree path
(including its explicit push confirmation). If the user declines the push, say
plainly that the default branch's profile is unchanged; the fingerprint store
was already written to the clone's git common dir, but it is bound to a stamp
no committed profile carries, so it is ignored (user-scope targets keep
failing closed) until a re-stamp lands. Keep the worktree, report its path and
commit SHA, and skip the rest of this step.

After a confirmed push, re-read status from `<config-root>` before Step 5's
removal of the worktree, and report the staleness result honestly. A re-stamp
needs no regrant. If that read shows `consent.valid: false` and the profile uses
`skip_if_opted_in`, offer Step 4's consent grant after the push is confirmed, or
the pull request is opened, and before the worktree is removed: Step 4 reads the
profile in the worktree, which is the content that was pushed.

**Valid replies** (Step 3b gate; shown per Gate presentation below):
"Re-stamp" · "Not now". This reply never grants skip consent.

### Step 4 — Offer the skip-consent grant (its own, separate confirm)

Ask, as its own distinct question -- never combined with Step 3's ask --
whether the user wants to grant or regrant local skip-consent for
`chain_init_confirmation: skip_if_opted_in`. Skip this step entirely if the
user has no interest in it this run.

**Order:** when this run changed the profile on the private-worktree path, do
Step 5's commit and push first, then ask this, before the worktree is removed.

**`<grant-root>`** is chosen like this:

- this run pushed a profile change, or opened its pull request, from the
  private worktree: `<config-root>`;
- otherwise: `<project-root>` (including the feature-branch path). Read status
  there and show that copy's values before asking.

If `project/config/chain-defaults.yaml` does not exist under `<grant-root>`,
stop this step and say so: the command below would refuse (exit 2, nothing
written). If Step 3b did not run its CLI/skill preflight, run it now: an `lrh`
without `grant-consent` is older than this skill, so stop and say so.

If yes:

<!-- GATE-DEFINITION -->
**Confirm gate.** Before running anything, state plainly:

- This grants consent scoped to **this git clone only** -- shared across
  every worktree of the *same* clone (the common `.git/config`, even when
  `extensions.worktreeConfig` is set -- verified empirically this session),
  but **not** shared with any other, independent clone. Never claim consent
  granted here transferred to a different checkout.
- The command to be run:
  ```bash
  lrh chain-defaults grant-consent --project-root <grant-root>
  ```
  **Always pass `--project-root <grant-root>`, never rely on the current
  directory.** `<grant-root>` may differ
  from the current directory (`<project-root>` is an explicit skill input,
  per Step 1, and the private worktree is elsewhere);
  without the option the command acts on whatever
  clone the current directory happens to be in, which can silently grant
  consent in the wrong clone while leaving the requested `<project-root>`
  clone's consent untouched -- a real P1 finding on this skill's own
  filing PR (`AGENTS.md:24-27`'s "operate on the resolved target, not an
  assumed cwd" principle).
- This binds consent to the **policy values on disk under `<grant-root>`** at
  the moment the command runs: every field except `confirmed_commit` and
  `confirmed_at`. An edit this run made and pushed is covered. A checkout that
  does not carry those values yet reads the consent as not valid until it does.
- A later re-stamp, by this user or a collaborator, keeps this grant valid. So
  does a comment edit. Any other field change invalidates it, and it must then
  be granted again; this skill does not automatically detect and silently
  re-grant that later.

Wait for explicit confirmation before running the command.
<!-- /GATE-DEFINITION -->

Run the confirmed command, then re-read status
(`lrh chain-defaults status --project-root <grant-root> --format json`)
and confirm `consent.valid` is now `true` before reporting success. If it
is not (e.g. the file changed between the confirm and the command), report
the mismatch plainly rather than claiming success -- this is the same
class of self-caught error this session hit and corrected live while
granting consent for `WI-SKILLS-LRH-CONFIG-GATES` itself.

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Grant consent" · "Not now".

### Step 5 — Commit and push (if Step 3 or Step 3b made changes)

Skip this step if neither Step 3 nor Step 3b changed anything (a consent
grant alone, from Step 4, is a local-only git-config write with nothing to
commit). A Step 3b re-stamp always takes the private-worktree path below, even
when the current branch is tied to an open PR.

**Feature-branch path** (Step 3 field changes only, on a branch already tied to
an open PR): commit and push as an additional commit to that branch, same as
any other config change mid-PR -- `git -C <project-root> add ...`,
`git -C <project-root> commit ...`, `git -C <project-root> push`.

**Private-worktree path:** pushing directly to the default branch always
requires its own explicit confirmation, even for a small change -- this is a
standing project constraint, not specific to this skill. Follow
`lrh-closeout/references/closeout-private-worktree.md` Steps D to H from inside
the worktree, with `<remote>` and `<default-branch>` where it says `origin` and
`<base>`, and these differences for a config run:

- **Commit:** stage only `<prefix>project/config/chain-defaults.yaml`, with a
  message such as `chore(config): update chain-defaults gate policy`.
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
  `<config-root>` for the report, do Step 4 if the user wants a consent grant,
  and delete `project/agent_skills.yaml` only if this run copied it in; never
  delete a file the worktree already had. Run
  `git -C <project-root> worktree remove <worktree>`, without `--force`. When
  the push was declined or failed, keep the worktree and report its path and
  commit SHA; the next run uses a new name.

**An untracked `project/config/chain-defaults.yaml` copied in Step 1.** After a confirmed push (or
once the closeout pull request reads `MERGED`), and only if the original still
has the content you copied:

- `<project-root>` has the default branch checked out: delete the original,
  then fast-forward. If the fast-forward fails, write the pushed file back
  with `git -C <project-root> show <sha>:<prefix>project/config/chain-defaults.yaml` and report it.
- Otherwise: overwrite the original with the pushed content, from the same
  command, so this checkout does not keep the old profile.

```bash
git -C <project-root> fetch <remote> <default-branch> --quiet
git -C <project-root> merge --ff-only <remote>/<default-branch>
```

Run those two commands whenever `<project-root>` has the default branch checked
out, so it carries the pushed file. If the original changed since the copy,
leave it and tell the user.


State the exact commit(s) about to be pushed and wait for explicit
confirmation before the push, whichever path applies.

**Valid replies** (Step 5 push gate; shown per Gate presentation below):
"Push it" · "Not now".

### Step 6 — Report

Report to the user:

- The full status table as it now stands: the last re-read from
  `<config-root>`, taken before the worktree was removed.
- Which fields changed, if any (Step 3).
- Whether gates were re-confirmed (Step 3b): the new stamp, the
  fingerprint plan that was recorded, and the resulting staleness.
- Whether consent was granted/regranted, and its resulting validity (Step
  4).
- The commit(s) pushed, if any (Step 5), and the path and commit SHA of any
  worktree left in place.

If this run created a private worktree and committed nothing, remove it: delete
the files Step 1 copied in first (never one the worktree already had), then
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

- Does not create `project/config/chain-defaults.yaml` if it doesn't exist
  -- that is the chain-authorization gate's first-encounter
  propose-and-confirm flow (`chain-defaults.md`), reached from
  `/lrh-land`/`/lrh-execute`, not this skill.
- Does not expose `closeout_with_merge` as a configurable field -- it is
  documented read-only (`chain-defaults.md:40-46`).
- Does not re-stamp `confirmed_commit`/`confirmed_at`, or record
  installed-target fingerprints, outside Step 3b's own confirm -- and only
  ever via `lrh chain-defaults restamp`, which does both as one act. The
  only other sanctioned re-stamp point is a live chain-authorization reply
  at `/lrh-land`/`/lrh-execute` Step 2 (`chain-defaults.md`).
- Does not commit a re-stamp onto a feature or PR branch.
- Does not switch the session checkout or create a local branch.
- Does not bundle the skip-consent grant into the field-value confirm, or
  infer consent-granting intent from an ambiguous reply.
- Does not claim git-config consent transfers across independent clones.
- Does not decide policy on the user's behalf -- every change (field value
  or consent grant) is proposed and confirmed, never inferred or applied
  by default.

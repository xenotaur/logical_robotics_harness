---
name: lrh-steward-start
description: >
  Open a long-lived session-steward run in this Claude Code desktop session:
  turn the maintainer's words into a scope (sessions, folders, repositories
  or the whole machine), show it beside `lrh steward status` (active runs,
  owners, delegations), and after one confirm create the steward store if it
  is missing and run `lrh steward start`. Never opens an overlapping run
  without a separate, explicit yes. It writes only the run record (and a
  missing store); it surveys, archives and messages no session. The next
  steward takes the run over with /lrh-steward-resume.
when_to_use: >
  Use only when the user explicitly asks to start or open a steward run, or
  to make this session the steward for some sessions, folders or
  repositories. Do not use to survey or triage sessions, which needs no run,
  or to take over an existing run (that is /lrh-steward-resume). The Step 4
  confirm gate is the write-protection regardless of invocation route.
argument-hint: "[scope ...]"
---

# lrh-steward-start Skill

Opens a steward run: a record in the private steward store that says which
session is the steward, what it covers, and until when its lease holds
(`PROP-LRH-SESSION-STEWARD` Decisions 3 and 5). A run is for holding a scope
over time or acting on sessions. Looking at sessions needs no run, so don't
open one for a survey or a digest.

All store access goes through `lrh steward`; never edit a store file by hand.

---

## Inputs

```
/lrh-steward-start repository octo/widgets
/lrh-steward-start this folder and the session "Fix the parser"
/lrh-steward-start everything on this machine
```

The scope may be plain words. With none, ask what the run should cover.

Optional `--archive-root PATH` uses another session archive root, such as a
temporary directory for a dry run. When given, add it to **every**
`lrh steward` command below, and to every command the report hands over, so
that a dry run never continues in the real store.

---

## Reference Knowledge

**`docs/reference/cli/steward.md`** (in the LRH repository, when available):
scope kinds, ownership, leases and exit codes. The steps below don't depend
on it.

---

## Execution Steps

### Step 1 — Check the tools

All four must exit 0:

```bash
lrh steward start --help >/dev/null
lrh steward status --help >/dev/null
lrh steward renew --help >/dev/null
lrh steward handover --help >/dev/null
```

If any fails, stop: say that this skill needs an `lrh` with `steward start`,
`status`, `renew` and `handover` (`pip install -U` the LRH package, or
install from the repository with `scripts/develop`), and do nothing else.

### Step 2 — Resolve the steward session and the scope

**This session's id.** Run `/lrh-session-id-claude` with no argument. Turn
its pointer `claude-app:<uuid>` into the app's own form, `local_<uuid>`, and
use that as the steward session id. If it reports `pending`, stop and say
why: a run whose steward is unknown can't be handed over.

**The scope.** Turn the maintainer's words into one or more entries:

| Kind | Value | Example |
|---|---|---|
| `session` | The app session id, `local_<uuid>` | `session:local_<uuid>` |
| `folder` | An absolute path; covers every folder under it | `folder:/path/to/project` |
| `repository` | `owner/name`, exactly as on GitHub | `repository:octo/widgets` |
| `machine` | Always `local`; covers every session here | `machine:local` |

- For a session named by title, find it with the app's `list_sessions` tool
  (often deferred: load it with ToolSearch). It returns 20 rows by default, so
  raise `limit` until the list is complete. Exactly one title must match.
- "This repository" means the one in the current folder's `origin`. Read its
  exact name with `gh repo view "<origin URL>" --json nameWithOwner`, using the
  URL from `git remote get-url origin`: without a URL, `gh` may answer with a
  fork's parent.
- Several entries are fine. Don't widen what was asked: a repository is not
  the machine.
- If a word could mean more than one kind or target, ask which one. Never
  guess a scope.

### Step 3 — Read the current state

```bash
lrh steward status --format json
```

**A missing store is not a failure.** Exit `2` with an error starting
`no steward store at` means there are no runs yet: go to Step 4, and plan to
run `init`. On any other nonzero exit, show the error and stop.

Otherwise, for each `session`, `folder` or `repository` entry, also ask who
owns it now. Pass every fact you know about the target in one call, because a
folder or repository run matches only when that value is given:

```bash
lrh steward status --repository "octo/widgets" --format json
lrh steward status --folder "/path/to/project" --repository "octo/widgets" --format json
```

Work out from the results:

- **Same scope held:** an active run with the same kind and value. Any
  `machine` entry matches any other. `start` will refuse this.
- **Broader runs** covering the target (`owner` or `delegating` in
  `resolution`): once this run opens, they must leave these sessions to it.
- **Narrower active runs** inside the scope: they keep their own sessions,
  and this steward must leave those alone.
- **This session's own open run** (`steward_session` is this session): say
  so. It can be renewed instead of opening a second one.
- **Stale runs** on the same scope: open but expired, so they don't block.
  Say that their steward can no longer renew them once this run opens, and
  that `/lrh-steward-resume` is the way to continue one instead.

### Step 4 — Confirm gate (human gate)

Show, in plain words:

- the scope entries, and what each covers;
- this session's title and id, as the steward;
- what Step 3 found, naming each run by id, scope and steward session, or
  "no other runs";
- whether the store will be created. `init` creates only what is missing and
  leaves existing files as they are;
- that a yes also covers renewing this run's own lease (24 hours) while this
  session works, and nothing else: archiving, messaging or answering a
  session needs its own approval.

Wait for explicit confirmation. If the scope changes, repeat Step 3 and show
this again.

**When the same scope is already held**, the question is different: name the
conflicting run and say that, with two runs on one scope, neither owns its
sessions and neither may act on them. A plain yes does not cover this; go on
only on a reply that clearly accepts the overlap.

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Open the run" · "Change scope" · "Not now". When the same scope is already
held: "Not now" · "Change scope" · "Allow overlap".

### Step 5 — Open the run

Only if Step 3 found no store:

```bash
lrh steward init
```

Show what it created and what it adopted. If it fails, stop.

Then, with one `--scope` per entry:

```bash
lrh steward start --scope "repository:octo/widgets" \
  --steward-session "local_<uuid>" --format json
```

Add `--allow-overlap` only if the maintainer chose "Allow overlap" for the
run this would now overlap.

- **Exit `0`:** continue to Step 6.
- **Exit `1`:** another run took the scope since Step 3. Nothing was opened.
  Show the conflicting run and go back to Step 4 with its overlap question.
  Never retry with `--allow-overlap` on the earlier yes.
- **Any other exit:** show the error and stop.

### Step 6 — Report

Report the run id, the scope, when the lease runs out (`heartbeat_at` plus 24
hours), and any run this one must leave sessions to. Then say how the run
continues:

- while this session works, it renews its lease (no new yes needed):
  `lrh steward renew RUN_ID`. If a renewal is refused, stop acting on the
  scope and tell the maintainer;
- when this session's context grows large, or at the end of a working day, it
  hands over with `/lrh-steward-resume --hand-over RUN_ID`.

End there. Don't start surveying or triaging sessions.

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

- [ ] All four `lrh steward` commands were available, or the skill stopped
- [ ] The steward session id came from `/lrh-session-id-claude`, not a guess
- [ ] Ambiguous scope words were asked about, not guessed
- [ ] The scope and current runs were shown before the one confirm gate
- [ ] A missing store was treated as "no runs yet", and `init` ran only then
- [ ] `--allow-overlap` was used only after a reply that accepted the named
      overlap
- [ ] The report gave the run id, scope, lease end, and how to renew and hand
      over
- [ ] No run id, session id or title was written to any repository

---

## What This Skill Does Not Do

- Does not survey, triage, archive, message, stop or rename any session.
- Does not take over an existing run; use `/lrh-steward-resume`.
- Does not renew the lease on a timer; the steward renews it while it works.
- Does not edit store files by hand or write to any repository.

---
name: lrh-implement
description: >
  Implement an LRH work item or ad-hoc task using the three-phase execution
  session model. Given a work item ID or task description, this skill mints
  a prompt ID, checks idempotence, confirms the implementation plan, creates
  a branch, implements the changes, runs canonical validation, opens a PR,
  and creates a populated execution record. Use when the user wants to execute
  a defined work item (WI-*) or an ad-hoc task in a structured, traceable way.
when_to_use: >
  Invoke when the user wants to execute a defined LRH work item or ad-hoc
  task through the full instruction-and-execution session (branch,
  implement, validate, PR, execution record), or as a link in a
  human-initiated /lrh-execute chain. Do not invoke for exploratory
  discussion of a work item with no request to implement it. The Step 4
  confirm-plan gate is the write-protection regardless of invocation
  route.
argument-hint: "[WI-ID or task description]"
---

# lrh-implement Skill

This skill encodes the **instruction and execution phases** of the three-phase
execution session model for LRH work items and ad-hoc tasks. It picks up where
`/lrh-work-item` leaves off: given a work item ID or task description, it mints
a prompt ID, checks idempotence, confirms the plan, creates a branch, implements
the work, validates, opens a PR, and creates a populated execution record.

---

## Inputs

Provide a work item ID or ad-hoc task description as the argument:

```
/lrh-implement WI-SKILLS-LRH-SETUP
/lrh-implement "update executions README with new optional fields"
```

A `WI-*` ID is the primary input. Free-form text triggers ad-hoc mode, which
uses the `AD_HOC` prompt bucket.

---

## Reference Knowledge

Load these before running any step:

1. **`references/execution-session-reference.md`** — `lrh prompt label` and
   `lrh prompt check-execution` command syntax, branch naming convention,
   execution record field descriptions (`agent`, `instruction_source`,
   `session_transcript`). Read to populate the execution record correctly.

2. **`references/lrh-implement-workflow.md`** — Lifecycle placement,
   relationship to `lrh work-items readiness`, `ready-work-item`, and
   post-implementation closeout. Read to give the user accurate next-step
   guidance.

3. **`references/canonical-validation.md`** — The `scripts/` validation
   command sequence, failure handling, and evidence to record. Read to run
   and report validation correctly.

4. **`references/prior-art-check.md`** — Prior art / build-vs-buy check
   procedure (duplication search + demand search). Used in Step 1.5 to
   validate or perform a prior-art check before implementation begins.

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


<!-- GATE-DEFINITION -->
Work through these steps in order. Do not skip Step 4 (confirm plan).
<!-- /GATE-DEFINITION -->

### Step 1 — Parse input and check readiness

Determine whether the input is a `WI-*` ID or a free-form description.

**Work item input:** locate the file:

```bash
find project/work_items/ -name "<WI-ID>.md"
```

<!-- GATE-DEFINITION -->
If not found, stop and report. If found, run:

```bash
lrh work-items readiness <WI-ID> --format md
```
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
If flagged not prompt-ready, **warn prominently** but allow the user to decide
whether to continue — do not hard-block.

**Ad-hoc input:** summarize the stated goal back to the user and confirm the
understanding before proceeding.
<!-- /GATE-DEFINITION -->

### Step 1.5 — Validate or perform prior-art check

**For work item input:** check whether the work item's `## Problem / Context`
section already contains a prior-art check (duplication search + demand search
verdicts). If it does, note "prior-art check present in WI" and proceed.

**If the work item predates this check or is missing verdicts:**
Run a quick check using `references/prior-art-check.md`:
- **Duplication search** — does something like this already exist in-repo,
  in sibling repos, or as an external library?
- **Demand search** — is there an existing work item, proposal, or backlog
  entry requesting this?

<!-- GATE-DEFINITION -->
**This step is warn-don't-block:** if a prior-art check is absent or a
potential duplicate is found, surface a warning to the user and wait for
acknowledgement before continuing. Do not hard-stop implementation unless
the user directs you to. Record the outcome in the execution record's Result
section (for demand matches) or flag as a warning (for duplication findings).

**For ad-hoc input:** always run a quick prior-art check as above.
<!-- /GATE-DEFINITION -->

### Step 2 — Read and understand the task

**Work item:** read the full file. Identify and summarize:

- Acceptance criteria
- Required Changes (specific files and actions)
- Validation commands (from the `## Validation` bullets)
- Forbidden actions
- Related workstream

<!-- GATE-DEFINITION -->
**Ad-hoc:** the user's description is the spec. Restate it in one paragraph
and wait for confirmation.
<!-- /GATE-DEFINITION -->

### Step 3 — Instruction phase (mint prompt ID + idempotence check)

Run (see `references/execution-session-reference.md` for full syntax):

```bash
lrh prompt label --slug <slug> [--work-item <WI-ID>]
lrh prompt check-execution --prompt-id "<id>" --project-root .
```

<!-- GATE-DEFINITION -->
If `check-execution` reports a `landed` or `in_progress` record, **stop and
report** — do not continue unless the user explicitly asks for a rerun.

Derive the slug from the work item ID (lower-kebab):
`WI-SKILLS-LRH-SETUP` → `wi-skills-lrh-setup`. For ad-hoc, ask the user for
a short slug if one cannot be cleanly derived from the description.
<!-- /GATE-DEFINITION -->

### Step 4 — Confirm plan (human gate)

<!-- GATE-DEFINITION -->
Before touching any files or creating any branches, show the user:

- Task summary (one paragraph)
- Minted prompt ID
- Branch name to be created (see Step 5)
- High-level list of expected file changes
- Validation commands that will be run
- Any readiness warnings from Step 1

**Wait for explicit confirmation.** If the user redirects, adjust and re-show.
Do not proceed past this gate without approval.

**When inlined by `/lrh-execute` with an approved run plan:** do not ask the
same question again merely because this step was reached. Compare the live
Step 4 plan against the approved run plan that `/lrh-execute` presented at
its Step 2 chain gate.

Material fields:

- task summary meaning;
- prompt ID;
- branch name;
- expected file changes;
- validation commands;
- readiness warnings;
- prior-art warnings;
- forbidden actions;
- related workstream.

If every material field matches, record that `/lrh-execute`'s approved run
plan satisfies this Step 4 gate and continue to Step 5 without a second live
reply. If any material field differs, present a structured diff and wait for
explicit confirmation before continuing. This is a divergence-only gate, not
an agent-judged exemption: changed validation commands, added or removed
expected files, a different branch, a different prompt ID, or a newly surfaced
readiness/prior-art warning must fire the gate. Pure formatting or wording
tightening that does not change the meaning of a material field does not.

This special path applies only when `/lrh-execute` invoked this skill with an
approved run plan derived from a static `WI-*` file. Direct `/lrh-implement`
invocation, including free-form ad-hoc descriptions, still uses the normal live
confirmation gate above.
<!-- /GATE-DEFINITION -->

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Approve plan" · "Adjust plan" · "Stop". When `/lrh-execute` already approved the run plan and nothing material diverged, this gate is not shown again.

### Step 5 — Create branch from main

```bash
git checkout main && git pull
```

<!-- GATE-DEFINITION -->
**Work item input:** re-check that the work item file exists on the freshly
pulled `main` — the Step 1 check may be stale if the WI-creation PR had not
merged yet when this session started:

```bash
find project/work_items/ -name "<WI-ID>.md"
```

If not found, stop and warn — the WI-creation PR likely has not merged.
Branching now would silently drop the work item file from the
implementation branch. Ask the user to merge it first (see the "Suggested
next steps" Path 1 in the `/lrh-work-item` reference) before continuing.

**If the user reports the merge happened and asks to continue in this same
session, do not proceed straight to branching.** The `git pull` above ran
before the merge, so local `main` is still stale — re-run both commands
from the top of this step (`git checkout main && git pull`, then the
existence check) before creating the branch. Skipping the re-pull
reproduces the exact silent-omission failure this check exists to catch.
<!-- /GATE-DEFINITION -->

```bash
git checkout -b <branch-name>
```

Branch naming: `<username>/<type>/<slug>`. Get the username:

```bash
gh api user --jq .login
```

Derive the type from the work item's `type` field:

| Work item type | Branch type prefix |
|---|---|
| `deliverable` | `feat` |
| `operation` | `chore` |
| `investigation` | `spike` |
| `evaluation` | `audit` |
| ad-hoc / unknown | `chore` |

Example: `xenotaur/feat/wi-skills-lrh-setup`.

Do not use the `agents/<backend>/<id>` namespace — reserved for future
autonomous backends, not human-driven Claude.app sessions.

### Step 6 — Implement

<!-- GATE-DEFINITION -->
Do the actual work. Read the relevant source files; make the changes described
in the work item's `Required Changes` section. Respect `forbidden_actions`.
Follow `STYLE.md` and `AGENTS.md`. Load only files needed for this specific
task.
<!-- /GATE-DEFINITION -->

This step is intentionally open-ended: the skill sets up the frame; the
executing agent performs the implementation. The work item's acceptance
criteria are the specification.

### Step 7 — Validate

Run the canonical validation sequence (see `references/canonical-validation.md`):

```bash
scripts/version tools
scripts/format --check --diff
scripts/lint
scripts/test
lrh validate
```

Then run any **item-specific validation commands** extracted from the work
item's `## Validation` section in Step 2 (for example `diff -r src/ .claude/`
for skills items, or `python -c "import lrh.skills"` for package checks).

<!-- GATE-DEFINITION -->
If format or lint fails, repair and re-run before continuing. If tests fail,
fix the underlying issue. **Do not create a PR with failing validation.**
Record tool versions and test results for the execution record.
<!-- /GATE-DEFINITION -->

### Step 7.5 — Proactive self-review

Invoke `/lrh-self-review` in diff-mode (no `--pr` argument — no PR exists
yet) on the current branch diff. This is the one proactive trigger point
`PROP-LRH-SELF-REVIEW` Decision 1 defines: a single independent-subagent
pass before the diff is ever pushed, since opening a PR in this repo
auto-triggers bot review within about a minute with no explicit
retrigger — there is no "PR open, bot hasn't looked yet" window, so
independent pre-push review is only possible here, before Step 8's
`gh pr create` runs.

Review any findings the pass surfaces. Because `/lrh-self-review` diff-mode is
report-only by default, apply fixes in this workflow only after independently
verifying that the finding is real and in scope. **Proceed to Step 8 regardless
of what this pass found** — a clean result and a result with verified fixes
applied both continue identically; this step never skips or replaces the PR's
first real bot round (Decision 4). If fixes were applied, re-run Step 7's
validation sequence before continuing.

### Step 8 — Commit and PR

Stage and commit the implementation changes. Include the prompt ID in the
commit message. Push and open a PR:

```bash
gh pr create --title "..." --body "..."
```

Include the prompt ID in the PR body — it is the traceability link between
the PR and the execution record.

### Step 9 — Create execution record

```bash
lrh prompt record-execution \
  --prompt-id "<id>" \
  --work-item <WI-ID or AD_HOC> \
  --slug <slug> \
  --status in_progress \
  --pr <pr-url-from-step-8> \
  --agent "<agent-backend>" \
  --instruction-source "<work-item path or ad-hoc description>" \
  --session-transcript pending \
  --project-root .
```

Pass `--pr` here: the PR already exists (Step 8), and `/lrh-land` Step 1 and
`/lrh-closeout` Step 2 find a PR's execution records by matching
`pr: <pr-url>`. A primary record without it is invisible to both.

Pass the three fields as flags, so the record is complete when it is written.
`--agent` is the execution backend (`claude_app`, `codex_app`, `codex_cloud`,
`antigravity_app`, `manual`, or another named backend). For
`--session-transcript`, pass the backend's `<backend>:<id>` pointer when you
already have it, `pending` when a session exists but its id is not yet known,
or `none` when the backend produced no retrievable transcript. Never pass an
absolute path.
See `references/execution-session-reference.md` for field descriptions.

**Backfill the Step 7.5 diff-mode `_SELFREVIEW` record.** `/lrh-self-review`
created it before the PR existed, so its `pr:` and `rerun_of:` fields are
still empty. Both values are known now. Open the record at the exact path
`/lrh-self-review` reported in its Step 7 report (do not glob for it, which
could match an unrelated record) and set:

```yaml
rerun_of: <execution_id of the primary record created above>
pr: <pr-url-from-step-8>
```

Without `pr:`, `/lrh-land` and `/lrh-closeout` never find this record, and it
stays `in_progress` after the PR merges. Backfilling `pr:` here and on the
primary record together lets `/lrh-land` Step 1's provenance check pick the
primary unambiguously; this record is classified as its side record when its
slug is the primary's slug plus `-selfreview` (use the same `<slug>` for
both). If Step 7.5
produced no record (for example, an empty diff), skip this backfill and say
so.

Commit the execution record, together with the backfilled `_SELFREVIEW`
record, and push it as an additional commit to the already-open PR.

**For Claude.app sessions, capture the child session-id alias when available.**
This step runs live in the current window, so — unlike `/lrh-closeout`, which
can run in a different session entirely after merge — there is no cross-session
ambiguity here for Claude.app: the current window *is* the session doing this
work. Run `/lrh-session-id-claude` with no argument to resolve it. It reports
the host id, the child id (pairable here), and the session's title from
`get_session`. Then record the pairing (see
`references/execution-session-reference.md`'s "Session identity capture"
section for full detail):

```bash
lrh prompt record-session-alias \
  --host-id <host-uuid-stem-from-lrh-session-id-claude> \
  --child-id <child-id-from-lrh-session-id-claude> \
  --title "<title-from-lrh-session-id-claude>" \
  --pr <pr-url-from-step-8> \
  --branch <branch-name-from-step-5> \
  --project-root .
```

Omit `--title` if the skill reported it unavailable (e.g. no
session-management tools in a CLI-only session).

This writes to `project/sessions/index.jsonl`, not the execution record —
`session_transcript` stays `pending` here exactly as before; this capture is
independent of it. Commit this file alongside the execution record in the same
commit. If the skill reports no host id (`session_transcript: pending`), skip
this Claude-only alias capture entirely and use the selected backend's
transcript convention instead. If `/lrh-session-id-claude` is not installed,
use `lrh conversation current-claude-session-id --format json` under the
same restricted rule and omit `--title`:
- read `$CLAUDE_CODE_HOST_SESSION_ID`/`$CLAUDE_CODE_SESSION_ID` directly
  only when that subcommand is unavailable (`lrh` not found, or it reports
  an invalid choice);
- any other non-zero exit, or a `null` `session_transcript`, means no host
  id: skip the alias capture (the record stays `pending`) and never derive
  a pointer from the environment in that case.

### Step 10 — Report and offer closeout

Report to the user:

- What was changed and where
- PR URL
- Execution record path and prompt ID
- Validation evidence (tool versions, test count, result)

Offer (do not automatically do):

- Adding the work item ID to the parent workstream's `work_items:` list if not
  already present
- A reminder to update `session_transcript: pending` to the durable session
  pointer for the selected backend when one is available
- Next steps: wait for reviewer comments and run
  `/lrh-review-response <pr-url>` to address them (repeat as needed), then
  `/lrh-confirm-fixes <pr-url>` to verify the fixes against the current diff
  and resolve the review threads before merge. After merging, run
  `/lrh-closeout <pr-url>` to land the execution record and move the work
  item to `resolved/` with a non-null `resolution` value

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

- [ ] Prompt ID minted before any implementation work began
- [ ] Idempotence check passed (no prior landed/in_progress record)
- [ ] User confirmed the plan at Step 4 before any files were touched
- [ ] Branch created from a fresh `git pull` of `main`
- [ ] Step 7.5 (`/lrh-self-review` diff-mode) ran before Step 8's `gh pr create` — not skipped, not deferred to after the push
- [ ] All validation commands passed before PR was opened
- [ ] Execution record exists with `pr`, `agent`, `instruction_source`,
      `session_transcript` fields populated
- [ ] The Step 7.5 diff-mode `_SELFREVIEW` record (if any) has `pr:` and
      `rerun_of:` backfilled
- [ ] Execution record (and backfilled `_SELFREVIEW` record) committed as
      an additional commit to open PR
- [ ] `lrh validate` reports 0 errors

---

<!-- GATE-DEFINITION -->
## What This Skill Does Not Do

- Does not create or refine work items — use `/lrh-work-item` and
  `lrh request ready-work-item`.
- Does not call `lrh request prompt-from-work-item` — reads work items
  directly.
- Does not merge PRs or resolve work items — human decisions.
- Does not implement multiple work items in one invocation.
- Does not automatically update `session_transcript` from `pending` to the
  real session ID — the JSONL lookup requires local filesystem access outside
  the skill's scope.
<!-- /GATE-DEFINITION -->

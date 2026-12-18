---
name: lrh-readiness
description: >
  Close the ready-work-item apply loop for a thin LRH work item. Runs
  lrh work-items readiness <WI-ID>; if already ready, reports and stops. If
  not ready, runs lrh request ready-work-item <WI-ID>, drafts a Proposed
  Work-Item Patch from the rendered request, shows it for confirmation,
  applies it only after approval, re-validates readiness, and commits.
  Provide a WI-* ID as the argument.
when_to_use: >
  Invoke when the user wants to close the ready-work-item apply loop for a
  specific thin work item. Do not invoke for general work-item discussion
  with no readiness gap to close. The Step 4 confirm gate is the
  write-protection regardless of invocation route.
argument-hint: "[WI-ID]"
---

# lrh-readiness Skill

`lrh request ready-work-item` renders a non-mutating refinement request for a
thin work item, but it does not draft or apply a patch — that step is left to
a human or coding assistant reading the rendered request. No skill closes
that loop today: `/lrh-implement` Step 1 only warns on a not-ready item and
proceeds anyway; nothing turns the rendered request into an applied,
re-validated fix. This skill closes it, following the same confirm-gate →
write → validate pattern every other LRH skill uses for its own artifact
type.

---

## Inputs

Provide a work item ID as the argument:

```
/lrh-readiness WI-AGENT-BRANCH-CONTAINMENT
```

If not provided, ask for one before proceeding.

---

## Reference Knowledge

No references are needed. This skill wraps two existing CLI commands
(`lrh work-items readiness`, `lrh request ready-work-item`) plus a confirm
gate; the drafting protocol is embedded in the execution steps below.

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


Work through these steps in order. Do not skip Step 4 (confirm gate).

### Step 1 — Check readiness

Locate the work item:

```bash
find project/work_items/ -name "<WI-ID>.md"
```

If not found, stop and report.

```bash
lrh work-items readiness <WI-ID> --format md
```

If `prompt_ready: yes`: report this to the user and stop. Take no further
action — do not re-run `ready-work-item` on an already-ready item.

If `prompt_ready: no`: note the `blocking:` list and proceed to Step 2.

### Step 2 — Render the refinement request

```bash
lrh request ready-work-item <WI-ID>
```

This renders a non-mutating Markdown request. It is not itself a patch —
do not show or apply this raw output as if it were the fix.

### Step 3 — Draft the patch

Follow the rendered request's own "Expected Response Shape"
(`src/lrh/assist/templates/request/ready_work_item.md:56-64`). Draft all
five sections:

1. `## Grounded Facts` — facts copied or summarized from the target item and
   its resolved context (`related_roadmap`, `related_focus`, `related_design`,
   `related_workstreams`, `depends_on`).
2. `## Proposed Work-Item Patch` — the actual Markdown patch or replacement
   body sections, addressing the `blocking:` list from Step 1.
3. `## Grounding Notes` — which proposed bullets came from which artifacts.
4. `## Open Questions` — unresolved references, missing validation
   specifics, or decisions requiring human review.
5. `## Non-Goals Confirmed` — implementation work intentionally left
   untouched (refining the work item is not implementing it).

Ground every proposed line in the work item itself or its referenced
artifacts. Do not invent scope — unresolved context becomes an Open
Question, not a guess.

### Step 4 — Confirm gate (human gate)

Show the user the full drafted response from Step 3 — all five sections.

**Wait for explicit confirmation before touching any files.** If the user
redirects (requests changes, disputes a grounding claim, wants an Open
Question resolved first), revise and show again. Do not proceed past this
gate without approval.

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Apply edits" · "Revise" · "Stop".

### Step 5 — Select the target branch

Do this before touching the work item file — applying the patch first and
choosing the branch afterward risks leaving the edit uncommitted on whatever
branch the skill happened to start from.

Check whether the work item already has an open PR:

```bash
gh pr list --state open --search "<WI-ID>"
```

If an open PR is found: check it out and pull, so the patch lands there as
an additional commit — do not open a competing PR.

```bash
git checkout <existing-branch-name>
git pull
```

If none is found: create a new branch from a fresh `main`. The branch
**type** is mapped from the work item's `type` field — the same mapping
`/lrh-work-item` uses, not the raw `type` value:

| Work item type | Branch type |
|---|---|
| `deliverable` | `feat` |
| `operation` | `chore` |
| `investigation` | `spike` |
| `evaluation` | `audit` |

```bash
git checkout main && git pull
git checkout -b <username>/<mapped-type>/<slug>-readiness
```

### Step 6 — Apply the patch

Read the current work item file. Apply only the sections confirmed at
Step 4 — typically inserting or replacing the missing body sections named
in Step 1's `blocking:` list. Do not touch sections the user did not
confirm, and do not silently absorb scope beyond what was shown.

### Step 7 — Re-validate

```bash
lrh work-items readiness <WI-ID> --format md
lrh validate
```

Both conditions must hold before proceeding to Step 8:

- `prompt_ready: yes`
- `lrh validate` reports 0 errors

If `lrh validate` reports any errors — even if `prompt_ready` is now `yes`
— **stop and report** the errors. Do not commit a control-plane change with
malformed frontmatter or invalid references.

If `prompt_ready` is still `no`: report the remaining `blocking:` items to
the user. Do not force the item through or invent content to satisfy the
remaining gaps.

### Step 8 — Commit and push

```bash
git add project/work_items/<bucket>/<WI-ID>.md
git commit -m "chore(work-items): refine <WI-ID> toward prompt-readiness"
git push -u origin <branch-name>
```

If Step 5 created a new branch, open a PR:

```bash
gh pr create --title "Refine <WI-ID> toward prompt-readiness" --body "..."
```

If Step 5 reused an existing PR's branch, this push lands as an additional
commit there — do not open a competing PR.

### Step 9 — Report

Report to the user:

- Whether the item was already ready, or a one-line summary of what was
  added
- The re-validated `prompt_ready` status and `lrh validate` result
- PR URL (existing or newly opened)
- Any remaining Open Questions or blocking items
- Next steps for the PR. If Step 8 opened a new PR: run
  `/lrh-review-response <pr-url>` to address reviewer comments (repeat as
  needed), then `/lrh-confirm-fixes <pr-url>` to verify the fixes against the
  current diff and resolve the review threads before merge. A refinement-only
  PR creates no execution record itself, but `/lrh-review-response` and
  `/lrh-confirm-fixes` do — so after merging, run `/lrh-closeout <pr-url>` to
  land any records the review rounds created (skip it only if the PR merged
  with no review activity). If Step 8 instead pushed to an existing PR's
  branch, this commit joins that PR's own lifecycle; follow that PR's chain,
  which for an `/lrh-implement` PR runs through `/lrh-closeout` because it
  carries an execution record from the outset.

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

- [ ] `lrh work-items readiness` checked before any other action
- [ ] If already ready, no further action was taken
- [ ] If not ready, the rendered request was used to draft a patch — the
      raw rendered request was never shown or applied as the fix
- [ ] User confirmed at Step 4 before any files were touched
- [ ] Target branch selected/created before the work item file was touched
- [ ] Only the confirmed sections were applied
- [ ] `lrh work-items readiness` and `lrh validate` re-run after applying;
      commit only proceeded if both `prompt_ready: yes` and `lrh validate`
      reported 0 errors
- [ ] Existing open PR reused if one exists; no competing PR opened
- [ ] Commit message follows Conventional Commits (`STYLE.md`)

---

## What This Skill Does Not Do

- Does not batch-process multiple work items in one invocation.
- Does not touch the execution-readiness schema
  (`src/lrh/control/execution_readiness.py`) — an unrelated concept covering
  opt-in autonomous-execution metadata, not prompt-readiness.
- Does not change `/lrh-implement`'s Step 1 behavior — it still warns and
  does not hard-block; this skill is an optional prerequisite step, not a
  replacement.
- Does not apply any patch content without an explicit confirmation gate.
- Does not invent scope for Open Questions — unresolved context stays
  unresolved until a human resolves it.
- Does not implement the work item's underlying task — refining readiness
  is not implementation; use `/lrh-implement` once the item is ready.

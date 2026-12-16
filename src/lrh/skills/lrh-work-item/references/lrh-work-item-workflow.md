# LRH Work Item — Lifecycle and Workflow Context

This document describes where `/lrh-work-item` fits in the LRH workflow,
how it relates to adjacent tools, and what the user should do after the
skill completes.

---

## Where this skill sits in the lifecycle

```
Identify need
    │
    ▼
/lrh-work-item WI-<ID>            ← this skill
    │  Creates project/work_items/proposed/<ID>.md
    │  Runs lrh validate
    │  Mints a prompt ID and creates an in_progress execution record
    │  for this PR (see references/execution-record.md)
    │
    ▼
lrh work-items validate            ← verify hygiene
lrh work-items readiness           ← check prompt-readiness
    │
    ▼
lrh request ready-work-item <ID>   ← refine if thin
    │  (assistive; proposes a patch for human review)
    │
    ▼
lrh request prompt-from-work-item  ← render implementation prompt
    │
    ▼
Implementation (human or agent)
    │
    ▼
project/executions/<ID>/           ← execution record
    │
    ▼
lrh work-items validate + audit    ← closeout evidence
    │
    ▼
Move to resolved/                  ← human decision
```

---

## Relationship to `lrh request ready-work-item`

`ready-work-item` and `/lrh-work-item` are complementary, not competing.

| Tool | Purpose |
|---|---|
| `/lrh-work-item` | Create a new work item from scratch |
| `lrh request ready-work-item` | Refine an existing thin item toward prompt-readiness |

After using `/lrh-work-item`, the created item may still be thin — it has
structure but may lack the depth of `Required Changes` or `Acceptance
Criteria` needed to drive a bounded implementation prompt. In that case, run:

```bash
lrh request ready-work-item WI-<ID>
```

This renders an assistive refinement proposal for human review. It does not
edit files automatically.

---

## Relationship to `lrh request prompt-from-work-item`

`prompt-from-work-item` renders an implementation prompt from a work item
that has passed readiness checks. It requires:

- All required body sections (Summary, Problem/Context, Required Changes,
  Non-Goals, Acceptance Criteria, Validation).
- No blocking issues flagged by `lrh work-items readiness`.
- `status: proposed` or `status: active`.

If `lrh work-items readiness` flags the item as not prompt-ready, run
`lrh request ready-work-item` first to fill the gaps.

---

## Workstream integration

After creating a work item with this skill:

1. The skill offers (in Step 11) to add the new ID to the parent workstream's
   `work_items:` YAML list.
2. If you accept, the skill edits the workstream file and re-runs
   `lrh validate`.
3. If you decline, add it manually when you are ready.

The workstream file lives at `project/workstreams/<status>/<WS-ID>.md`.
After editing, run `lrh validate` to confirm the reference is valid.

---

## Suggested next steps after skill completes

There are two independent next-step paths, on different axes. They are not
alternatives — a work item usually needs both.

Path 1 must merge before Path 2 can safely start `/lrh-implement`: that
skill's Step 5 branches from `main` via `git checkout main && git pull`, so
if the work item file only exists on the still-open creation branch, the
implementation branch is created without it.

**Open prerequisites first** (`WI-SKILLS-LRH-NEXT-STEP-REPORTING`;
canonical text: `_shared/lifecycle-chain.md` § Closing question: open
prerequisites first). Before you set any closing question (the Claude
desktop next-step box, an `AskUserQuestion` card, or a question in your
closing text), list what each work item, proposal or workstream you would
name as next still needs:

- a PR that files or reopens it and has not merged;
- `blocked: true` on it, or a decision this report names as still open;
- a `depends_on` entry that is not yet `resolved`.

Decide this before setting the question: the desktop box is set before the
closing text, so a question chosen first cannot see an open item the text
names later. While anything is open, the question asks about the open item
the user must act on first: land that PR, make that decision, or, for an
unresolved `depends_on`, that dependency's own next step, checked the same
way. `/lrh-execute` or `/lrh-implement` for the item appears only as "After
that (not actionable yet)": never as the question, a button, a headline, or
a standalone code block. Only when nothing is open may the question offer
the work itself.

Here that means: until the Path 1 PR merges, and while the item is
`blocked: true` or has an unresolved `depends_on`, the closing question asks
about that, and `/lrh-implement` or `/lrh-execute` for the item appears only
as "After that (not actionable yet)".

### Path 1 — PR lifecycle (the branch Step 9 just pushed)

Step 9 opens a PR containing the new work item file, and Step 10 pushes an
`in_progress` execution record to that same PR as an additional commit, so
the PR needs review like any other:

1. `/lrh-review-response <pr-url>` — address reviewer comments. Repeat as
   needed until no comments remain outstanding.
2. `/lrh-confirm-fixes <pr-url>` — verify the fixes against the current diff
   and resolve the review threads before merge.
3. Merge the PR.
4. `/lrh-closeout <pr-url>` — lands this skill's execution record (marking it
   `landed` with the merge commit), plus any additional `_REVIEW`/`_CONFIRM`
   records that `/lrh-review-response` and `/lrh-confirm-fixes` created during
   review. No backfill or reconstruction is needed for this record — it was
   created up front in Step 10.

Merging does not resolve the work item — it stays `proposed` until the work
it describes is implemented. Resolving the item is a *separate* closeout, run
later against the *implementation* PR — see "Evidence and closeout" below.

### Path 2 — item refinement (making the item prompt-ready)

Independent of the PR. Use when the item is not yet ready to drive execution:

```bash
# 1. Verify hygiene
lrh work-items validate

# 2. Check prompt-readiness
lrh work-items readiness --status proposed --format md

# 3. Refine if needed
lrh request ready-work-item WI-<ID>
# review the proposed patch; apply manually if approved

# 4. When ready to execute
lrh request prompt-from-work-item WI-<ID>
```

---

## Evidence and closeout

Once implementation is complete and its PR is merged, run
`/lrh-closeout <pr-url>`. It creates or lands the execution record under
`project/executions/<WI-ID>/`, moves the file to
`project/work_items/resolved/` with `status: resolved` and a non-null
`resolution`, and re-validates.

Do not hand-roll these steps. The status change and file move must happen
together — `lrh validate` fails if the file is in the wrong bucket — and
`/lrh-closeout` is the single place that sequencing is maintained.

---

## Orchestration: invoking this skill from other skills

`/lrh-work-item` can be invoked by orchestrating skills (`/lrh-design`,
`/lrh-proposal`, `/lrh-workstream`) when they need to create companion work
items as part of a design-capture workflow. This is enabled by removing
`disable-model-invocation: true`; the `when_to_use` field was added in its
place to provide guidance that reduces accidental auto-invocations.

### Why the confirm gate is sufficient write protection

The former `disable-model-invocation: true` flag conflated two concerns:

1. Preventing accidental keyword auto-triggering.
2. Blocking explicit model invocation via the Skill tool.

The first concern is desirable. The second prevents composition — orchestrating
skills cannot call `/lrh-work-item` as a sub-task without requiring the user to
manually type the slash command, defeating the purpose of skill composition.

The Step 5 confirm gate shows the complete proposed work item and requires
explicit user approval before any file is written. This satisfies OWASP LLM08
("Require human approval for high-impact actions") without blocking programmatic
invocation. The confirm gate fires in any invocation context — direct user call
or orchestrated call — so write protection is preserved regardless of how the
skill is triggered.

The `when_to_use` field narrows the auto-trigger surface — Claude is less likely
to invoke this skill when the user is simply asking about work items — while
still allowing explicit invocation from both users and orchestrating skills.
`when_to_use` is guidance, not a hard platform guarantee.

### Preloading into forked subagents

Removing `disable-model-invocation` also allows this skill to be preloaded into
forked subagents (`context: fork`). This is low-risk because the confirm gate
fires in any context, but skill authors building agents that fork should be aware
that the skill will be available in sub-contexts and that the gate remains the
last line of defense.

---

## LRH-specific constraints this skill enforces

- Work items are always created in `proposed/` — they are never created
  directly as `active` or `resolved`.
- `blocked: false` and `blocked_reason: null` are set for new items, unless
  the interview named an open decision: then `blocked: true` with one
  `Open decision: <question>` clause per decision (see
  `work-item-schema.md` § Several blockers, and clearing them).
- `resolution: null` is set for all new items.
- `status` always matches the directory bucket.
- `lrh validate` is run before reporting completion.
- The user confirms the full proposed content before any file is written.

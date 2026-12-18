---
name: lrh-work-item
description: >
  Create a new LRH work item in project/work_items/proposed/. Use when the
  user wants to capture a deliverable, operation, investigation, or evaluation
  as a formal work item. Interviews the user, researches related workstreams
  and focus, proposes complete frontmatter and body sections, and writes the
  file after explicit confirmation. Validates with lrh validate.
when_to_use: >
  Invoke only when explicitly creating a new LRH work item planning artifact
  in project/work_items/proposed/. Do not invoke when the user is discussing,
  reading, or querying work items. Suitable for orchestration from /lrh-design,
  /lrh-proposal, or /lrh-workstream when those skills need to create companion
  work items as part of a design-capture workflow.
argument-hint: [WI-ID]
---

# lrh-work-item Skill

This skill creates a new LRH work item file at
`project/work_items/proposed/<ID>.md` (where `<ID>` is the full `WI-*`
identifier) following the LRH schema and body conventions. It interviews the user, researches related project context,
proposes a complete work item for review, and writes the file only after
explicit confirmation. All output is shown to the user before any files are
written.

---

## Inputs

The work item ID is an optional argument:

```
/lrh-work-item WI-SKILLS-LRH-SETUP
/lrh-work-item
```

The ID must be in SCREAMING-KEBAB-CASE and start with `WI-`.

- **ID provided:** use it exactly as given. Never replace it with one of
  your own. Step 1 checks it.
- **ID omitted:** do not ask for one before starting. Skip Step 1, run the
  Step 2 interview and the Step 3 research, and propose an ID yourself at the
  end of Step 3.

---

## Reference Knowledge

Load these before running any step:

1. **`references/work-item-schema.md`** — Full YAML frontmatter field
   reference: required fields, valid values, type vocabulary, directory-bucket
   rules, and blocking/resolution conventions. Read this to produce valid
   frontmatter.

2. **`references/work-item-body-guide.md`** — Section-by-section authoring
   guide for the work item body: what goes in Summary, Problem/Context, Scope,
   Required Changes, Non-Goals, Acceptance Criteria, Validation, and Risk
   Notes. Read this to produce a body that passes prompt-from-work-item
   readiness checks.

3. **`references/lrh-work-item-workflow.md`** — How this skill fits the
   broader LRH lifecycle: create → validate → ready → prompt → execute.
   Describes the relationship to `lrh request ready-work-item`,
   `lrh request prompt-from-work-item`, and execution records. Read this to
   give the user accurate next-step guidance.

4. **`references/prior-art-check.md`** — Prior art / build-vs-buy check
   procedure (duplication search + demand search). Run this during Step 3
   (research) and record the verdict in the `## Problem / Context` body
   section to confirm the work item does not duplicate existing work.

5. **`references/execution-record.md`** — `lrh prompt label` and
   `lrh prompt check-execution` command syntax, execution record field
   descriptions (`agent`, `instruction_source`, `session_transcript`). Read
   before Step 4 (instruction phase) and Step 10 (execution record).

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


Work through these steps in order. Do not skip the confirmation gate (Step 5).

### 1. Check for existing work item

Skip this step when no ID was provided; Step 3 runs the same check on the
ID you propose.

Check that the requested ID is free, in every status bucket of this checkout
on `origin`'s default branch and in every open PR (including forks):

```bash
lrh work-items check-id <ID> --project-root .
```

Interpret the exit code:
- **`0` — free:** continue.
- **`1` — taken:** each match line names a file and `source=local`,
  `source=origin` or `source=PR#<N>`. Report the file path and its `status`
  (read the file from `origin` or from the PR when it is not in this checkout).
  Ask whether to overwrite, extend, or abort. Do not silently overwrite existing
  work. For an `origin` match, update this checkout before overwriting or
  extending. For a `PR#<N>` match, overwriting or extending means working on
  that PR's branch: do not write a second copy from main.
- **`2` — invalid ID:** report it and ask for a corrected one. If the error
  says `invalid choice`, see below instead.
- **`3` — the check could not be completed:** stop and report. This is not the
  same as "free".

If `lrh` rejects the command as an `invalid choice`, the installed CLI is older
than this skill: stop and report that. Do not substitute a local file search,
which cannot see open PRs.

### 2. Interview

Ask all eight questions at once to avoid multiple round-trips. Collect all
answers before proposing anything.

1. **Title and summary:**
   - **Title:** A short one-line title for the `title` frontmatter field
     (e.g., `Implement lrh-work-item agent skill`).
   - **Problem statement:** What problem does this work item solve, or what
     does it deliver? One paragraph suitable for the `## Summary` section.

2. **Type:** Is this a `deliverable` (files, code, docs, config, or skills to
   produce), `operation` (maintenance, tidy, or process task), `investigation`
   (research, surveying, or spike exploration), or `evaluation` (measurement,
   audit, or assessment)?

3. **Related workstream:** Which `WS-*` workstream does this belong to? If
   none applies, say so and `related_workstreams` will be left empty.

4. **Dependencies:** Does this work item depend on others (`depends_on`) or is
   it currently blocked by any (`blocked_by`)? List WI-* IDs or say none.

5. **Expected artifacts:** What files will this work item create or modify when
   complete? Used for `artifacts_expected` and `acceptance` criteria.

6. **Forbidden actions:** What should this work item explicitly never do?
   Common examples: `force_push`, `delete_branch`, `implement_<next_stage>`.

7. **Acceptance criteria:** How will you know this is done? Two to five
   concrete, verifiable conditions. These become both the `acceptance`
   frontmatter list and the `## Acceptance Criteria` body section.

8. **Open decisions:** Is any decision about this work item still open (a
   design choice, where something lives, which option to build)? If so,
   name each one. The item is then filed `blocked: true`, with one
   `Open decision: <question>` clause per decision in `blocked_reason`, so
   readiness and `/lrh-execute` stop until it is settled.

### 3. Research the project

Before proposing, read:

- The related workstream file (if identified) — to understand the broader
  context and confirm the work item fits the workstream's scope and does not
  duplicate an existing item.
- `project/focus/` — to identify the relevant `FOCUS-*` ID for
  `related_focus`, if applicable.
- `project/roadmap/` — to identify the relevant `ROADMAP-*` ID for
  `related_roadmap`, if applicable.
- A few similar existing work items — to follow naming, scope, and
  `forbidden_actions` conventions established in this project.

Then run the prior art check (see `references/prior-art-check.md`):
- **Duplication search** — does something like this already exist in-repo,
  in sibling repos, or as an external library? Record the verdict. If a
  duplicate is found, stop and surface it to the user before proposing the
  work item.
- **Demand search** — is there an existing work item, proposal, or backlog
  entry requesting this? Record the verdict. If a match is found, offer to
  close/link it at Step 11; do not auto-close.

Record both verdicts in the `## Problem / Context` body section of the
proposed work item before presenting it to the user.

**Propose the ID (only when none was provided).** From the interview answers
and the research, write a short, descriptive `WI-*` ID that follows the naming of the
similar work items you just read. Then run the Step 1 command on it:

- **`0`:** use it.
- **`1`:** tell the user which existing work item or open PR already uses it. That
  can mean the work already exists, so check for duplication before going on;
  if it is genuinely different work, choose another ID and check again.
- **`2`:** your candidate is malformed; correct it and check again (unless the
  error says `invalid choice`, which means the CLI is too old: stop, as in
  Step 1).
- **`3`:** stop and report.

Show the proposed ID with the draft. The user confirms or changes it at Step 5;
if they change it, run the same check on the new value and repeat Step 4. If
the new value is taken, report it and ask, as in Step 1; do not substitute
another ID for one the user chose.

Then propose the complete work item: frontmatter (all fields) and body
(all required sections with content). Show it to the user before writing.

### 4. Instruction phase (mint prompt ID + idempotence check)

Derive `<slug>` from the work item ID (lower-kebab): `WI-SKILLS-LRH-SETUP` →
`wi-skills-lrh-setup`.

**Before minting, check for an existing record by stable slug — the
current checkout and any open PRs.** `lrh prompt label` always mints a
fresh timestamped prompt ID, so `check-execution --prompt-id` alone
cannot detect a rerun — the ID it receives is brand new every time it's
called. Use the slug-based mode instead:

```bash
lrh prompt check-execution --slug <slug> --work-item AD_HOC --project-root .
```

This is the mechanism `DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT` describes
and `WI-SLUG-IDEMPOTENCE-CLI-TOOLING` implements: it matches the complete
trailing filename segment (not a bare substring), searches the local
checkout and every open PR (including forks) via `refs/pull/<N>/head`,
excludes matches a PR only *inherited* via `git merge-base` against its
declared base ref (so a stacked PR never shadows the PR that actually
introduced the record), and selects the truly most recent match by parsed
`created_at:` rather than filename order (execution-record filename
timestamps are not reliably chronological across machines — see
`project/design/backlog.md`'s "Execution-record filename timestamps use
local time, not UTC").

Interpret the exit code:
- **`1` — blocking match:** either a `landed`/`in_progress` match (the
  default per `DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT`), or a match whose
  status is `planned` or otherwise unrecognized — an unresolved outcome
  blocks too, since it is not license to proceed. This also fires when
  any match's recency can't be established (a missing or malformed
  `created_at`), even if every match's status is otherwise terminal — the
  printed message distinguishes "BLOCKING (unresolved recency)" from an
  ordinary blocking-status match, but both are exit `1`. **Stop and
  report** — do not continue unless the user explicitly asks for a rerun.
  If they do, see Step 6 for how to resume the match's branch
  (`<username>/<type>/<slug>`) whether it's local, remote-only, or gone.
  Either way, keep the printed `execution_id` to pass as `--rerun-of` in
  Step 10.
- **`0` with a match printed** (`failed`/`reverted`/`superseded` only):
  summarize it and continue, but keep its `execution_id` to pass as
  `--rerun-of` in Step 10 (per `PROMPTS.md:136`, a rerun must link back to
  the prior attempt it supersedes).
- **`0` with no match printed:** no prior record — proceed.
- **`3` — the check itself failed** (a `gh`/`git` error surfaced on
  stderr): **stop and report** the error. This is not the same as "no
  prior record" — the command fails loudly rather than guessing, so
  treat it as a blocker, not a green light.
- **`2` — malformed input** (argparse rejected `--slug`/`--work-item`, or
  both/neither of `--slug`/`--prompt-id` were given): a usage error, not a
  slug-check result. **Stop and report** — this indicates the derived
  `<slug>`/work-item value itself is invalid, not a prior-execution
  finding.

Then mint the prompt ID and run the secondary check (see
`references/execution-record.md` for full syntax):

```bash
lrh prompt label --slug <slug>
lrh prompt check-execution --prompt-id "<id>" --project-root .
```

Do not pass `--work-item <ID>` here. This record documents the *creation* of
the work item, not its implementation, so it stays in the `AD_HOC` bucket
(the `lrh prompt label` default). Bucketing it under the new WI's own ID
would make `/lrh-closeout`'s decision matrix treat the freshly created,
not-yet-implemented item as resolved the moment this planning PR merges —
see `references/execution-record.md`.

If `check-execution` reports a `landed` or `in_progress` record, **stop and
report** — do not continue unless the user explicitly asks for a rerun.

### 5. User confirms

Show the user the complete proposed work item — frontmatter and full body —
in a readable block.

Wait for explicit confirmation before writing any files.

If the user redirects or declines, adjust the proposal and show it again.
Do not skip this gate — it prevents incorrectly-scoped work items from
being committed to the control plane.

**Valid replies** (Step 5 gate; shown per Gate presentation below):
"Write it" · "Revise" · "Stop".

### 6. Create branch from main

If Step 4 found a blocked match and the user asked for a rerun, resume its
branch rather than creating a duplicate. Check local first, then the
remote — the common case is that the branch only exists as
`origin/<branch-name>` (the match came from the cross-PR search, not the
current checkout), not locally yet. This same check covers the
no-prior-match case too — if the branch exists nowhere, the `else` clause
creates it fresh from `main`, same as always.

If the match came from the cross-PR search (tagged `PR#<N>` in Step 4),
check whether it's a fork PR before assuming reuse is possible:
`gh pr view <N> --json isCrossRepository`. A fork PR's branch lives in a
repository you don't have push access to — stop and ask the user how to
proceed (e.g. they push further commits themselves, or this becomes a
fresh attempt) rather than silently trying to continue it. Otherwise (the
normal same-repo case), get the branch name (`gh pr view <N> --json
headRefName`) and reuse it as below:

```bash
if git rev-parse --verify <branch-name> >/dev/null 2>&1; then
  git checkout <branch-name>
  git pull
elif git ls-remote --exit-code --heads origin <branch-name> >/dev/null 2>&1; then
  git fetch origin <branch-name>
  git checkout -b <branch-name> --track "origin/<branch-name>"
else
  git checkout main && git pull
  git checkout -b <branch-name>
fi
```

Branch naming: `<username>/<type>/<slug>`. Get the username:

```bash
gh api user --jq .login
```

Derive `<slug>` from the work item ID (lower-kebab):
`WI-SKILLS-LRH-SETUP` → `wi-skills-lrh-setup`

Map the work item `type` (known from Step 2) to `<type>`:

| Work item type | Branch type |
|---|---|
| `deliverable` | `feat` |
| `operation` | `chore` |
| `investigation` | `spike` |
| `evaluation` | `audit` |

Example: `xenotaur/feat/wi-skills-lrh-setup`

### 7. Write file

Run the check again before writing. The earlier result may be stale if main
advanced or a PR was opened since:

```bash
lrh work-items check-id <ID> --project-root .
```

On exit `1`, stop and report — ask the user to overwrite, extend, or abort
before proceeding, unless every match is a file they already chose to overwrite
or extend in Step 1. On exit `2` or `3`, stop and report.

Create `project/work_items/proposed/<ID>.md` with the confirmed content.
The `project/work_items/proposed/` directory already exists; do not recreate
it. Set `status: proposed` and `resolution: null`. Set `blocked: false` and
`blocked_reason: null`, unless Step 2 question 8 named an open decision:
then set `blocked: true` and a quoted `blocked_reason` with one
`Open decision: <question>` clause per decision, per
`references/work-item-schema.md` § Several blockers, and clearing them.

Important formatting rule for the `## Validation` section: use bullet-listed
commands (lines starting with `- `), not a fenced code block. The readiness
parser only extracts bullets; a code block produces an empty list and the
item will fail `lrh work-items readiness` with "missing Validation commands"
even though the section exists.

**Always quote free-text frontmatter scalar values.** Never write bare
prose directly after `key:` or `- ` — an unquoted colon collapses a list
item into a one-entry mapping, an unquoted ` #` truncates everything after
it as a comment, a leading reserved character (backtick, `@`, `%`, ...)
is a hard syntax error, and text that reads as a bool/null/number/date
silently loses its string type. Wrap the value in quotes instead, e.g.
`resolution: 'Implemented and merged in PR #614'`, not
`resolution: Implemented and merged in PR #614`. `lrh validate`'s
`FRONTMATTER_LINT_UNSAFE_SCALAR` warning catches this after the fact
(`WI-FRONTMATTER-MIGRATION-LINT-GUARD`), but writing it quoted the first
time avoids the warning entirely.

### 8. Validate

Run:

```bash
lrh validate
```

Fix any errors before proceeding. Common failures: required frontmatter field
missing, `status` value does not match directory bucket, filename stem does
not match `id` field.

### 9. Commit and open PR

Stage and commit the work item file:

```bash
git add project/work_items/proposed/<ID>.md
git commit -m "Add work item <ID>: <title>"
git push -u origin <branch-name>
gh pr create --title "Add work item <ID>: <title>" --body "..."
```

Include in the PR body: the work item summary, type, related workstream,
acceptance criteria, and the prompt ID minted in Step 4 — it is the
traceability link between the PR and the execution record.

### 10. Create execution record

```bash
lrh prompt record-execution \
  --prompt-id "<id>" \
  --work-item AD_HOC \
  --slug <slug> \
  --status in_progress \
  --agent "<agent-backend>" \
  --instruction-source "project/work_items/proposed/<ID>.md" \
  --session-transcript pending \
  --project-root .
```

If Step 4 found a prior matching record — whether summarized
(`failed`/`reverted`/`superseded`) or explicitly overridden by the user
(`in_progress`/`landed`) — add `--rerun-of <its-execution_id>` to the
command above so the new record links back to it, per `PROMPTS.md:136`.

Use `AD_HOC`, not `<ID>` — see the note in Step 4. This creates the record
under `project/executions/AD_HOC/`, not `project/executions/<ID>/`.

Pass the three fields as flags, so the record is complete when it is written.
`--agent` is the execution backend (`claude_app`, `codex_app`, `codex_cloud`,
`antigravity_app`, `manual`, or another named backend). For
`--session-transcript`, pass the backend's `<backend>:<id>` pointer when you
already have it, `pending` when a session exists but its id is not yet known,
or `none` when the backend produced no retrievable transcript. Never pass an
absolute path.
See `references/execution-record.md` for field descriptions.

Then replace the generated `TODO` placeholders in `# Summary`, `# Result`,
`# Validation`, and `# Follow-up` with real content grounded in what this
run actually did (per `AGENTS.md`'s evidence policy) — e.g. Summary states
the work item created, Result names the file and PR, Validation reports the
Step 8 `lrh validate` outcome, Follow-up notes any offers from Step 11 that
are still open. `/lrh-closeout` later only touches frontmatter, so an
unedited TODO body would ship as `landed` with no narrative evidence.

Commit the execution record and push it as an additional commit to the
already-open PR.

### 11. Offer workstream update and report

**Workstream update (offer, not automatic):**

If a workstream was identified in Step 2, read its current `work_items:`
list from the YAML frontmatter and show the user what adding the new ID
would look like. Wait for explicit approval before editing the workstream
file.

If the user approves, edit the workstream, then validate and push the change
to the open PR as an additional commit — do not leave it uncommitted:

```bash
lrh validate
git add project/workstreams/<WS-ID>.md
git commit -m "Update workstream <WS-ID>: add <ID>"
git push
```

**Report to the user:**

- The file created and its path.
- The `lrh validate` outcome.
- The PR URL.
- The minted prompt ID and execution record path.
- Which fields were inferred vs. directly from user answers — be explicit
  so the user can correct mismatches.
- A reminder that `session_transcript: pending` in the execution record
  should be updated to the durable session pointer for the selected backend
  when one is available.
- Suggested next steps per `references/lrh-work-item-workflow.md`.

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

The PR this skill just opened is itself open, so the question asks about
landing it (Path 1), not about implementing the item; an item filed with
`blocked: true` (Step 2 question 8) stays open after that PR merges.

**Valid replies** (Step 11 workstream update; shown per Gate presentation below):
"Add to workstream" · "Skip".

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

- [ ] Prompt ID minted (Step 4) before the confirm gate (Step 5)
- [ ] Idempotence check passed (no prior landed/in_progress record)
- [ ] Branch created from a fresh `git pull` of main
- [ ] `project/work_items/proposed/<ID>.md` exists
- [ ] Filename stem exactly matches the `id` frontmatter field
- [ ] Required fields present: `id`, `title`, `type`, `status`, `blocked`,
      `blocked_reason`, `resolution`
- [ ] `status: proposed` and file is in `proposed/` directory bucket
- [ ] `resolution: null`; `blocked: false` and `blocked_reason: null`, or,
      when Step 2 named an open decision, `blocked: true` with one
      `Open decision: <question>` clause per decision
- [ ] Body contains all required sections: Summary, Problem/Context, Scope,
      Required Changes, Non-Goals, Acceptance Criteria, Validation
- [ ] `lrh validate` reports 0 errors
- [ ] The confirm-before-write gate (Step 5) was honoured
- [ ] PR opened and URL reported to the user
- [ ] Execution record exists under `project/executions/AD_HOC/` (not
      `<ID>/` — see Step 4) with `agent`, `instruction_source`,
      `session_transcript` populated, and `# Summary`/`# Result`/
      `# Validation`/`# Follow-up` filled in with real content, not TODOs
- [ ] Execution record was pushed to the open PR

---

## What This Skill Does Not Do

- Does not refine existing thin work items — use
  `lrh request ready-work-item <ID>` for that.
- Does not promote work items to `active` or `resolved` — status changes
  are human decisions.
- Does not implement the work item — it creates the planning artifact only.
- Does not automatically update workstreams — Step 11 offers; the user
  decides.
- Does not land the execution record it creates for this PR, or mark it
  `landed` — that happens at `/lrh-closeout` after the PR merges. Separately,
  it does not create the *implementation's* execution record — that is
  produced by `/lrh-implement` when the work item is later executed.
- Does not run `lrh request prompt-from-work-item` — that is a separate
  step after the item has been refined to readiness.

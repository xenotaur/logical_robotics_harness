---
name: lrh-closeout
description: >
  Automate the post-execution closeout workflow for an LRH session. Given a PR
  URL, WI ID, WS ID, or auto-detected from in-progress execution records, the
  skill assesses all artifact states, resolves the session transcript, presents
  a full closeout plan at a human gate, executes confirmed actions (landing
  execution records via lrh prompt update-execution, or creating one directly
  as landed when the PR has none, resolving work items, closing workstreams,
  adopting proposals), validates, prompts for session reflection, and
  reports.
when_to_use: >
  Invoke when the user wants to run post-execution closeout for a merged
  PR, resolved WI, or closed WS — landing execution records, resolving
  work items, closing workstreams, adopting proposals — or as the final
  link in a human-initiated /lrh-land or /lrh-execute chain. Do not invoke
  for an open, unmerged PR; the skill itself aborts on anything but
  MERGED. The Step 4 plan-confirm gate is the write-protection regardless
  of invocation route.
argument-hint: "[pr-url | WI-ID | WS-ID]"
---

# lrh-closeout Skill

This skill automates the post-execution closeout workflow that completes every
LRH session: updating execution records to `landed`, resolving work items,
closing workstreams, and adopting governing proposals. It assesses all artifact
states before touching any files, presents a full closeout plan at a human
confirm gate, and executes only what the user approves.

This is the missing complement to `/lrh-implement` and `/lrh-review-response`
in the LRH execution lifecycle. See `PROP-LRH-CLOSEOUT` for the design.

---

## Inputs

Provide one of:

```
/lrh-closeout https://github.com/xenotaur/logical_robotics_harness/pull/342
/lrh-closeout WI-SKILLS-LRH-CLOSEOUT
/lrh-closeout WS-SKILLS-CLOSEOUT
/lrh-closeout
```

Omitting the argument triggers auto-detection from in-progress execution
records. If multiple candidates are found, they are listed for the user to
choose. See Step 1 for full auto-detection behavior.

---

## Reference Knowledge

Load this before running any step:

1. **`references/closeout-workflow.md`** — Full decision matrix (artifact →
   condition → action), execution record update protocol (field values, valid
   transitions, `pending`/`none` conventions), WI resolution protocol
   (`mv` commands, frontmatter fields), WS closeout protocol, proposal
   adoption protocol, and session-transcript resolution (via
   `/lrh-session-id-claude`: the current window through the
   `current-claude-session-id` resolver, then `list_sessions` by PR, branch,
   or title, then a user pick; `pending` on any resolver failure or missing
   host id; `claude-app:<host-uuid-stem>` format, `pending`/`none`
   sentinels). Read this before Step 2 and Step 5.
2. **`references/closeout-private-worktree.md`** — where closeout commits are
   made and how they reach the base branch: a private detached worktree from a
   freshly fetched `origin/<base>`, the range and path check, the base-branch
   protection read (rulesets and classic), the direct push by explicit SHA
   versus the closeout-PR route, the failure table, and worktree removal. Read
   this before Step 2 and Step 8; `/lrh-land` Step 7 uses the same file.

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
Work through these steps in order. Do not skip Step 4 (confirm gate).
<!-- /GATE-DEFINITION -->

### Step 1 — Parse input

**If a PR URL was provided:**
Use it directly as the target. Proceed to Step 2 with this URL.

<!-- GATE-DEFINITION -->
**If a WI ID was provided:**
Locate the execution record for this WI:
```bash
find project/executions/<WI-ID>/ -name "*.md" 2>/dev/null
```
If found, read the `pr:` field for the PR URL. If not found, the WI may have
been implemented without `/lrh-implement` (see "No execution record" in
Step 2). Search for its merged PR and ask the user to confirm the URL:
```bash
gh pr list --state merged --search '"<WI-ID>"' --json number,title,url
```
If the user confirms a PR, continue to Step 2 with that URL and carry the WI
ID forward as the attribution candidate. If there is no PR, warn and leave
the WI for human resolution.

**If a WS ID was provided:**
Read the workstream file to find its `work_items:` list, then find execution
records for each WI as above.

**If no argument was provided (auto-detect):**
```bash
git grep --untracked -l '^status: in_progress' -- 'project/executions/*.md'
```

For each candidate returned, read its `pr:` field. If exactly one candidate
has a non-empty `pr:` field, use it. If multiple candidates match, list them
and ask the user to select one. If none has a `pr:` field, list all candidates
and ask the user to identify the target. If the search returns no candidates
at all, there is nothing to detect from: ask the user for the merged PR URL,
then continue as for a PR URL input. Name the detected target before
continuing; if the user says the closeout is for a different PR, take its
URL instead.
<!-- /GATE-DEFINITION -->

### Step 2 — Assess state → build closeout plan

Apply the decision matrix from `references/closeout-workflow.md` to all
discovered artifacts. Assess in this order:

<!-- GATE-DEFINITION -->
**Where this step runs.** Item 1 below reads the PR from wherever you are.
Once it reports `MERGED`, create the private worktree from a freshly fetched
`origin/<base>` (`references/closeout-private-worktree.md` Steps A and B,
including moving any untracked closeout records into it) and run the rest of
Step 2, and Steps 3–8, from that worktree with `--project-root <worktree>`.
Records and work item state are then read from the base branch, never from the
PR branch checkout. For a WI or WS target with no PR, create the worktree before
reading any artifact state. Creating it and moving untracked records in is
staging, not a closeout edit: nothing is committed or pushed until Step 4's
confirmation. If the human declines at Step 4, `mv` the records back to the
session checkout and run `git worktree remove <path>` (no `--force`); no commit
exists, so nothing is stranded. When `/lrh-land` Step 7 inlines this skill it has
already created the worktree (its Step 6 ask covered that); use it rather than
creating a second one.
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
**1. PR state:**
```bash
gh pr view <pr-url> --json state,mergeCommit \
  --jq '{state: .state, commit: .mergeCommit.oid}'
```
- `MERGED` → proceed; record the commit SHA
- `OPEN` or `CLOSED` without merge → **abort** and report; do not proceed
  past this point
<!-- /GATE-DEFINITION -->

**2. Execution record(s):**
Find all execution records linked to this PR by `pr:` field:
```bash
git grep --untracked -lE "^pr: *[\"']?<pr-url>[\"']? *$" -- 'project/executions/*.md'
```
Some records quote the value (`pr: "https://..."`), and the end anchor keeps
`/pull/87` from matching `/pull/872`. Never use a bare `^pr: <pr-url>` match:
it misses quoted records, and a missed record can lead the "No execution
record" branch below to create a duplicate. This search uses `git grep` per
`AGENTS.md`, with `--untracked` because `/lrh-land` creates its backfill
record and runs closeout before committing it; a tracked-only search would
miss that record. Step 1's auto-detect uses the same form so that a record
created earlier in the session, but not yet committed, is still found.
If no records are found (common when `/lrh-implement` left `pr:` blank), do
not list every `in_progress` record: a repository can hold hundreds, and the
user would have to reject each one to reach the "No execution record" branch
below. Build a short candidate list instead.

*PR attribution IDs.* Collect the `WI-*` and `WS-*` IDs mentioned in the
PR's title, body, head branch, and commit messages, plus any WI ID carried
forward from Step 1. Branch names are usually lowercase, so uppercase the
branch and split it on `/` before matching:
```bash
gh pr view <pr-url> --json title,body,headRefName,commits \
  --jq '[.title, (.body // ""), (.headRefName | ascii_upcase | gsub("/"; "\n")),
         (.commits[] | .messageHeadline + "\n" + .messageBody)] | join("\n")' \
  | grep -oE '\b(WI|WS)-[A-Z0-9-]*[A-Z0-9]\b' | sort -u
```
Keep only IDs with a file under `project/work_items/` or
`project/workstreams/`. A branch can add a suffix after the ID (e.g.
`wi-foo-bar-fix`), so when an ID has no file, drop trailing `-SEGMENT`s
until one matches or nothing is left. For a WS hit, its `work_items:` count
too. The fallback below and the work-item attribution step further down both
use this list.

*Narrowed fallback.* Get the head branch's last segment as an execution-ID
slug, and the PR's open-to-merge window (starting at its earliest commit
when that predates the PR):
```bash
gh pr view <pr-url> --json headRefName,createdAt,mergedAt,commits \
  --jq '{slug: (.headRefName | split("/") | last | ascii_upcase | gsub("[^A-Z0-9]+"; "_")),
         start: ([.createdAt] + [.commits[].authoredDate] | min),
         end: .mergedAt}'
```
Then print the fields to match for every tracked `in_progress` record. Use
`git grep`, not `grep -r`: a filesystem search also reads untracked scratch
files (and nested worktree checkouts), which would show up as candidates and
inflate the left-out count below.
```bash
git grep -l '^status: in_progress' -- 'project/executions/*.md' | while read -r f; do
  printf '%s\t' "$f"
  awk 'NR>1 && /^---$/{exit} /^(execution_id|work_item|pr|created_at):/' "$f" | tr '\n' ' '
  echo
done
```
<!-- GATE-DEFINITION -->
A record is a candidate when any of these holds:

- Its `execution_id` contains `_<slug>`. This also catches the PR's side
  records (`_SELFREVIEW`, `_REVIEW`, `_CONFIRM`), including a diff-mode
  self-review record created before the PR opened. Skip this test when the
  slug is short or generic (`FIX`, `MAIN`, an auto-generated worktree name),
  since it would match unrelated records.
- Its `work_item` is one of the PR attribution IDs (a WI ID, or a WI listed
  by a WS hit).
- Its `pr:` is blank or a placeholder (empty, `null`, `""`, `pending`,
  `draft`) and its `created_at` falls between `start` and `end`. Compare
  instants, not strings: `created_at` values carry mixed UTC offsets, and
  `gh` reports UTC with a `Z` suffix.

If there are candidates, present them with the test each one matched and
ask which belong to this PR. If there are none, go straight to the "No
execution record" branch below without asking. Either way, say how many
other `in_progress` records were left out, and list all of them if the user
asks; that full list is the old fallback, still available on request.

For each matched record: check `status:` field. See decision matrix
in `references/closeout-workflow.md` for `in_progress` / `landed` / missing
actions.

**No execution record.** If the quote-tolerant `pr:` search above found
nothing, and the narrowed fallback is also empty, or the user says none of
its candidates (nor of the full list, if they asked for it) belongs to this
PR, the PR has no execution record at all. This is routine for a fix that
went from edit to commit to PR to merge without `/lrh-implement`, which is
what normally creates the record.
Plan to create one directly as `landed` at Step 5; do not just warn and stop.

**Inlined by `/lrh-land`:** do not plan a new record, and skip the
work-item attribution step and creation fields below. `/lrh-land` Step 7's
no-primary backfill path creates an `AD_HOC` record before it re-runs these
assessment steps, and this step's `pr:` search then finds it as an ordinary
`in_progress` record. Creating a record here as well would give the PR two.
In `/lrh-land` Step 6's preview pass, show the row as "none — `/lrh-land`
backfill `AD_HOC` record, created then landed", with the `agent` the backfill
will record and its `session_transcript` resolved at Step 3. That way the
values `/lrh-land` Step 7 later writes have been shown at its gate. A WI the
PR may belong to stays unresolved on this path; note it as a pending offer.

**Direct invocation only:**

- **Work-item attribution.** A PR that skipped `/lrh-implement` can still
  belong to a real work item, so look before defaulting to `AD_HOC`. Offer
  the PR attribution IDs collected above; for a WS hit, offer its
  `work_items:` as candidates. Default to `AD_HOC` when nothing matches.
  The user makes the final choice at Step 4, so this is a suggestion, not
  a decision. If the user picks a WI, the record goes in that WI's bucket and the WI, WS, and
  proposal assessments below apply to it as usual. If it stays `AD_HOC`,
  there is no WI to resolve.
- **Creation fields.** Propose the values the Step 4 gate shows:
  - `work_item`: the attribution above (`<WI-ID>` or `AD_HOC`).
  - `slug`: lower-kebab from the PR title or head branch, e.g.
    `audit-principle-13-wording`.
  - `agent`: the backend that did the work, not necessarily the one running
    closeout. Default to the current backend only if this session did the
    work; otherwise ask.
  - `instruction_source`: the WI path, or a short description such as
    `Ad-hoc user request (no /lrh-implement run); see PR #N`.
- **Prior run under this slug.** Run the pre-mint slug check for the
  proposed `slug` and `work_item` now, so its result is in the plan the
  Step 4 gate shows rather than discovered after it:
  ```bash
  lrh prompt check-execution --slug <slug> --work-item <WI-ID or AD_HOC> --project-root .
  ```
  Show the result under the new record's row: "no prior run", or every
  listed match with its `execution_id`, status, and `source`. The output
  lists every match, newest first, local and remote together (each match
  line ends `source=local` or `source=PR#<N>`), on exit `0` as well as
  exit `1`. Apart from unresolved recency, which forces exit `1` wherever
  the undated match sits, the exit code reflects only the newest match(es),
  so exit `0` (every newest match is `failed`, `reverted`, or `superseded`)
  can still list an older `landed` or `in_progress` match. Classify every listed match, on
  either exit code, before acting; never let one match decide the slug
  while another still needs checking:
  1. If any match, anywhere in the list and on either exit code, has a
     `planned` or unrecognized status, or the output says "BLOCKING
     (unresolved recency)" (a missing or malformed `created_at`): stop and
     ask the user to reconcile that record first. Do not adopt it as this
     PR's record, since `lrh prompt update-execution` only moves
     `in_progress` to `landed`, and do not create a new record around it.
     This is deliberately stricter than `check-execution`, which blocks on
     such a match only when it is the newest: an unresolved record
     anywhere in the slug's history is not safe to build a new record
     around.
  2. For every `landed` or `in_progress` match with `source=PR#<N>`: the
     record lives only on another open PR's head, so this checkout cannot
     land it. First confirm the checkout contains this PR's merge, since a
     local copy of a record always hides the remote copy at the same path.
     If `git merge-base --is-ancestor <merge-commit-sha> HEAD` fails (which
     cannot happen in a private worktree created after the merge, except when the
     merge has not yet reached `origin/<base>`), bring the private worktree up to
     date and re-run Step 2:
     ```bash
     git fetch origin
     git checkout --detach origin/main   # on main itself: git pull --ff-only
     ```
     If the checkout or pull refuses (local edits in the way, or a local
     `main` that has diverged), stop and report it; never stash, reset, or
     force. Then read each remote record's `pr:`:
     ```bash
     git fetch origin refs/pull/<N>/head
     git show FETCH_HEAD:<path> | grep -m1 '^pr:'
     ```
     - It names this PR: that PR #N is most likely a pending closeout PR
       for this one. Stop and report it, rather than creating a second
       record.
     - It is blank, `null`, or missing: whose record it is cannot be told.
       Show it with PR #N, say it may be a pending closeout PR for this
       one, and ask the user. If it is, stop and report as above, and
       never land it from this checkout; if it is not, treat it as other
       work; if the user is unsure, stop.
     - It names other work: never this PR's record; no question.
  3. For every `landed` or `in_progress` match with `source=local`: it may
     be this PR's own record that the searches above missed (for example a
     `landed` record with a blank `pr:`). Show each one and ask the user
     whether it is. If one is, treat it as a matched record (land it if
     `in_progress`, skip it if already `landed`) instead of creating one.
  4. When no match belongs to this PR: on exit `1`, propose a distinct slug
     and re-run the check; on exit `0`, keep the slug, and the match the
     tool names in its "Non-blocking: most recent match (...)" line becomes
     the new record's `rerun_of` (it picks one when several tie); show that
     value.

  Exit `2` or `3` means the check did not run: report it and do not read it
  as "no prior run". Step 5 always re-runs this check on the confirmed
  `slug` and `work_item`, and re-asks if the result changed.
<!-- /GATE-DEFINITION -->

See `references/closeout-workflow.md`'s "Creating a record when none exists"
section.

**3. Work item(s):**
```bash
find project/work_items/ -name "<WI-ID>.md"
```
Check which bucket (`proposed/` vs. `resolved/`) the file is in. See
decision matrix for actions.

<!-- GATE-DEFINITION -->
**4. Workstream (if linked from WI):**
Read the `related_workstreams:` field of the WI. For each workstream:
- Read `work_items:` from the WS file
- Check whether every listed WI will be resolved after this closeout. Treat
  WIs already marked `resolve and move` in the current plan as resolved —
  assess WS readiness from the **post-plan state**, not the current on-disk
  state. Check disk only for WIs not mentioned in the current plan.
- If all WIs resolve (on disk or planned) AND WS is in `workstreams/proposed/`
  or `workstreams/active/`:
  - Also read `exit_criteria:` from the WS file
  - Include the criteria list in the plan output as a sub-list below the WS
    row — the user must see the criteria at assessment time
  - Mark the WS as "offer closeout — exit criteria confirmation required at
    Step 4"
- If any WI would remain unresolved after this closeout → skip (not ready)

**5. Proposal (if WS would be closed):**
Read `related_design:` from the WS file; identify any proposals in
`project/design/proposals/proposed/`. If the WS would close AND the proposal
is still in `proposed/` → offer adoption.

**6. Open decisions on proposed work items:**
If this closeout records a decision about a `proposed` work item as still
open (in its closeout note, CHAIN-NOTE or report, or because the user names
one), plan a **mark blocked** action for that work item, even under an
`AD_HOC` record and even when the work item is not the PR's own (for
example, one a planning PR just filed). Add the clause
`Open decision: <question>` to its `blocked_reason` and set
`blocked: true`; it stays in `proposed/` and is never resolved by this
action. If the WI is also one this closeout would resolve (the PR's own
WI), do not pick silently: show both options at Step 4 and let the user
choose. If the user chooses **mark blocked**, drop that WI's
`resolve and move` action and re-run items 4–5 on the revised plan: a
workstream that only closed because this WI would resolve no longer closes,
and a proposal whose adoption depended on that closure is no longer
adopted. Show the revised plan before asking for final confirmation, as for
an `n` on the WS exit-criteria question. Plan it at Step 2 from everything the closeout will record,
including what the Step 8 report will say. If this closeout records a
decision as settled that a work item's
`blocked_reason` lists, plan an **unblock clause** action that removes only
that clause. Follow `lrh-work-item/references/work-item-schema.md`
§ Several blockers, and clearing them: never replace an existing reason,
and clear the flag only when the last clause goes. If that WI is also one
this closeout would resolve, the clause removal runs first (Step 5); if a
clause would remain, the WI cannot be resolved (`blocked: true` is valid
only on `proposed` and `active`), so show that at Step 4 instead of
planning the resolve. An open decision that
stays only in prose is exactly what lets a later session start that work
item.

Present the full plan as a table:

| Artifact | Current state | Intended action |
|---|---|---|
| PR #N | MERGED, commit `<sha>` | record commit |
| Execution record `<id>` | `in_progress` | update to `landed` |
| Execution record | none — no record exists for this PR | create new `<WI-ID or AD_HOC>` record directly as `landed` |
| WI `<WI-ID>` | in `proposed/` | resolve and move |
| WI `<WI-ID>` | in `proposed/`, a decision still open | mark blocked: add `Open decision: <question>` (stays `proposed`) |
| WS `<WS-ID>` | in `proposed/`, 1/2 WIs resolved | skip — not all WIs resolved |
| WS `<WS-ID>` | in `active/`, all WIs resolved | offer closeout — exit criteria confirmation required |
| PROP-`<slug>` | in `proposed/` | skip — governing WS not closing |
<!-- /GATE-DEFINITION -->

### Step 3 — Resolve session transcript

**Resolve a transcript value separately for each execution record matched in
Step 2** — a single PR can carry records from different backends (e.g. a
`codex_cloud` implementation record plus Claude-authored review-response/
confirm-fixes records), and stamping one resolved value onto every record
would misattribute provenance on whichever records don't share that backend.
Repeat the branch-and-resolve procedure below once per matched record, keyed
off that record's own `agent` field, and keep each record's resolved value
separate for Step 5.

A record Step 2 plans to **create** (no execution record), or the
`/lrh-land` backfill record its preview row names, has no file yet;
resolve its value the same way, keyed off the `agent` proposed in Step 2.
For a Claude.app agent, use path 1 only if this window did the work;
otherwise use path 2 (by PR) or path 3.

**First, branch on the execution record's `agent`** — the pointer scheme is
backend-specific, and running closeout from Claude must not associate the
current Claude window with work another backend produced:

- **Codex app** (`agent: codex_app`): the Claude env var and Claude session URL
  are the *wrong* session — do **not** use them. Resolve
  `codex-app:<task-or-thread-id>` when a durable Codex app task/thread
  identifier is available; otherwise leave `pending` if the session should be
  recorded later.
- **Codex Cloud** (`agent: codex_cloud`): resolve `codex-cloud:<task-id>` from
  the Codex run when available; otherwise leave `pending` if the task id should
  be recorded later.
- **Manual/no transcript backend** (`agent: manual`, or any other terminal
  non-retrievable value): use `none`.
- **Other non-Claude backend** (any other value): the Claude env var and
  Claude session URL are the *wrong* session — do **not** use them. Resolve
  the backend's own scheme-prefixed id if one is retrievable; otherwise use
  `none`. Skip the Claude-specific steps below.
- **Claude.app** (`agent: claude_app`, or absent/assumed Claude): resolve the
  host id with the steps below.

For a Claude.app session the canonical stored value is
`claude-app:<host-uuid-stem>` — the **host** session id (`local_<uuid>`,
`local_` stripped), not the child SDK id that names the JSONL file. Do **not**
use JSONL-filename auto-detection: on Claude.app sessions it returns the child
id, which differs from the host id on resumed/continued sessions and produces
a pointer that session-management tools cannot resolve.

<!-- GATE-DEFINITION -->
**Resolve it with `/lrh-session-id-claude`.** That skill owns the
resolution order, so it is not restated here. In summary:

1. **Same session — current window.** With no argument, the skill runs
   `lrh conversation current-claude-session-id` (reading
   `CLAUDE_CODE_HOST_SESSION_ID` directly only when the installed CLI lacks
   that subcommand) and reports the pointer with the session's title and
   branch from `get_session` (`"self"`).

   **Confirm before storing — the host id tracks the *current* window.**
   On a long, resumed, or forked session it can differ from the session that
   actually authored the work. Show the reported pointer, title, and branch
   and ask, e.g. "In-session host id is `claude-app:<stem>` (session
   "<title>", branch `<branch>`). Is this the session for this work?" If the
   user says no, continue to path 2 or 3. When they confirm, store it.

   **This is the only path that may also capture a child-id alias.** The
   skill reports the alias as *pairable* only here; pair it with the
   confirmed host id in `project/sessions/index.jsonl` at Step 5. Paths 2 and
   3 below resolve a host id belonging to a *different* window than the one
   running closeout right now, so this pairing must not be made there — see
   `references/closeout-workflow.md`'s "Session identity capture" section.

2. **Cross-session — by PR number, then branch or title.** When closing
   out on `main` after merge from a *different* session than the one that
   did the work, run `/lrh-session-id-claude <pr-url>`. It matches the
   session by `prNumber` via `list_sessions`, falls back to the PR's head
   branch and then its title, and asks the user to pick when several
   sessions match.

3. **Manual — pick from the session list.** If neither path yields a
   confident id, the skill lists candidates (title, branch, PR, last
   activity; archived sessions too when needed, plus the current session
   from `get_session`, since `list_sessions` excludes it) and the user picks
   one, or confirms `none`/`pending`. The Claude desktop app no longer
   exposes View > Copy URL, so there is no browser URL to paste; a
   `local_<uuid>` the user already has is accepted as the skill's argument.
   A session picked this way never gets a child-id alias.

4. **Sentinels — `none` vs `pending` (distinct, not interchangeable).**
   - `none`: the backend produced **no retrievable transcript** (e.g. a
     `codex_cloud` or `manual` execution). This is a **terminal** value — do
     not add a "update it later" reminder.
   - `pending`: a transcript exists but its id is **not yet known**. This is a
     **to-do** — include the Step 8 reminder to update it before archiving.

   Use `none` (not `pending`) whenever the backend simply has no session URL
   to resolve, so a finished record is never left looking like unfinished
   work. See the 2026-07-23 "Backend-Agnostic Session Pointer Grammar"
   decision-log entry and `project/executions/README.md`.

If `/lrh-session-id-claude` reports `session_transcript: pending` (the
resolver failed, or no host id was available), keep `pending` for that
record rather than guessing.

**If `/lrh-session-id-claude` is not installed**, run the same resolver
inline under the same restricted rule, never a bare env-var read:
`lrh conversation current-claude-session-id --format json`, falling back to
`$CLAUDE_CODE_HOST_SESSION_ID` only when the subcommand is unavailable
(`lrh` not found, or `lrh` reports it as an invalid choice). Any other
failure, or a `null` `session_transcript`, means `pending`.

### Step 4 — Confirm gate (human gate)

**When inlined by `/lrh-land` Step 6/7 with a preview already presented:**
do not ask this gate's question again merely because this step was reached.
Compare the live assessment above against the preview `/lrh-land` Step 6
already showed the human and got a reply to. If there is no material
divergence (same resolution text, same WS exit-criteria answer, no newly
appeared execution record, no WI/WS state change, no blocked mark or removed
clause beyond the preview — a differing merge-commit
SHA alone is never material, since the preview always expected it to be
filled in after merge), that upstream approval satisfies this gate
(`DEC-SINGLE-ASK-RUN-GATES`); continue to Step 5 without a second live
reply. If any material field differs, ask this gate live with a structured
diff, exactly as below. This special path applies only when `/lrh-land`
provided a preview; direct `/lrh-closeout` invocation always uses the
normal live gate below.
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
Before touching any files, show the user:

- PR URL, state (`MERGED`), and commit SHA
- The full closeout plan table (from Step 2)
- Resolved session transcript value for **every** matched execution record
  from Step 3, enumerated by execution ID — not a single summary value.
  Step 3 resolves a value per record (Step 5 writes each to its own
  record), so showing only one here would let the user confirm without
  ever seeing what gets written to the others.
- For a record to be **created** because none exists (Step 2's "No
  execution record"): the user is confirming record creation, not a status
  change, so show the fields `/lrh-implement` Step 9 would have set:
  `work_item` (`<WI-ID>` or `AD_HOC`), `slug`, `agent`,
  `instruction_source`, `session_transcript`, and `status: landed` with the
  `pr` and `commit` above. Then ask the attribution question directly, even
  when the default is `AD_HOC`: "No execution record exists for this PR.
  Does it belong to a work item (candidates: `<IDs from Step 2, or none
  found>`), or should the record go in `AD_HOC`?" If the user names a WI,
  set `instruction_source` to its path, re-run Step 2's WI, WS, and
  proposal assessments for it, ask for its `resolution:` text (below), and
  show the revised plan before final confirmation.
- For any WI being marked blocked, or having a clause removed: the full
  `blocked_reason` and `blocked` value that will be written, so the user
  sees the edit to `main` before it happens.
- For any WI being resolved: the `resolution:` text to be written. If the
  user has not already stated it, ask: "What should the `resolution:` note
  say for `<WI-ID>`?" (one-line summary; e.g., `"Implemented and merged in PR #342 (commit abc1234)"`)
- The closeout-triggered archive-sync command that will run after confirmed
  control-plane edits and before validation:
  `lrh sessions closeout-sync --project-root .`. Include any explicit
  `--archive-root`, `--claude-projects-root`, or `--exports-dir` values if
  the user provided them for this closeout.

**WS exit criteria confirmation:** for any WS where closeout is being offered,
display the full `exit_criteria:` list (already shown at Step 2, repeated here
for the gate) and ask:

> "Are all of these WS exit criteria met? [y/N]"

Only include the WS closeout action in the confirmed plan if the user answers
`y`. If the user answers `n` or expresses doubt about any criteria, remove WS
closeout from the plan — and also remove any proposal-adoption action whose
offer depended on that WS closing — then note which criteria blocked it. Show
the revised plan before asking for final confirmation.

**Wait for explicit confirmation before touching any files.** If the user
redirects, updates the resolution text, or asks to skip an action, adjust the
plan and show it again.
<!-- /GATE-DEFINITION -->

**Valid replies** (Step 4 gate; shown per Gate presentation below):
"Run closeout" · "Adjust plan" · "Stop". When a workstream closeout is offered: "Yes, criteria met" · "Skip WS closeout" · "Stop". "Skip WS closeout" is an `n` to the criteria question: drop the workstream closeout (and any dependent proposal adoption), show the revised plan, and wait for a fresh answer, as this step already requires.

### Step 5 — Execute confirmed actions

<!-- GATE-DEFINITION -->
Execute all confirmed actions. Abort on any error rather than partially completing.
Run every command in this step, and every file edit, in the private worktree
(`--project-root <worktree>`), not in the session checkout.
<!-- /GATE-DEFINITION -->

**Execution records** (for each record marked `update to landed`):

Call the CLI to update all four fields atomically, using **that record's own**
resolved transcript value from Step 3 — not a value resolved for a different
record on the same PR:

```bash
lrh prompt update-execution \
  --execution-id <execution-id> \
  --status landed \
  --pr <pr-url> \
  --commit <merge-commit-sha> \
  --session-transcript <this-record's-resolved-value-from-step-3> \
  --project-root .
```

The `--execution-id` is the `execution_id:` field value from the record
(e.g. `2026_06_28_11_30_26_WI_PROMPT_CLI_CLOSEOUT`). The command finds the
record by scanning `project/executions/**/*.md`, updates the four frontmatter
fields in-place, and prints `updated: <path>` on success.

See `references/closeout-workflow.md` for valid field values and the
`session_transcript:` `pending` convention.

**New execution record** (if Step 2 found none and the user confirmed
creating one):

Do **not** use `lrh prompt update-execution` here: it only moves an existing
`in_progress` record to `landed` and errors when there is no record. Check
the confirmed slug for a prior record, mint a prompt ID in the confirmed
bucket, check it, then create the record already landed in one call:

```bash
lrh prompt check-execution --slug <slug> --work-item <WI-ID or AD_HOC> --project-root .
lrh prompt label --work-item <WI-ID or AD_HOC> --slug <slug> --project-root .
lrh prompt check-execution --prompt-id "<prompt-id>" --project-root .
lrh prompt record-execution \
  --prompt-id "<prompt-id>" \
  --work-item <WI-ID or AD_HOC> \
  --slug <slug> \
  --status landed \
  --pr <pr-url> \
  --commit <merge-commit-sha> \
  --agent <agent> \
  --instruction-source "<instruction-source>" \
  --session-transcript <this-record's-resolved-value-from-step-3> \
  --project-root .
```

<!-- GATE-DEFINITION -->
Run the slug check before `lrh prompt label`: `label` mints a fresh
timestamped ID every call, so the `--prompt-id` check after it can only
catch an ID collision, never an earlier run under the same slug
(`DEC-PRE-MINT-SLUG-IDEMPOTENCE-DEFAULT`). The slug check searches the
checkout and open PRs. Step 2 already ran it and the plan showed its
result; this run confirms that result still holds for the confirmed `slug`
and `work_item`:

- Same result as the plan showed: proceed. On exit `0` with a match listed,
  add `--rerun-of` to `record-execution`, set to the match the tool names
  in its "Non-blocking: most recent match (...)" line, as shown at the gate.
- A different result (the user changed `slug` or `work_item` at Step 4, or
  a record appeared since Step 2): stop, show the new result and the
  `rerun_of` value it implies, and re-ask before creating the record.
  Classify every listed match the way Step 2's "Prior run under this slug"
  does, on exit `0` as well as `1`: a `planned`, unrecognized, or
  unresolved-recency match anywhere in the list stops for the user to
  reconcile it, and is never adopted or built around; any `landed` or
  `in_progress` match with `source=PR#<N>` whose `pr:` names this PR stops
  as a pending closeout PR, and one whose `pr:` is blank, `null`, or
  missing is shown to the user, stopping the same way if it is this PR's
  or the user is unsure; any such match with `source=local` is this PR's
  record if the user says so. When no match belongs to this PR, exit `1`
  means pick a distinct slug and re-confirm, and exit `0` keeps the slug
  with the tool's "most recent match" as `rerun_of`.
- `2` (usage error) or `3` (the check itself failed): stop and report. Do not
  read either as "no prior record".

For the `--prompt-id` check, the expected result is exit 1 with "No execution
records found for prompt_id." — that is the go-ahead, not an error. Any other
result (exit 0 with a record listed, or another failure): stop and report
rather than creating a second record. Step 2's `pr:` search is the main
duplicate guard; the slug check covers an earlier run under the same slug,
and the `--prompt-id` check a prompt-ID collision. `record-execution` prints the new file's path. Replace
its `TODO` body sections with an after-the-fact account:
<!-- /GATE-DEFINITION -->

- `# Summary`: what the PR changed, in one or two sentences.
- `# Result`: that the work was done without `/lrh-implement`, so this record
  was created at closeout; the PR and merge commit; and the attribution
  decision from Step 4 (the WI chosen, or `AD_HOC` and why).
- `# Validation`: checks known to have run (PR CI, local runs named in the PR),
  or "not recorded" when unknown. Do not invent results.
- `# Follow-up`: deferred work, or "None".

The new record then gets the same session identity capture as any other
record, below.

**Session identity capture** (only for records where Step 3's Claude.app
branch — paths 1, 2, or 3 — resolved a confirmed host-uuid-stem; the
host-to-PR association is worth recording for any of those three paths):

```bash
lrh prompt record-session-alias \
  --host-id <host-uuid-stem-confirmed-in-step-3> \
  --child-id <child-id-reported-as-pairable-in-step-3> \
  --title "<title-from-step-3>" \
  --branch <pr-head-branch> \
  --pr <pr-url> \
  --project-root .
```

Take `--title` from what `/lrh-session-id-claude` reported at Step 3, and
`--branch` from the PR's head branch (`gh pr view <pr-url> --json
headRefName`), not from the app-recorded branch, which can be stale when a
session switched branches inside its worktree. Omit `--title` when it was
reported unavailable. (The index's `title` and `branch` are
latest-value-wins; passing them here is what keeps sessions first indexed at
closeout from having none, and using the PR's head branch keeps closeout
from overwriting a correct branch with a stale one.)

**Skip this step entirely** for records resolved via Step 3's `codex_app`,
`codex_cloud`, `manual`, or other-non-Claude-backend branches. The
`codex_app`/`codex_cloud`/`manual` branches resolve to `codex-app:<id>`,
`codex-cloud:<id>`, `pending`, or `none`; the catch-all other-non-Claude
branch may resolve to a different backend's own scheme-prefixed id
instead. None of these — nor any other non-Claude-backend pointer value,
whatever its exact form — is a usable `--host-id`; the value this flag
expects is specifically the Claude.app host-uuid-stem paths 1/2/3 above
resolve. There is no analogous alias mechanism for non-Claude backends; do
not pass any non-Claude-backend pointer value as `--host-id`.

**Omit `--child-id` entirely** (do not pass the flag) for records resolved
via path 2 (`list_sessions` by PR) or path 3 (picked from the session
list) — pairing a cross-session host id with the *current* window's child
id would record a false alias. The command and its underlying merge both
treat a missing child id as "nothing to add here," not as an error, so the
host id and PR are still captured on those paths; only the alias is
withheld. See
`references/closeout-workflow.md`'s "Session identity capture" section.

**Blocked marks** (for each WI marked `mark blocked` or `unblock clause`).
Apply these **before** any `resolve and move` below, so every edit targets
the WI's `proposed/` file while it is still there:

<!-- GATE-DEFINITION -->
Edit the WI's frontmatter in place, in its `proposed/` file; never move it.
Write the `blocked` and quoted `blocked_reason` values shown at Step 4,
following `lrh-work-item/references/work-item-schema.md` § Several blockers,
and clearing them. Commit the edit in the closeout commit, with the
execution-record updates.
<!-- /GATE-DEFINITION -->

**Work items** (for each WI marked `resolve and move`):

<!-- GATE-DEFINITION -->
A WI may be resolved only once it is unblocked: `lrh validate` rejects
`blocked: true` outside `proposed` and `active`. If a WI marked
`resolve and move` is still `blocked: true` after the blocked marks above
(a clause remains), do not resolve it here; Step 2 should already have
shown this at Step 4, and if it did not, stop and ask.
<!-- /GATE-DEFINITION -->

Edit the frontmatter in-place:
- `status: proposed` → `status: resolved`
- `resolution:` → set to the confirmed resolution text

**Always quote free-text frontmatter scalar values when writing
`resolution:`.** Never write bare prose directly after `key:` — an
unquoted colon (e.g. `resolution: Fixed X: did Y`) or an unquoted ` #`
(e.g. `resolution: Implemented in PR #614`) changes meaning or truncates
silently under real YAML. Wrap the value in quotes instead, e.g.
`resolution: 'Implemented and merged in PR #614'`. `lrh validate`'s
`FRONTMATTER_LINT_UNSAFE_SCALAR` warning catches this after the fact
(`WI-FRONTMATTER-MIGRATION-LINT-GUARD`), but writing it quoted the first
time avoids the warning entirely.

Then move the file:
```bash
mv project/work_items/proposed/<WI-ID>.md project/work_items/resolved/<WI-ID>.md
```

Do not use `cp` — a copy in both locations triggers `WORK_ITEM_ID_DUPLICATE`
in `lrh validate`.

<!-- GATE-DEFINITION -->
**Workstream** (if offered closeout and user confirmed):

Edit the frontmatter in-place:
- `stage:` → `stage: closed`
- `status:` → `status: resolved`

Then move from whichever bucket the WS was found in at Step 2 (`proposed/` or
`active/`):
```bash
mv project/workstreams/<current-bucket>/<WS-ID>.md project/workstreams/resolved/<WS-ID>.md
```

**Proposal** (if offered adoption and user confirmed):

Edit the frontmatter in-place:
- `status: proposed` → `status: adopted`
- `implementation_status: not_started` → `implementation_status: implemented`
- `implemented_by:` → set to the list of implementing WI IDs (e.g., `[WI-SKILLS-LRH-CLOSEOUT]`)

Then move the entire proposal directory:
```bash
mv project/design/proposals/proposed/<slug>/ project/design/proposals/adopted/<slug>/
```
<!-- /GATE-DEFINITION -->

<!-- GATE-DEFINITION -->
**Closeout-triggered session archive sync** (always run after confirmed
control-plane actions and before validation):

```bash
lrh sessions closeout-sync --project-root .
```

If this closeout needs an explicit archive root, Claude projects root, or export
zip directory, pass the corresponding flags (without `--exports-dir`, export
zips are read from `<archive-root>/incoming/<repository name>/`):

```bash
lrh sessions closeout-sync \
  --project-root . \
  --archive-root <private-archive-root> \
  --claude-projects-root <claude-projects-root> \
  --exports-dir <export-zip-directory>
```

The command prints a human-visible outcome and may update the private local
archive and `project/sessions/index.jsonl`; it must not print raw transcript
bodies. If it exits non-zero, stop and report the error before committing. Do
not silently skip it unless the user explicitly asked for a dry-run or disabled
archive sync for this closeout. For a dry-run, use `--dry-run` and record that
no archive writes were attempted.
<!-- /GATE-DEFINITION -->

### Step 6 — Validate

```bash
lrh validate
```

<!-- GATE-DEFINITION -->
If any errors are reported: stop, report each error to the user, and ask how
to proceed. Do not commit with `lrh validate` errors.

If clean (0 errors, 0 warnings): proceed to Step 7.

### Step 7 — Session reflection

Before asking the user anything, review this session's actual changes and
decisions — corrected assumptions, discovered conventions or gotchas,
design decisions and their rationale, anything a fresh session would have
no way to re-derive from code or git history alone. Apply the same bar the
auto-memory system already uses: surprising, non-obvious, durable, and not
already fully captured by an existing memory or derivable by reading the
current project state.

Draft 0-3 candidate suggestions from that review. Each candidate is one
line naming the rule or fact, plus one line of why it matters. If nothing
in the session clears that bar, say so explicitly — do not silently skip
straight to asking.

Then present the candidates (or the explicit "nothing stands out" finding)
and ask: "Does this look right — anything to add, edit, or drop?"

If candidates were presented and the user confirms, adds, or edits: write
each one with `lrh memory write <name> --description "..." --type <type>
--agent <agent-backend>`, one candidate per name. This validates
frontmatter and updates `MEMORY.md` in the same operation — do not write
the memory file and index entry by hand; that is exactly the unvalidated,
unindexable-by-mistake path `PROP-LRH-MEMORY-COMMAND` exists to close.
See `lrh memory write --help` for the full flag reference.

If the user declines all candidates, or confirms the "nothing stands out"
finding with no additions: proceed to Step 8 without writing anything.
Confirming that nothing stands out is not itself content to persist — only
write when there is an actual candidate or user-supplied fact to record.

### Step 8 — Report and commit

Commit all closeout changes in the private worktree, then get them to the base
branch by one of the two routes in `references/closeout-private-worktree.md`:

```bash
git add <explicit paths>   # never `git add -A` or `git add .`
git commit -m "chore(closeout): <summary of actions> (PR #N)"
```

Stage a record created at Step 5 (and any moved WI, WS, or proposal file) by
explicit path. Then run that reference's Steps D–H: record the commit SHA and
check that `origin/<base>..<sha>` holds only closeout commits touching only
closeout paths; read base-branch protection (rulesets **and** classic); push
the SHA directly (`git push origin <sha>:refs/heads/<base>`, never `HEAD`) when
the base does not require a pull request, or by the closeout-PR route when it
does; stop and report when protection cannot be determined or the harness
denies the push; and remove the worktree only after the push is confirmed.
No local branch is created or deleted.
<!-- /GATE-DEFINITION -->

Report to the user:

- Each action taken (file edited, file moved, validation result)
- The closeout-triggered archive sync result, including whether it was a real
  run or `--dry-run`
- Commit SHA, the route taken (direct push, or closeout PR with its URL), and
  the worktree path if it was left in place
- If any `session_transcript` is still `pending`: remind the user to update it
  with the durable pointer for that record's own backend before archiving the
  session. For Claude.app records, that pointer is `claude-app:<host-uuid-stem>`
  (from `/lrh-session-id-claude`, with `local_` stripped). For Codex
  app or Codex Cloud records, use the corresponding `codex-app:` or
  `codex-cloud:` pointer when available. Do **not** add this
  reminder for `none` — that value is terminal.

**Memory written (Step 7 outcome):** state explicitly whether memory was
written this session. If yes: include a one-line summary of each memory
persisted (e.g., "Memory written: feedback on WS premature closure —
`feedback_closeout_ws_exit_criteria.md`"). If no: "Memory: nothing written
this session."

**Pending offers:** re-state any action that was offered during the skill run
but was not included in the confirmed plan. For each skipped action, give a
one-line reason:
- "WS `<WS-ID>` closeout: skipped — `<WI-ID>` and `<WI-ID>` still unresolved"
- "Proposal `<slug>` adoption: skipped — governing WS not closing"
- Any offer the user deferred at Step 4

If no offers were skipped, omit this section.

**Session-wide check (just before the archival offer):** recommend that the
user run `/lrh-work-remains` before archiving, when that skill is available.
Closeout sees only its target's artifact chain; `/lrh-work-remains` checks
the whole session. Make the recommendation whether or not "Pending offers"
is non-empty. It is a recommendation only: never invoke `/lrh-work-remains`
from closeout.

**Transcript archival offer:** offer the
backend-appropriate local transcript archival/export workflow when one is
available. Always make this offer, whether or not offers are pending —
archiving preserves a volatile local transcript, and withholding it risks
permanent loss. When the "Pending offers" section above is non-empty, word
the offer so it does not read as the session being finished: say that
archiving preserves this session's transcript as it stands and does not
resolve the offers listed above. When that section was omitted, make the
offer without that qualifier.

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

Any work item this closeout marked blocked (Step 5 "Blocked marks") is
open by definition: name its `blocked_reason` and ask about that, not about
implementing it.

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

- [ ] PR state verified as `MERGED` before any files were touched
- [ ] Decision matrix applied to all discovered artifacts
- [ ] Session transcript value resolved (or `pending` confirmed)
- [ ] User confirmed at Step 4 before any files were touched
- [ ] If no execution record existed: the user answered the WI/`AD_HOC`
      attribution question at Step 4, and the record was created with one
      `lrh prompt record-execution --status landed` call (not
      `update-execution`; never when inlined by `/lrh-land`)
- [ ] Each file read before editing; no partial edits
- [ ] `lrh sessions closeout-sync --project-root .` ran after confirmed
      actions and before validation, or an explicit user-approved dry-run/skip
      was recorded
- [ ] `mv` used for WI/WS/proposal moves (not `cp`)
- [ ] `lrh validate` reports 0 errors before commit
- [ ] Closeout committed in a private worktree (not the session checkout) and
      pushed by explicit SHA, directly to the base branch or by a closeout PR
      when the base requires one; the range and path check ran before the push
      and the worktree was removed only after the push was confirmed
- [ ] `session_transcript: pending` reminder included in report if applicable
- [ ] `/lrh-work-remains` recommended, not invoked, just before the
      transcript archival offer when that skill is available
- [ ] Transcript archival offer made after the Pending offers section, with
      the not-resolved wording when that section was non-empty

---

<!-- GATE-DEFINITION -->
## What This Skill Does Not Do

- Does not close GitHub PRs — the skill records an already-merged PR; closing
  is a human action.
- Does not automatically write memories — Step 7 prompts the user; writing
  is always opt-in.
- Does not enforce WS exit criteria programmatically — prose criteria are
  human-authored and cannot be machine-checked. The skill surfaces them at
  Step 2 and requires human confirmation at Step 4, but the judgment is the
  user's.
- Does not automate the `resolution:` prose — the one-line summary is
  human-authored and confirmed at Step 4.
- Does not handle the design or instruction phases — those remain
  `/lrh-design`, `/lrh-proposal`, and `/lrh-implement`.
- Does not handle abandoned WIs (WI with no PR ever opened) — warns and
  leaves for human resolution.
- Does not open a PR by default — closeout commits are pushed directly to the
  base branch. A closeout PR is opened only when the base branch requires a
  pull request (or the human chooses it after a stop), and no local branch is
  ever created or deleted.
- Does not see the whole session — only the artifact chain of the target it
  was given (a PR, work item or workstream), so a clean closeout report does
  not mean the session's other work is finished. `/lrh-work-remains` is the
  session-wide check.
<!-- /GATE-DEFINITION -->

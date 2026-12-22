---
id: PROP-LRH-SESSION-STEWARD
type: design_proposal
title: "LRH Session Steward — Scoped Triage, Closing, and Digest of Claude Code Desktop Sessions"
status: proposed
created_on: 2026-12-03
updated_on: 2026-12-19
implementation_status: not_started
implemented_by: []
supersedes: []
superseded_by: null
related_design:
  - "project/design/proposals/proposed/invocation-and-gate-reset/00_proposal.md"
  - "project/design/proposals/adopted/lrh-assistants/00_proposal.md"
  - "project/design/proposals/adopted/lrh-export-session-id-skill-families/00_proposal.md"
  - "project/design/meta_control_plane_mvp_spec.md"
  - "src/lrh/skills/lrh-pr-triage/SKILL.md"
  - "src/lrh/skills/lrh-closeout/SKILL.md"
---

# LRH Session Steward

## Summary

This proposal adds a **session steward**: a Claude Code desktop session that
triages the maintainer's other Claude Code sessions, gathers the ones waiting
on the maintainer into a digest of ready-to-type replies, closes finished ones
(verify, harvest loose ends, export, archive with the maintainer's yes), and
starts sessions for queued tasks. Looking needs no *run*; closing happens
within a scoped one (Decision 5). It is delivered as
a `/lrh-steward-*` skill family over a thin, deterministic `lrh steward` CLI,
plus a reusable report-only `/lrh-session-triage` skill.

## Background / Motivation

The maintainer runs one Claude Code session per task or workstream across many
repositories (LRH, LCATS, Taurworks, Taurcode, Replication Vector, Velumin and
others). By 2026-12-03 about 98 sessions were open. Finished sessions were
never closed, questions waiting on the maintainer went stale, and loose ends
(unlanded execution records, leftover branches, lost scratchpad deliverables)
were recorded nowhere.

On 2026-12-03 a "controller" session piloted the role by hand: it closed 17
sessions with exports, ran two batch closes, judged six sessions without waking
them and compared with their own reports, produced a needs-you digest, and
started one session from a queue. Its private runbook, inbox, close log and
write-ups live under the session archive
(`~/.local/share/lrh/session-archive/claude/triage/`), not in this repository.
The pilot showed the procedure works but is laborious and error-prone by hand:
one verdict checked the wrong repository's PR (the desktop app's `prNumber`
carries no repository); waking sessions can move their worktrees; scratchpad
deliverables disappear; sessions take unapproved actions (a merge, a memory
rule) that only waking them revealed; and sessions judged finished without
waking them turned out to be waiting on an open question or an outside
contributor.

The requirements were agreed with the maintainer and recorded privately in
`claude/triage/2026/12/2026-12-03-controller-requirements.md` (R1–R13). This
proposal records the resulting design. It sits beside Stage 5b ("Session and PR
triage") of `PROP-INVOCATION-AND-GATE-RESET`: Stage 5b is a one-off triage
inside the gate reset; the steward is a standing tool that Stage 5b can use.

## Prior Art Check

### Duplication search
- In-repo: No existing implementation found. Related: `/lrh-closeout` already
  resolves a session through the desktop app's `list_sessions`/`get_session`
  (`src/lrh/skills/lrh-closeout/SKILL.md:335-342`); `/lrh-pr-triage` is the
  report-only single-PR analogue; `lrh sessions` reconciles the session archive
  but does not triage; `PROP-LRH-ASSISTANTS` defines persistent roles but its
  framework is partial (`WS-LRH-ASSISTANTS` active).
- Sibling repos: None identified (maintainer confirmed no session tooling exists).
- External libraries: None identified. The Claude desktop app supplies the
  primitives (list/get/events/archive sessions, transcript search, sidebar
  groups); Claude Code's built-in `/steward` watches a single PR only.
- Recommendation: Proceed.

### Demand search
- Work items: Found: `WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME` — acceptance
  "Related open PRs and live sessions are triaged with go/no-go decisions"
  (the steward is a tool for this; it does not satisfy the item).
- Proposals: Found: `PROP-INVOCATION-AND-GATE-RESET` Stage 5b — "Session and PR
  triage: related × go/no-go across open PRs and live sessions" (sibling, not
  satisfied).
- Backlog: No matching entries.
- Recommendation: Link both; close nothing.

## Design Decisions

### Decision 1: Skills drive sessions; a thin CLI does everything deterministic

Session operations (list, message, start, archive) exist only as Claude desktop
app tools, so a Python CLI cannot perform them. Options: put everything in skill
prose; or split judgment and session access (skills) from deterministic work
(CLI), as `/lrh-config-gates` does over `lrh chain-defaults status`
(`src/lrh/skills/lrh-config-gates/SKILL.md:32`).

**Chosen: the split.** The CLI does run records, leases, scope resolution, inbox
ID allocation, close-log appends, evidence gathering and the transcript scan,
emitting JSON; skills hold judgment, session access and every gate. Rationale:
the pilot's one evidence error (LCATS #502 read as LRH #502) was a mechanical
step done by hand. Consequence: the skills work only in the Claude desktop app.

### Decision 2: Naming — `/lrh-steward-*`, `lrh steward`, and the role "session steward"

Options: controller, steward, session-steward, desk, coordinator, orchestrator,
dispatcher, triage. Coordinator and orchestrator collide with the meta spec
("coordination layer"; excludes "agent orchestration",
`project/design/meta_control_plane_mvp_spec.md:5,18`); dispatcher is the export
family's term for a routing skill; triage is taken by `/lrh-pr-triage` and the
Serve operational triage; controller sits close to "control plane" and implies
authority the role does not have.

**Chosen: "steward".** It is LRH's existing role noun (`ASST-SERVE-INTERFACE-STEWARD`)
and means caretaking on someone else's behalf. Commands use the short verb-first
prefix (per `PROP-LRH-EXPORT-SESSION-ID-SKILL-FAMILIES` Decision 1). Claude Code's
built-in `/steward` is a known near-neighbour.

### Decision 3: Skill set

Version 1:
- `/lrh-steward-start` — open a run with a scope (calls `lrh steward init` lazily).
- `/lrh-steward-resume` — take over a run from its handoff.
- `/lrh-steward-triage` — the survey, read-only: judge the open sessions without
  waking them, then show a threads × lifecycle table and the archive
  candidates. It never archives.
- `/lrh-steward-digest` — the full report, read-only by default: the survey
  table, where things stand (what to read first, then one-click replies, then
  more involved work), and the archive candidates. Named "digest", not
  "respond": the steward never relays approvals.
- `/lrh-steward-archive` — archive finished sessions: wake, plan, validate,
  ask, act (Decision 11). Only the maintainer can start it
  (`disable-model-invocation: true`).
- `/lrh-session-triage <session>` — judge one session, report-only (verdict,
  evidence, hard stops and review flags, loose ends, what archiving touches,
  recommendation). Before recommending a close it wakes the session (Decision 7).
  Reusable outside a steward; sibling of `/lrh-pr-triage`.

Later: a `/lrh-steward` delegating dispatcher and `/lrh-steward-queue`. There is
no init skill; init is mechanical and fewer skills mean fewer near-duplicate
descriptions competing for auto-invocation.

*Amended 2026-12-19:* triage used to archive approved rows itself ("closing is
part of triage"). It is now read-only, and closing has its own skill, so that a
survey Claude may start on its own can never archive. Options for the combined
report: the digest's default; the dispatcher, brought forward; a new
`/lrh-steward-status`. **Chosen: the digest's default**, since the digest needs
the survey's judgments anyway. `/lrh-steward-status` would be confused with
`lrh steward status`, which reports runs. The dispatcher can be added later as a
manual-only alias, whose description takes up none of Claude's context
(<https://code.claude.com/docs/en/skills>, "Control who invokes a skill").

### Decision 4: Authority and gates

Options for gates in other sessions: relay approvals; scoped standing
authorization via chain-defaults; ready-to-type replies; app-attested approvals.
Relayed approvals are refused by sessions today, and `DEC-AGENT-EXECUTED-MERGE-GATE`
requires in-session merge authorization.

**Chosen: ready-to-type replies, gathered into one digest**, plus a separate
feature request to the app vendor for attested approvals. The steward may alone:
read sessions, send read-only requests, check git/GitHub, write its own store,
and start a session for a queue row the maintainer approved. Archiving, gates
in other sessions, filing in any repository, deleting branches or worktrees,
discarding work and environment changes always need the maintainer. Each such
write sits behind a confirm gate inside the skill, per the LRH skill pattern
(`src/lrh/skills/lrh-create-skill/references/lrh-skill-pattern.md:52-58`).

Transcript exports are approved as part of the plan the maintainer approves:
the batch table names each session and its export destination, and the
steward exports only the approved rows. Before each export it checks the plan
mechanically; a row that has changed is left out of the batch, and the steward
asks again about it, with the difference, in a new plan (Decision 11;
`PROP-LRH-GATE-POLICY` Decision 3). An overwrite (`--force`) always needs its
own explicit confirmation, as `/lrh-export-claude` requires.

*Amended 2026-12-19 — messages that ask a session to ask.* The pilot added
three messages. Each asks a session to put a question to the maintainer; none
carries an answer:

- **Re-ask:** show your pending text question again as a question box.
- **Re-offer:** offer your next item as a question box that names
  `/lrh-execute <id>` or `/lrh-land <PR>`, after checking that nothing it needs
  is still open.
- **Raise an issue:** the step you are about to take duplicates other work,
  should wait, or has a problem; check these facts, then ask the maintainer how
  to proceed.

Options: one yes per report; standing permission; permission given by a typed
flag. **Chosen: the typed flag.** By default the digest sends nothing and lists
the messages it would send. When the maintainer types
`/lrh-steward-digest --ask`, it sends the re-asks and re-offers without a second
gate, because their wording is fixed apart from the topic or item. It always
shows the text of a raised issue and waits for a yes, with or without `--ask`,
because the steward writes those facts. A digest that Claude started never
sends, whatever its arguments.

Every message uses a fixed template from the skill's reference file. Its fixed
opening line lets a later scan see that the session was already asked. The
steward never writes the question box, suggests an answer or relays one. It
skips sessions that are working, were interrupted by the maintainer, were
already asked, are about to be archived (a message counts as activity), or hold
a real decision; only a raised issue may go to a session holding a real
decision. It also skips a session that another active run owns, or whose
ownership is in conflict (Decision 5). The nudge planned in
`WI-LRH-STEWARD-GATE-NUDGES` should use this message step rather than add a
second one; that work item sets its gate and its own skip rules.

### Decision 5: Runs, overlap and leases

A run is a record naming the steward session, its scope (repositories or
folders, sidebar groups, categories), status and handover links. Runs may
overlap so a machine-wide steward can sit above narrower ones. Specificity
order: single session > subproject/folder > repository > machine; the most
specific active run owns a session, broader stewards delegate, acting only with
explicit authorization and warning when both send commands. Equal specificity is
flagged and neither acts.

**Chosen: resolution in the CLI, with a renewable lease** (`heartbeat_at`,
stale after about 24 hours), following the lease pattern used for leader
election (e.g. Kubernetes `Lease`). Without a lease, staleness depends on the
model remembering to update a file.

*Amended 2026-12-19 — runs are for acting, not for looking.* Triage and digest
need no run or lease: they write snapshots with `run_id: null`, and create the
store with `lrh steward init` if it is missing. They take an optional
`--scope`, which filters what is shown (`PROP-LRH-WORK-DASHBOARD` Decision 5);
the default is every session on the machine. A run is needed to write a
run-tagged inbox or close-log row, and so to archive, or to hold a scope over
time. `/lrh-steward-start` and `/lrh-steward-resume` therefore serve long-lived
stewardship and handover, and no other skill waits for them.

Options for an archive batch: require an open run, or open one per batch.
**Chosen: use this session's own open run for the rows it owns, and a
short-lived run for the rest**, scoped to exactly those sessions. Ownership is
checked first, with `lrh steward status --session --folder --repository` (all
three, because a folder or repository run matches only when that value is
given). A session that another active run owns, or whose ownership is in
conflict, is skipped and named; a new session-scoped run would otherwise outrank
the run that owns it. When the folder is gone, the repository comes from the
session's known PR; if it is still unknown, a repository run could own the
session unseen, so the session is skipped and named too. The short-lived run is
opened before any session is woken, so that its sessions are claimed while they
are woken and while the plan waits for a yes, and ownership is checked again at
each validation (Decision 11). A lease goes stale after 24 hours, so the
claiming run is renewed (`lrh steward renew`) before each validation; renewal
refuses if another run has taken over a stale run's scope. The short-lived run
is closed with `lrh steward handover`, the batch result being its handoff text,
even when nothing was approved.

### Decision 6: Store

Options: keep the pilot's `<archive-root>/claude/triage/`; a new
`claude/steward/`; the LRH meta workspace now.

**Chosen: keep `claude/triage/`**, resolved through the existing
`resolve_archive_root` (`src/lrh/prompt_workflow_sessions.py:666`).
`lrh steward init` is idempotent and adopts existing files without overwriting.
Layout: `runs/<run-id>.md` (Markdown + YAML frontmatter, CLI-owned fields,
handoff in the body), shared `inbox.md` and append-only `session-close-log.md`
with rows tagged by run id, `snapshots/`, `digests/`, `rescued/`, and `plans/`
for archive plans (Decision 11, added 2026-12-19); exports stay in
`claude/exports/`. The meta workspace is the later home, once its MVP scope
(which excludes agent orchestration) is widened.

### Decision 7: Judging sessions — triage without waking; wake before every archive proposal

The pilot's batch 2 matched session verdicts 6 of 6 without waking, but waking
revealed unapproved actions in 3 of 6. Later piloting (2026-12-03/04) showed
that sample was small and careful: every misjudgment came from the steward's
own judgment without waking, and none involved a risky action a scan of
unapproved actions would catch. One was a session mid review loop with an
outside contributor's open PR. One was archived with an open "shall I file
work items?" question. One had an open question card. Of 14 sessions passed as
"ready now" without waking, 5 turned out to end with an open question. Every
close made from the session's own `/lrh-work-remains` report has held up.
Options: always wake; never wake; judge first and wake on signal; triage
without waking, but wake before any archive proposal.

**Chosen: triage without waking; wake every session before proposing it for
archive.**

- **Triage** (sorting open sessions into done, waiting and needs-you) uses the
  steward's own judgment and mechanical checks, without waking.
  `lrh steward evidence` resolves the repository from the session's folder and
  branch, matches the PR to its head branch, and checks merge state, execution
  records, worktree dirt and branch content on main. `lrh steward scan` reads
  the transcript and reports:
  - **hard stops** (never an archive candidate, whatever the steward's
    reading; only the maintainer can override): an open question or offer in
    the last turn (a question card such as a wrap-up ask, `AskUserQuestion` or
    plan approval; a final "?"; offer phrases such as "waiting on your", "just
    say so", "want me to"; or a turn the user interrupted); an open PR the
    session acted on, in any repository; activity within about 2 days;
  - **review flags** (read all the user's prompts, not just the tail, and state
    why the session's standing task is finished): user prompts on 3 or more
    days, which suggests a repeat-review loop; memory writes, including shell
    writes; and self-initiated risky actions (merges, whether by `gh pr merge`
    or by `lrh vcs merge`, the merge command `/lrh-land` uses, whose inner
    `gh pr merge` call never appears as its own transcript tool call; pushes
    to `main`; `rm`; `git branch -D`; `reset --hard`; archive/delete calls),
    each with the preceding user turn so the steward can judge approval.
- **Before any session goes into an archive proposal**, the steward wakes it
  with a read-only `/lrh-work-remains` request, verifies its report against
  git and GitHub (a session's own report is input, not proof), and quotes the
  session's last few lines in the proposal. Cost grows with the number of
  archives, not the number of open sessions.
- **If a session cannot be woken** (its folder or transcript is gone), the
  steward falls back to its own judgment plus the maintainer's explicit yes,
  and notes that in the close log.

The scan is validated against nine known cases before skills rely on it: the
pilot's three unapproved-action cases, the three misjudged live sessions above,
and three question phrasings an early version of the check missed (an offer
with no "?", "just say so", and a question followed by a user interrupt). A
private prototype of the hard stops exists in the steward's store. Per-candidate
triage runs in subagents where they can use the CLI and `list_events`, keeping
the steward's context small.

*Amended 2026-12-19 — where the wake happens.* Only `/lrh-steward-archive` wakes
sessions in bulk. Waking counts as activity, so a session woken in a survey and
then not archived would fail the recent-activity stop for the next two days.
Triage and digest list **archive candidates, not yet woken**, and say so: a
candidate is not an archive proposal, so the rule above is unchanged. Both judge
sessions as `/lrh-session-triage --no-wake` does. To check one session fully,
`/lrh-session-triage` still wakes it.

### Decision 8: Handover

**Chosen:** hand over when context grows large or at the end of a working day.
The outgoing steward closes its run with a handoff section (in flight, linked
sessions, last questions asked) and exports its own transcript; the maintainer
starts `/lrh-steward-resume <run-id>`. Sessions a steward starts are its linked
sessions; at handover the links are listed and the new steward follows them by
`list_events`. The old steward session is then closed through the normal flow.

### Decision 9: Not an LRH assistant (yet)

`PROP-LRH-ASSISTANTS` roles carry capability, not authority — a close match to
Decision 4 — but an assistant is a project-local package bound to one root
workstream, while a steward spans repositories with private state, and the
assistants framework is partial. **Chosen: defer.** Run records keep scope, a
permission ceiling equal to Decision 4's lists, and capability separate from
authority, so the steward can later become `ASST-SESSION-STEWARD`.

### Decision 10: Success criteria

- Zero archives, gate replies or filings without the maintainer's yes.
- Zero lost deliverables: scratchpad deliverables are rescued before a close.
- No session waiting on the maintainer is missing from a digest.
- At least 80% of open sessions in scope are live (verified, not taken from the
  sidebar). Over about 20 sessions, a project over its cap (default 5, LRH
  higher), or a ratio under 80% triggers a sweep — never a forced close.
  About 20 open sessions is an aspiration, not a target.
- Every batch-table row is decidable from the table alone. During clear-down a
  batch may take longer if it returns approvable closes plus a ranked list of
  work found; in steady state, one round-trip and about 10 minutes.
- A fresh steward takes over from the files alone, with one command.

### Decision 11: Archiving is its own step — plan, validate, ask, act

*Added 2026-12-19.* Options: an archive gate inside triage; a separate skill.
**Chosen: a separate skill, `/lrh-steward-archive`.** Archiving is a batch
operation with side effects, which is where Anthropic's skill guidance
recommends writing a plan file and checking it with a script before acting
(<https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices>,
"Create verifiable intermediate outputs").

1. **Choose.** Take the candidates from the latest snapshot, or the sessions the
   maintainer names. Skip any with a hard stop the maintainer has not lifted,
   any that another active run owns or whose ownership is in conflict, and any
   whose repository can't be determined. A missing folder or transcript alone
   does not skip a session: it may become a "not woken" row. Add each
   candidate's side sessions, because archiving a session also archives its side
   sessions that share its worktree, or that have finished and have no open PR
   of their own. Then open the short-lived run for the rows this session's own
   run doesn't own (Decision 5).
2. **Wake.** Run `/lrh-session-triage` on each, in subagents, naming any hard
   stop the maintainer lifted for that session. Triage treats any hard stop as
   final today, so it needs an input for lifted stops; it never lifts one
   itself. Two kinds of session continue: those it finds `ready_to_archive`, and
   those it could not wake but would otherwise pass (Decision 7's fallback),
   marked "not woken". Today triage counts a missing folder as a loose end and a
   missing transcript as a hard stop, and either one ends it before the
   fallback; it must stop treating those two, on their own, as disqualifying
   here. That covers only a transcript that does not exist: when triage can't
   tell which transcript belongs to the session, the hard stop stands. Any other
   session is dropped and reported.
3. **Plan.** Write `plans/<UTC-timestamp>-archive.json`. Each row holds the
   session id and title, the verdict and its evidence, the hard stops from the
   scan taken before the wake (with any the maintainer lifted), the stops triage
   says the wake caused, when the wake report ended, PR states (and heads, where
   evidence gives one), scratchpad files to rescue, the export destination and
   whether a file is already there, the run that claims the row, the session's
   folder and repository, and what archiving touches: the state of its worktree
   (branch tip, changed files, and files Git ignores, which can be deleted for
   good with it) and its side sessions. Each side session that archiving would
   take along needs its own row; if one can't have a row, because it was dropped
   or skipped, its parent is dropped too. A "not woken" row has no
   wake report, so it records why the wake failed and the session's last
   activity: from the scan taken before the attempt, or from the app when there
   is no transcript to scan. In that case the row also lists the scan as missing,
   and it has no last lines to quote and nothing to export.
4. **Validate.** `lrh steward archive-plan validate` compares the plan with
   fresh session, evidence and scan data and reports each difference by row. It
   rejects a row with activity after the wake report ended, a hard stop the plan
   doesn't list, a changed PR state or head, an export destination that changed
   or became occupied since the plan, a worktree whose recorded state changed, a
   different set of side sessions, a missing session, or a scan that is missing
   or unreadable when the plan doesn't list it as missing. The wake itself adds
   `recent_activity`, and its report can trip the question check, so the stops
   the plan lists as wake-caused are not differences. A report that really asks
   something never gets this far: triage does not call it ready.

   A "not woken" row is checked against the last activity it records instead of
   a wake report, and has no wake-caused stops to excuse, except a wake message
   that arrived without a reply. Any other activity since then rejects it: the
   session can run after all, so it needs a real wake.

   The steward renews the claiming run first, and validation then resolves
   ownership again, from the row's session, folder and repository. It rejects a
   row whose claiming run is closed or stale, no longer owns the session, or is
   in conflict with another run.
5. **Ask.** Show the table, including each session's last lines, which are
   quoted in chat and not stored in the plan. The maintainer approves the batch
   or strikes rows. The batch yes never covers a "not woken" row: each needs its
   own explicit yes, and its close-log row says "not woken". A row whose export
   would overwrite a file gets its own question (Decision 4). The table groups
   side sessions under their parent, and striking one strikes the parent too.
6. **Act.** For each approved row: renew the run and validate the row again,
   rescue its files, export it, archive it, and append its close-log row. A
   parent and its side sessions are one group: every row is validated, rescued
   and exported before any is archived, so that archiving one can't remove
   another's files first. A row that fails validation is skipped, with its
   parent, and reported with the difference; archiving it needs a new plan and a
   new yes.
7. **Verify.** Check that each session is archived and logged, and that no
   session outside the approved rows was archived with them, then close the run
   if this batch opened it. Anything archived by mistake is reported at once,
   with an offer to unarchive it.

## Non-Goals

- Does not cover Codex or Antigravity sessions.
- Does not relay or attest gate approvals; the maintainer answers every gate in
  its own session.
- Does not run on a schedule in version 1; a read-only scheduled digest is later work.
- Does not change the desktop app's sidebar organisation (groups, completion marks).
- Does not move steward state into a repository or the LRH meta workspace yet.
- Does not replace Stage 5b of `PROP-INVOCATION-AND-GATE-RESET` or satisfy
  `WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME`.
- Does not store transcript content in any repository; repository artifacts
  stay metadata-only.

## Implementation Plan

Multiple PRs with novel decisions; governed by a companion workstream,
`WS-LRH-SESSION-STEWARD`, with work items filed one at a time as each becomes
ready. Proposed order, each step useful on its own:

1. `lrh steward` store and run commands: `init`, `start`, `status`, `handover`,
   `inbox add`, `log append`; leases and specificity resolution.
2. `lrh steward evidence`.
3. `lrh steward scan`, with synthetic-fixture tests and a private validation
   against the nine known cases in Decision 7.
4. `/lrh-session-triage` (and check whether subagents can call the app's
   session tools).
5. `/lrh-steward-start` and `/lrh-steward-resume`; the first real handover is
   their pilot.
6. `/lrh-steward-triage`, then `lrh steward archive-plan validate` and
   `/lrh-steward-archive` (steps 6a and 6b in the workstream).
7. `/lrh-steward-digest`.
8. Documentation.

*Amended 2026-12-19:* steps 6 and 7 no longer wait for step 5 (Decision 5). Both
render their reports with the dashboard track's D7 and D8.

Skills are installed at user scope so a steward can start in any folder, and
each checks that a current `lrh steward` is available before acting.

## Cross-References

- Sibling stage: `project/design/proposals/proposed/invocation-and-gate-reset/00_proposal.md` (Stage 5b)
- Related work item: `project/work_items/proposed/WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME.md`
- Role model: `project/design/proposals/adopted/lrh-assistants/00_proposal.md`
- Naming and dispatcher conventions: `project/design/proposals/adopted/lrh-export-session-id-skill-families/00_proposal.md`
- Future store home: `project/design/meta_control_plane_mvp_spec.md`
- Pilot evidence (private, outside the repository): `~/.local/share/lrh/session-archive/claude/triage/controller.md`

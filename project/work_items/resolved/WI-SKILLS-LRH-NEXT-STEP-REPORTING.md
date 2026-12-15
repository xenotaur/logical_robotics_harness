---
resolution: 'Implemented and merged in PR #941: report steps ask about open prerequisites (unmerged PR, blocked or open decision, unresolved depends_on) before offering the next task; canonical rule in _shared/lifecycle-chain.md, inline at seven skills'
blocked_reason: null
blocked: false
id: WI-SKILLS-LRH-NEXT-STEP-REPORTING
title: Decide and implement a fix for agents offering downstream implementation while a prerequisite is still open
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/open_prerequisite_closing_questions.md
depends_on:
  - WI-WORK-ITEM-BLOCKED-STATE-EXPRESSIVENESS
  - WI-EXECUTE-BLOCKED-WI-STOP
blocked_by: []
expected_actions:
  - edit_file
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
acceptance:
  - "A documented decision matrix exists (options considered, pros/cons grounded in repo state with file:line citations, and a stated rationale for the chosen option) BEFORE any implementation commit -- this is a first-class deliverable of this WI. project/design/open_prerequisite_closing_questions.md (D4, maintainer-approved 2026-12-13) is that matrix; the executing session re-checks it against current main and PR #602 and updates it, as its first commit, if anything changes the choice"
  - "The decision matrix explicitly includes, and does not foreclose, a mechanical CLI-computed next-step option (a command that determines the correct next action from live repo/PR state, which a skill or agent calls and reports verbatim) alongside lighter-weight options such as an AGENTS.md rule cited from each affected skill's reporting step"
  - "The chosen option is actually implemented and demonstrably fixes the failure mode: an agent must not name a work item's, proposal's, or workstream's downstream implementation action (/lrh-implement, /lrh-execute, or similar) as a 'next step' while that item's own filing PR is open and unmerged"
  - "PR #602 (`Document and enforce WI-creation-PR-merge ordering before /lrh-implement`, merged 2026-08-28) is read and explicitly accounted for in the decision matrix as related prior art -- it fixed a downstream execution-safety consequence of the same root confusion (silently dropping the WI file if /lrh-implement runs before its filing PR merges), not the reporting-accuracy problem itself; the matrix must state why it does or doesn't change the chosen approach"
  - "The rule covers any open prerequisite, not only the filing PR: an unlanded PR (filing or reopening), a work item marked blocked: true or a decision the report names as open, and an unresolved depends_on"
  - "The rule covers the closing question itself (the Claude desktop next-step box, AskUserQuestion, or a closing question in text): while a prerequisite is open the question asks about it, and /lrh-execute or /lrh-implement for that item appears only as a later, not-yet-actionable step; the rule says to decide the open items before setting the question, because the desktop box is set before the closing text"
  - "The rule appears inline at every report step it governs -- /lrh-execute Step 6, /lrh-land Step 8, /lrh-closeout Step 8, /lrh-work-item next steps, /lrh-proposal and /lrh-workstream Step 11, /lrh-work-remains Step 4 -- with canonical text in src/lrh/skills/_shared/lifecycle-chain.md, which is not installed"
  - "lrh validate reports 0 errors"
required_evidence:
  - manual_review
  - lrh_validate
artifacts_expected:
  - "project/design/open_prerequisite_closing_questions.md (the decision matrix, committed 2026-12-13 before any implementation commit; updated as the first implementation commit only if the re-check changes the choice -- never in the /lrh-implement Step 9 execution record, which postdates the implementation commit)"
  - "the report steps named in acceptance (inline rule, option A); AGENTS.md or a new src/lrh/*.py CLI module only if the re-check changes the choice"
  - src/lrh/skills/lrh-work-item/SKILL.md
  - src/lrh/skills/lrh-work-item/references/lrh-work-item-workflow.md
  - src/lrh/skills/lrh-proposal/SKILL.md
  - src/lrh/skills/lrh-workstream/SKILL.md
  - src/lrh/skills/lrh-work-remains/SKILL.md
  - src/lrh/skills/lrh-execute/SKILL.md
  - src/lrh/skills/lrh-land/SKILL.md
  - src/lrh/skills/lrh-closeout/SKILL.md
  - src/lrh/skills/_shared/lifecycle-chain.md
---

# Decide and implement a fix for agents offering downstream implementation while a prerequisite is still open

## Summary

Fixes a recurring, user-flagged reporting failure: an agent names a work
item's, proposal's, or workstream's downstream implementation action
(`/lrh-implement`, `/lrh-execute`, etc.) as a "next step" while that
item's own filing PR is still open and unmerged. Its first deliverable is
a repo-grounded decision matrix across all candidate fixes -- explicitly
including a mechanical CLI-computed next-step option, not just a
documentation-level rule -- with implementation following whichever option
that matrix selects. Since 2026-12-13 that matrix exists (see below) and
records the maintainer's choice; the executing session re-checks it rather
than starting from nothing.

**Widened 2026-12-13.** The failure is wider than an unmerged filing PR. On
2026-12-12 a session landed the filing PR for `WI-LRH-STEWARD-SCAN` (#903),
set the Claude desktop app's next-step box to "Implement WI-LRH-STEWARD-SCAN
now with /lrh-execute?", and then wrote that one decision was still open. The
user clicked yes. This item now covers any open prerequisite (PR, decision,
`depends_on`), the closing question itself, and the chain-runner report steps.
The decision matrix is
`project/design/open_prerequisite_closing_questions.md` (D4): the inline rule
(option A) was chosen; the CLI next-action command (option B) is deferred
until a hook needs it; the hook (option C) was tested and deferred.

## Problem / Context

A session repeatedly reported `/lrh-implement`/`/lrh-execute <WI-ID>` as a
"next step" immediately after filing a WI, while its own filing PR sat
open and unreviewed -- despite the correct sequencing already being
documented in `/lrh-work-item`'s own reference doc
(`src/lrh/skills/lrh-work-item/references/lrh-work-item-workflow.md:99-123`,
"Path 1 -- PR lifecycle" vs. Path 2, which states plainly that merging
does not resolve the work item). The failure wasn't missing information
-- it was paraphrasing past that material in a later, unstructured
"what's next" answer, disconnected from the skill invocation that had the
details loaded.

This is structural, not a one-off: `/lrh-proposal`
(`src/lrh/skills/lrh-proposal/SKILL.md:385`, Step 11) and `/lrh-workstream`
(`src/lrh/skills/lrh-workstream/SKILL.md:387`, Step 11; line numbers
rechecked 2026-12-13) have the identical
"Report to the user -> Suggested next steps" terminal shape as
`/lrh-work-item`. `/lrh-work-remains` -- whose entire purpose is
preventing exactly this class of conversational-recall drift -- has the
same gap in its own Step 4 ("state the single most logical next step",
`src/lrh/skills/lrh-work-remains/SKILL.md:117-121`), with no rule
connecting checklist item 5 ("Open PRs not yet merged") to item 14 ("Open
work items") when both are true for the same item
(`src/lrh/skills/lrh-work-remains/references/remains-checklist.md:9-25`).
Note: this codebase installs each `SKILL.md`/reference file identically
into `src/`, `.claude/skills/`, `.agents/skills/`, and
`.gemini/plugins/lrh/skills/` -- every citation in this work item points
at the `src/` copy specifically, since that is the canonical source of
truth the installed mirrors are generated from.

**Related prior art, already landed, does not obviate this work:** PR #602
(merged 2026-08-28, `Document and enforce WI-creation-PR-merge ordering
before /lrh-implement`) fixed a *mechanical execution-safety* consequence
of the same root confusion -- if `/lrh-implement` is actually run before
its WI's filing PR merges, the WI file previously got silently dropped
from the implementation branch; PR #602 added a re-check in
`/lrh-implement` Step 5 to stop/warn instead. It touched only
`src/lrh/skills/lrh-implement/SKILL.md`,
`src/lrh/skills/lrh-implement/references/lrh-implement-workflow.md`, and
`src/lrh/skills/lrh-work-item/references/lrh-work-item-workflow.md`
(`gh pr view 602 --json files`) -- it never touched `AGENTS.md`,
`src/lrh/skills/lrh-work-item/SKILL.md`'s own Step 11 reporting text,
`lrh-proposal`, `lrh-workstream`, or `lrh-work-remains`. It is a
downstream safety net if
someone acts on a bad suggestion; it does not stop the bad suggestion
itself. This work item must read PR #602 and its execution records
(`project/executions/AD_HOC/2026_08_22_20_24_16_LRH_WORK_ITEM_ORDERING_
DEP_78BA8C_REVIEW.md`, `..._CONFIRM.md`) before proposing a fix, to avoid
duplicating or contradicting it.

### Prior Art Check

**Duplication search.** At filing time, `git grep -liE "next-step-reporting|next step reporting" --
project/work_items project/design/backlog.md project/design/proposals`
returned no matches -- but this search was narrower than the canonical
procedure requires (`src/lrh/skills/lrh-work-item/references/prior-art-check.md:22-40`,
which also covers `src/`, `project/workstreams/`, `.claude/skills/`, and
`.agents/skills/`). **The executing session must re-run the full canonical
search**, not this narrower one:

```bash
git grep -liE "next-step-reporting|next step reporting" -- src/ project/design/proposals/ project/workstreams/ project/work_items/ .claude/skills/ .agents/skills/ 2>/dev/null | grep -vF "project/work_items/proposed/WI-SKILLS-LRH-NEXT-STEP-REPORTING.md" || true
```

**This work item's own file must be excluded from that rerun**, per the
canonical procedure's own self-exclusion rule
(`src/lrh/skills/lrh-work-item/references/prior-art-check.md:42-47`,
"If checking an artifact that already exists on disk... exclude that
artifact's own file from the results").
By the time the executing session runs this search, this WI will already
be merged onto `main` and will trivially match its own title/slug
terms -- without the exclusion, the rerun is guaranteed to find a "match"
regardless of whether any other concurrent session filed a genuine
duplicate, defeating the entire purpose of re-running it.

**Demand search.** A user-flagged, recurring reporting mistake, analyzed
across two conversational passes (the second explicitly rejecting the
first's premature Non-Goals/Risk-Notes closure of the CLI-oracle option)
is the demand. A parallel backlog entry was added alongside this WI's
filing so the gap isn't lost if this WI isn't picked up immediately.

## Scope

- Re-check the decision matrix in
  `project/design/open_prerequisite_closing_questions.md` (D4) against
  current `main`, grounded in actual repo state with `file:line` citations
  (or reputable external sources where the question isn't repo-specific). It
  must keep covering at minimum:
  - A documentation-only fix: a rule in `AGENTS.md` (matching its
    existing convention of centralizing cross-cutting policy, e.g. its
    "Pull requests and merge authority" section at `AGENTS.md:142-155`),
    cited from each affected skill's own next-step-reporting step.
  - A mechanical CLI-computed fix: a command that determines the correct
    next action from live state (PR open/merged, WI/proposal/workstream
    status, execution record status) which a skill or agent must call and
    report verbatim, in the same architectural style this repo already
    uses for other gate-relevant computations (`gate_staleness.py` /
    `lrh chain-defaults check-staleness`, `confirm_fixes_batch.py` /
    `lrh confirm-fixes check-batch-routine`, `chain_defaults_status.py` /
    `lrh chain-defaults status`).
  - Any hybrid or other option the executing session identifies.
  - For each option: pros, cons, and whether it has a decisive advantage
    or disqualifying limitation, per this project's own established
    decision-matrix format (see recent examples in this repo's design
    history for the expected rigor).
- The widened sites: `/lrh-execute` Step 6, `/lrh-land` Step 8,
  `/lrh-closeout` Step 8 and the canonical text in
  `src/lrh/skills/_shared/lifecycle-chain.md` (not installed, so each site
  also carries the rule inline). `/lrh-work-item`'s next steps live in
  `references/lrh-work-item-workflow.md:99` ("Suggested next steps after
  skill completes"). Also correct `lifecycle-chain.md:145-146`, which still
  names Step 9 for `/lrh-proposal` and `/lrh-workstream` (their report step is
  Step 11).
- Implement whichever option the matrix selects, including mirroring any
  skill-text changes to `.claude/`, `.agents/` (installer), `.gemini/`
  (installer) per the established mirroring convention.

## Required Changes

1. Read PR #602 and its execution records in full before doing anything
   else.
2. Re-run the full canonical duplication/demand prior-art search (see
   Prior Art Check above) against current `main`, excluding this work
   item's own file from the results per the canonical procedure's
   self-exclusion rule.
3. The decision matrix is `project/design/open_prerequisite_closing_questions.md`
   (D4), committed with the 2026-12-13 widening and approved by the
   maintainer. Re-check it after steps 1-2. If anything changes the choice,
   update that note as the first commit on the implementation branch --
   **not** in the
   `/lrh-implement` Step 9 execution record. That record is created only
   after Step 8's implementation commit
   (`src/lrh/skills/lrh-implement/SKILL.md:318-330`), so it cannot
   satisfy a before-any-implementation-commit requirement; an executor
   who chose it as the location would have to depart from the standard
   `/lrh-implement` workflow to comply.
4. Implement the selected option.
5. If the selected option touches any `SKILL.md` file, mirror it to
   `.claude/`, `.agents/`, `.gemini/`.

## Non-Goals

- Does not treat the recorded choice as final: the 2026-12-13 widening
  records the maintainer's choice (option A, inline rule) in the design
  note's D4, and the executing session still re-checks it against current
  `main` (Required Changes 3). Any prior draft of this
  work item that closed off the CLI-oracle option in its own Non-Goals or
  Risk Notes should be treated as superseded by this version.
- Does not retroactively correct any already-completed session's reports.
- Does not change any skill's actual gate/confirm behavior beyond what's
  needed to report the correct next step (e.g. this is not a general
  license to redesign `/lrh-work-item`, `/lrh-proposal`, `/lrh-workstream`,
  or `/lrh-work-remains`).

## Acceptance Criteria

- A decision matrix exists as a readable artifact, grounded with
  `file:line` citations, covering at minimum the AGENTS.md-rule option and
  the CLI-computed-oracle option, with a stated rationale for whichever
  is chosen.
- PR #602 is read and explicitly accounted for in that matrix.
- The chosen option is implemented and fixes the described failure mode.
- The rule covers any open prerequisite: an unlanded PR (filing or
  reopening), a work item marked `blocked: true` or a decision the report
  names as open, and an unresolved `depends_on`.
- The rule covers the closing question itself (the desktop next-step box,
  `AskUserQuestion`, or a closing question in text), and says to decide the
  open items before setting the question.
- The rule appears inline at every report step it governs, with canonical
  text in `src/lrh/skills/_shared/lifecycle-chain.md`.
- `lrh validate` reports 0 errors.

## Validation

- lrh validate
- Manual review: the decision matrix is legible to someone with no prior
  context on this conversation, and the implementation matches what the
  matrix selected

## Risk Notes

The main risk is inheriting the recorded choice un-examined: the
executing session re-checks D4 against current `main` from repo-grounded
first principles rather than treating the 2026-12-13 decision as settled
because it is written down. If the executing session finds itself skipping straight to
implementing the inline-rule option without re-checking the design note's
evaluation of the CLI-computed alternative (D4, option B), that is a sign this WI's own instructions were
not followed.

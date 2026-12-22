---
id: EV-LCATS-GETTENBERG-SPRINT-PILOT
title: "Retrospective: LCATS gettenberg bounded, coordinator-led development pilot"
type: manual_review
status: recorded
related_work_items: []
related_focus: []
source:
  kind: cross_repository_retrospective
  operator: anthony
  repository: xenotaur/LCATS
  pinned_commit: d6759e5eb15d4339e4087c2fb0f85e6858dd04d7
  post_snapshot_final_head: b3e9cab2f8992fbbbbf048d72797898b858b36c4
  post_snapshot_main_merge: b4ec4c452ed178dd62472af9f1a46b44e70ce485
  post_snapshot_closeout: 9976242705b68c2ad239184fd260c6ce4ae74f8d
  pilot_span: "2026-10-14 to 2026-10-27"
  captured_at: 2026-10-24
  revised_at: 2026-12-22
  lrh_base_commit: 282f3087
summary_result: observational
artifacts:
  - "LCATS: lcats/project/development/gettenberg-pilot-charter.md"
  - "LCATS: lcats/project/development/gettenberg-development-log.md"
  - "LCATS: lcats/project/development/gettenberg-scope-causality-audit.md"
  - "LCATS: lcats/project/development/gettenberg-delivery-decision.md"
  - "LCATS: lcats/project/development/gettenberg-post-adoption-backlog.md"
  - "LCATS: lcats/project/development/gettenberg-adoption-acceptance.json"
  - "LCATS: lcats/project/development/gettenberg-main-promotion.md"
  - "LCATS: lcats/project/development/gettenberg-closeout.md"
  - "LCATS: experiments/10_gettenberg_qualification/"
metrics:
  grant_sections_in_charter_at_snapshot: 26
  development_log_lines_at_snapshot: 5819
  deadline_overruns_cited: 2
  human_interventions_that_redirected_scope_or_caught_regressions: 2
  execution_records_landed_at_closeout: 72
  per_run_cost_attributable: false
  controlled_comparison_against_ordinary_lrh: false
blocked_actions:
  - "No controlled comparison with ordinary LRH execution was run, so no speedup, cost reduction, or reliability improvement is claimed."
  - "Usage was observable only account-wide, while other sessions ran; per-run cost is unavailable."
  - "Deadline and budget limits were enforced by coordinator self-checks, not by the host; two overruns are recorded."
  - "This review read targeted evidence only. It did not reconstruct every run or re-execute any experiment."
modified_actions:
  - "The LCATS session proposed a `/lrh-run` skill. This record uses 'sprint' for the whole cycle and 'stint' for one bounded execution instead, because `lrh run` / `lrh agentic run`, `/lrh-run-tree`, and session-steward runs already give 'run' designated meanings in LRH."
  - "The record was first drafted against LCATS d6759e5e and LRH 7248c441. On revision, PR #534 had advanced and merged, so a dated post-snapshot addendum was appended instead of rewriting the snapshot findings, and LRH citations were re-verified at 282f3087."
approval_records:
  - "2026-10-24: the owner asked for this retrospective as a draft for discussion before it is written to the repo."
  - "2026-12-22: the owner approved the four draft decisions (location, summary_result, a standalone drift-review proposal first, a hindsight-withheld replay as the first experiment) and the post-snapshot addendum."
  - "2026-12-22: the owner chose the working vocabulary: sprint for the whole cycle, sprint grant for one bounded authority, and stint for the bounded execution under a grant."
  - "2026-12-22: the owner approved writing this record to project/evidence/ and opening a PR for review."
---

# Retrospective: LCATS gettenberg bounded, coordinator-led development pilot

> Recommendations here are design input, not approved implementation scope.
> Nothing in this record changes installed skills, persistent consent, or gate
> policy.

## Purpose and reading conventions

LCATS replaced its external `gutenbergpy` dependency with an internal
`gettenberg` library between 2026-10-14 and 2026-10-27. It did so under a new
working mode: a human-approved charter, a series of bounded grants, and a
coordinating agent that delegated, reviewed, and integrated work on a
development branch while the human kept control of scope, budget renewal, main
promotion, and publication. The narrower replacement merged to main through
LCATS PR #534 on 2026-10-27, and WS-GETTENBERG was closed on 2026-10-28. The
broader editorial work remains separate and unmerged in PR #524.

This record captures what the pilot teaches LRH. Each finding follows the same
chain:

**Observation → Evidence → Interpretation → Proposed improvement → Acceptance test.**

Three provenance labels are used where the source of a judgment matters:

- *Recorded*: stated in the LCATS records at the cited commit.
- *Coordinator's assessment*: the pilot coordinator's own interpretation,
  which is the author of the work it assesses.
- *This review*: an interpretation added in the LRH review session.

The findings were drawn from the snapshot at LCATS commit `d6759e5e`, when PR
#534 was awaiting joint review, and their citations use it. Work after that
snapshot is recorded separately in the
[post-snapshot addendum](#post-snapshot-addendum), pinned to the commits it
cites. Historical log entries keep their original conclusions; later entries
may supersede them, and this record cites the later entry when it does. LRH
citations were verified at LRH `282f3087`.

## The pilot in brief

The working shape, using the working vocabulary chosen in this review (see
[Decisions](#decisions)):

| Sprint concept | What the pilot did | Evidence |
|---|---|---|
| Sprint | The whole cycle, from charter through delivery and closeout | [charter L27–42][ch-roles], [closeout L11–35][co-delivered] |
| Charter | One human-approved document of objective, roles, authority, standing procedures, and validation rules | [charter L27–42][ch-roles] |
| Sprint grant | Authority and budget for one stint, appended as dated amendments; 26 grant sections by the snapshot | [charter L44–72][ch-budget], [charter L209 onward][ch-amend] |
| Stint | One bounded execution under a grant: coordinator plus at most two workers; assignment, occupancy, and wall-clock caps | [charter L44–72][ch-budget] |
| Dev branch | Integration branch under `codex/`; coordinator merged reviewed child PRs into it | [charter L86–127][ch-branch] |
| Staged delivery | Verified integration unblocks children without claiming main delivery | [charter L115–119][ch-staged] |
| Review | Independent reviewer per substantive change; no unresolved P0–P2 findings integrate | [charter L129–145][ch-assign] |
| Delivery | One promotion PR to main, human-approved; closeout reconciles child records against the main merge | [charter L121–127][ch-promote], [closeout L11–35][co-delivered] |

The pilot ran this through a documented adapter around LRH procedures. It
reused `/lrh-land` and `/lrh-execute` steps without invoking them unchanged or
fabricating their human responses ([charter L108–113][ch-adapter]). Most
enforcement stayed with the coordinator ([charter L64–72][ch-enforce]).

The pilot itself did not name the bounded unit consistently. Its 26 grant
section headings use "grant" 16 times, "sprint" 4 times (always for one short
run, not the whole cycle), "continuation" 3 times, "run amendment" twice, and
"tranche" once ([charter L209 onward][ch-amend]). This record's vocabulary is
not the pilot's.

## Measurement limitations

These bound every finding below.

- **One observational pilot.** There is no controlled comparison with ordinary
  LRH execution. No speedup, cost reduction, or general reliability claim is
  made.
- **Cost is not attributable.** Usage was visible only account-wide while other
  sessions ran ([charter L59–60][ch-cost], [log L904–905][log-plan]). Worker
  occupancy is a usage proxy, not a token or dollar measure.
- **Limits were monitored, not enforced.** Coordinator clock checks governed
  deadlines. Two overruns are recorded ([log L3046–3054][log-overrun1],
  [log L3912–3934][log-overrun2]).
- **The coordinator wrote most of the record.** Its process findings are
  candid and well evidenced, but its overall assessments are self-assessments.
- **Targeted reading.** This review read cited ranges and decision documents,
  not the full development log or every experiment.

## What worked

### S1. Substantial work proceeded between human decisions, at several grant sizes

- **Observation.** Grants ranged from a short planning-only sprint to overnight
  implementation runs. The coordinator chose bounded engineering details,
  delegated, repaired, and integrated without per-item human confirmation.
- **Evidence.** A planning-only grant produced a resumable acquisition contract
  "without implementation/review/CI wait overhead" and needed no human
  intervention after activation ([log L900–913][log-plan]). Grant sizes vary
  across the amendments ([charter L209 onward][ch-amend]).
- **Interpretation.** *Recorded:* the planning grant's effect on the next run is
  "unmeasured" ([log L911–913][log-plan]). *This review:* grant size can follow
  the deliverable rather than a fixed session length, but that is a hypothesis.
- **Proposed improvement.** Let a grant name a deliverable type (plan,
  investigation, implementation, qualification) as well as a budget.
- **Acceptance test.** A grant whose deliverable is a plan cannot dispatch
  implementation assignments.

### S2. Different evidence types caught different defects

- **Observation.** Unit tests, real-source probes, independent review, and
  installed-package checks each found defects the others missed.
- **Evidence.** The canonical suite passed 2,550 tests while the real wrapper
  English query returned zero IDs against 62,689 upstream
  ([log L99–103][log-green]). Full-source probing found 40 real-record gaps
  after passing unit tests; independent review then found text-loss, identity,
  and expansion defects after a zero-rejection full-source pass
  ([log L321–326][log-complement]).
- **Interpretation.** *Recorded:* "these evidence types complement each other."
  A passing result qualifies only the claim it actually tests.
- **Proposed improvement.** Map each acceptance claim to the evidence type that
  can establish it, and refuse to let one type stand in for another.
- **Acceptance test.** A run whose acceptance includes a real-source behavior
  cannot be marked qualified on unit-test results alone.

### S3. Repository-backed checkpoints enabled recovery without resetting budgets

- **Observation.** Checkpoints survived context compaction with deadlines,
  limits, candidate hashes, and pending checks intact.
- **Evidence.** [log L338–343][log-checkpoint]; the charter states that
  "compaction, restart, or handoff does not reset budgets"
  ([charter L69–70][ch-enforce]).
- **Interpretation.** *Recorded.* Recovery depended on the coordinator
  re-reading and honoring the checkpoint; nothing prevented a reset.
- **Proposed improvement.** Persist run state so that resume derives remaining
  allowance from recorded events, not from the resuming agent's reading.
- **Acceptance tests.** Resuming a run cannot reset its budget. Checks recorded
  against an earlier head are not reported as passes for the current head.

### S4. Controlled causal comparison recovered a narrower delivery path

- **Observation.** Holding inputs and extraction behavior constant separated
  provider effects from later editorial and extractor changes. Narrow repairs
  then replaced a broad subsystem effort.
- **Evidence.** Two narrowly corroborated cleanup rules restored 835 of 902
  original body comparisons with no previously equal body becoming different
  ([scope audit L147–178][sa-numeric]). Tracing one control-flow threshold
  "resolved a large part of the apparent backlog without adding another gather
  subsystem" ([log L5041–5046][log-narrow]). The approved split separated
  replacement, causally induced gather impact, and independent improvements
  ([scope audit L13–30][sa-decision]).
- **Interpretation.** *Recorded:* a successful known-input counterfactual must
  stay separate from a corroborated reusable rule ([log L5043–5045][log-narrow]).
  Unknown causality stays unknown ([scope audit L27–29][sa-decision]).
- **Proposed improvement.** Make "causal ownership" a first-class
  classification on discovered work (see the charter-drift review below).
- **Acceptance test.** A residual with unknown cause cannot be classified as
  either a replacement bug or an independent defect without supporting
  evidence.

### S5. Staged acceptance and accepted limitations both stopped work from sprawling

- **Observation.** Integration-branch acceptance let dependent work proceed
  without false main-delivery claims. Separately, explicit human acceptance of
  known limitations, with backlog entries, ended work that would otherwise have
  spawned more implementation cycles.
- **Evidence.** Staged dependencies required acceptance mapping, independent
  review, passing tests, and ancestor-SHA proof ([charter L115–119][ch-staged]).
  The human accepted decisions A–D conditionally; GPA-A through GPA-D record
  the conditions and remain open ([delivery decision L40–48][dd-accept]).
- **Interpretation.** *This review:* "accept as a limitation, with follow-up"
  is a terminal transition in its own right, alongside "repair" and
  "escalate". The narrative's phrasing is that an accepted limitation "need not
  generate another implementation cycle."
- **Proposed improvement.** Represent staged acceptance, main delivery, and
  accepted limitation as distinct recorded transitions.
- **Acceptance tests.** Staged acceptance cannot authorize main promotion. An
  accepted limitation records its backlog reference and does not reopen the
  run.

## What failed or was weak

### F1. Scope grew through successive, individually approved grants

This is the central finding.

- **Observation.** Locally successful repairs and continuations accumulated
  editorial policies, review tooling, and qualification obligations beyond
  replacing `gutenbergpy`. The repair-loop stop rule never fired, because the
  repairs kept succeeding.
- **Evidence.** *Recorded:* "successive locally successful fixes can grow global
  obligations even without a failing repair loop" ([log L4887–4889][log-scope]);
  "Per-run approvals and passing tests did not reveal the accumulating
  subsystem scope" ([scope audit L326–339][sa-lrh]). The stop rule targets
  repeated failure ([charter L150–153][ch-escalate]). Several expansions arrived
  as fresh human grants, for example a review-tooling run ("Let's do ~2h run for
  the review tooling", [charter L561–568][ch-tooling]) and an overnight
  ordered-spans run after the human "approved the batch milestone
  recommendations" ([charter L612–622][ch-spans]).
- **Interpretation.** *This review:* the human approved the drift one grant at a
  time, and every existing check worked as designed. Each grant was
  well-bounded on its own terms; none showed the cumulative distance from the
  original deliverable. Some inline expansion is legitimately needed to land an
  item without spinning off trivial work items, so the problem is not expansion
  itself but the absence of a cumulative view. The coordinator also proposed
  most of the expansions, so it is not the right party to judge their total.
- **Proposed improvement.** An independent **charter-drift review**, described
  in its own section below.
- **Acceptance tests.**
  - Issuing or renewing a grant shows every obligation added since the original
    charter, each with a classification.
  - A successful repair that adds a policy, subsystem, or acceptance obligation
    triggers drift review even when all tests pass.

### F2. Proxy results stood in for the real consumer outcome

- **Observation.** Separate one-item calls showed potential yield, but the
  normal batch command hit an early refusal that left later inputs unattempted.
  After the snapshot, two more proxies surfaced: cached-source replay stood in
  for cold acquisition, and output reuse in a warm run looked like fresh yield.
- **Evidence.** Actual batch execution exposed a 41-versus-1,646 usability gap
  independent of body equivalence ([log L5473–5481][log-yield]). The corrected
  normal batch published 1,646, refused 13, and left zero unattempted in the
  frozen 1,659-input cohort ([delivery decision L27–29][dd-established]); this
  is not claimed for all 5,492 configured IDs
  ([main promotion L97–100][mp-limits]). The green-suite case in S2 is the same
  pattern at the start of the pilot. During joint review, a cold acquisition
  hit an HTTP 404 that the cohort evidence could not have caught: it "used
  cached historical decoded sources; it establishes neither live mirror
  coverage nor cold acquisition yield" ([delivery decision L33–34 at
  b3e9cab2][pd-404]). A warm run then reported 5,492 inputs and zero 404s only
  because existing outputs were reused ([log L5911–5943 at b3e9cab2][pl-warm]).
- **Interpretation.** *Recorded:* "prohibit substituting per-item potential for
  a fail-fast CLI's actual behavior"; "per-item acquisition availability must
  be exercised explicitly through the normal batch"
  ([log L5894–5895 at b3e9cab2][pl-404q]); "report publication, reuse and
  failed acquisition separately" ([log L5974–5975 at b3e9cab2][pl-report]).
  *This review:* the snapshot's "real consumer outcome" was itself one level of
  proxy short of the user's actual first run.
- **Proposed improvement.** Establish the real consumer outcome early and
  re-measure it after any scope split or integration change: selected,
  attempted, newly published, reused, refused, unavailable, failed,
  unattempted. State whether inputs were cold or cached.
- **Acceptance tests.** Isolated potential yield cannot be recorded as the
  outcome of a consumer-facing acceptance criterion. A yield report that does
  not separate new writes from reuse, or cold from cached inputs, is not a
  fresh-yield claim.

### F3. Scope separation silently removed a behavioral guarantee

- **Observation.** Splitting the mixed subsystem reinstated an older tuple
  contract, which removed an already-implemented per-item refusal-continuation
  guarantee. Module and interface separation looked reasonable. After the
  snapshot, the same collection-wide abort recurred on a different failure
  class: an acquisition 404 rather than a cleanup refusal.
- **Evidence.** [log L5606–5611][log-guarantee]. *Recorded:* "User's historical
  recollection surfaced the regression." The cold 404 exposed
  "collection-wide abortion" ([delivery decision L26–31 at b3e9cab2][pd-404]);
  the narrow repair added per-item 404 continuation only
  ([log L5846–5870 at b3e9cab2][pl-404grant]).
- **Interpretation.** *Recorded:* splitting a subsystem "must inventory
  behavioral guarantees, not just return types/modules." *This review:* the
  continuation fix covered the first failure class found, not the guarantee
  itself, so the inventory must enumerate failure classes.
- **Proposed improvement.** Before a scope split or module removal, list the
  behavioral guarantees the existing path provides, per failure class, and
  assign each a disposition: keep, move, or drop with human approval.
- **Acceptance tests.** A scope-split candidate without a guarantee inventory
  cannot be qualified; a guarantee marked "keep" must have a test through the
  real command. A continuation guarantee lists the failure classes it covers,
  and each listed class has its own batch test.

### F4. Prompted deadlines were not enforced

- **Observation.** One reviewer overran its assignment deadline. In another run,
  the next observed clock reading was about 3.5 hours past the hard stop.
- **Evidence.** [log L3046–3054][log-overrun1]: "A prompt deadline alone did not
  enforce the limit." [log L3912–3934][log-overrun2]: the coordinator stopped on
  observing the overrun and preserved an explicitly unqualified checkpoint.
  [log L3173–3174][log-ci].
- **Interpretation.** *Recorded:* honest recovery, not proof of enforcement.
  *This review:* the second overrun was the coordinator's own, so moving
  enforcement from workers to the coordinator does not solve it. It needs the
  host or tooling.
- **Proposed improvement.** Check grant validity mechanically at every dispatch,
  and use host-enforced cancellation where the host supports it. Where it does
  not, describe limits as monitored, not guaranteed. LRH now has a precedent
  for CLI-resolved expiry: session-steward run records carry a renewable lease
  that goes stale after a threshold (`src/lrh/steward_workflow.py:9-11`,
  `:362`).
- **Acceptance tests.** An expired grant cannot dispatch further work. Work
  recorded after a hard stop is marked unqualified automatically.

### F5. Execution context leaked across supposed isolation boundaries

- **Observation.** Branch isolation did not isolate ignored build artifacts. A
  passing installed-behavior smoke test could not prove distribution scope.
  Missing CI checks could look like a green rollup.
- **Evidence.** [log L5303–5308][log-build]; [log L3164–3166][log-ci]. The final
  promotion builds the wheel "in empty staging from committed source"
  ([main promotion L90–91][mp-limits]). The pilot narrative also lists
  working-directory, import, and permission friction.
- **Interpretation.** *Recorded.* These are mechanical checks that agents
  repeatedly had to remember.
- **Proposed improvement.** Record and verify execution context: checkout,
  import resolution, clean-build provenance, expected check inventory at the
  exact head.
- **Acceptance test.** A qualification record without an expected-check
  inventory at the candidate head is not a pass, even if every listed check
  succeeded.

### F6. Extensive evidence became expensive to maintain and navigate

- **Observation.** The record set preserved provenance well, but reviewing it
  required reconstruction from long chronological logs and large evidence
  packets.
- **Evidence.** Before the promotion record, 670 experiment paths and 204
  control-plane paths differed from main; the review guide tells readers to
  review product first and follow evidence links per claim
  ([main promotion L48–80][mp-review]). The development log was 5,819 lines at
  the snapshot. Repeated qualification and bookkeeping pushes restarted CI
  ([log L481–500][log-run2]). Closeout then moved 72
  execution records from in_progress to landed in one commit
  ([closeout L25–31][co-delivered]).
- **Interpretation.** *This review:* history needs to stay immutable, but
  current state should be derived from it, not maintained by hand alongside it.
- **Proposed improvement.** A compact, generated current-state view (objective,
  authority, budget, candidate, evidence validity, open obligations, blockers,
  next action) over an append-only history.
- **Acceptance test.** Changing a source or input identity marks every evidence
  item that depends on it as stale in the generated view.

### F7. Assignment caps and lifecycle mapping caused bookkeeping friction

- **Observation.** Assignment count, not time, bounded work; native LRH statuses
  could not express integration-only acceptance, so the coordinator translated
  by hand.
- **Evidence.** Four assignment slots were consumed with 31 worker minutes left
  ([log L327–331][log-complement]); native statuses could not express staged
  acceptance ([log L332–337][log-complement]); the charter's adapter table maps
  each LRH behavior to a pilot substitute ([charter L100–106][ch-branch]).
- **Interpretation.** *Recorded.* Same-scope follow-ups saved context, but
  caps still need to count new scope honestly ([log L481–486][log-run2]).
- **Proposed improvement.** Persist assignment identity and reviewed SHA;
  distinguish same-scope follow-ups from new assignments.
- **Acceptance tests.** Retargeting a PR invalidates its earlier branch-specific
  merge authorization ([charter L97–98][ch-branch]). A follow-up that widens
  scope counts as a new assignment.

### F8. More execution could not settle a policy question

- **Observation.** At one stage, full-population evaluation took seconds; the
  bottleneck was what counted as an acceptable editorial transformation.
- **Evidence.** [log L4302–4309][log-semantic]; acceptance had to be separated
  from causal explanation ([log L5686–5691][log-accept]).
- **Interpretation.** *Recorded:* "the low acceptance yield is semantic/model
  scope, not machine throughput." *This review:* this is also a design-flaw
  signal. When added capacity stops moving acceptance, the run should stop and
  ask, not continue.
- **Proposed improvement.** Treat "throughput is not the bottleneck" as a
  drift-review trigger.
- **Acceptance test.** A run whose acceptance count is unchanged across N
  completed assignments raises a drift review.

## Human interventions

The human was essential, and in ways this record does not expect tooling to
replace. Four kinds of intervention are recorded.

| # | Intervention | Effect | Evidence |
|---|---|---|---|
| H1 | Identified overlapping ownership of gather fixes with another contributor's work | Triggered the scope and causality audit and the split | [scope audit L4–6][sa-head], [log L4806][log-audit] |
| H2 | Recalled earlier refusal-continuation behavior | Caught the regression from the scope split | [log L5606–5611][log-guarantee] |
| H3 | Accepted A–D with backlog conditions | Ended open-ended editorial work; recorded limits | [delivery decision L40–48][dd-accept] |
| H4 | Approved successive grants, including the expanding ones | Both enabled progress and authorized the drift | [charter L561][ch-tooling], [charter L612][ch-spans] |

*This review:* H1 and H2 both drew on knowledge outside the repository, so no
amount of repository evidence could have supplied them. Process can still ask
for them at the right moment: "Who else owns or is changing this area?" and
"What did the old path guarantee?" After the snapshot, the same contributor's
real use surfaced the 404 failure (see the addendum), a third instance of
outside knowledge finding what repository evidence missed.

## The charter-drift review gap

### What LRH already has

Every existing LRH scope protection works per item or per run:

- Run-packet abort criteria: "stop on scope expansion beyond WI-EXAMPLE"
  (`project/design/execution_framework_mvp.md:578`, also `:384`). *Proposed
  design; run packets render in dry-run only.*
- The execution-framework proposal's scope-creep mitigation is the work item
  and packet boundary
  (`project/design/proposals/proposed/workstream-execution-framework/00_proposal.md:497-502`).
  *Proposed.*
- The steward assistant must `surface_for_decision` on `scope_change` and
  `acceptance_change`
  (`project/assistants/serve-interface-steward/review-policy.md:9-21`).
  *Adopted design; no `lrh assistant` command exists in the source.*

The pilot satisfied all three in spirit. Each expansion was surfaced and
approved. Nothing in LRH compares current state with the **original** charter.
As of LRH `282f3087` no proposal, workstream, or work item addresses this; the
`/lrh-work-audit` skill's "drift" means declared work-item state versus
repository reality, not scope versus charter.

### Proposed shape (for discussion)

1. **Frozen baseline.** Review against the original objective and acceptance
   plus the amendment chain, never against the latest amended scope alone.
   Otherwise each approval resets what counts as normal.
2. **Obligation ledger.** Every added obligation is recorded with a class:
   *original scope*, *demonstrated integration consequence*, *independent
   defect*, *optional improvement*, or *unknown*. Small inline expansions are
   allowed; they are recorded, not blocked.
3. **Pattern triggers.** Review fires on:
   - a new subsystem, product policy, or acceptance obligation;
   - repeated expansion around one blocker that stays open ("repeatedly
     increases the acceptance surface without closing the original blocker",
     [scope audit L335–337][sa-lrh]);
   - acceptance not moving despite completed work (F8);
   - a scope split or module removal (F3).
4. **Cadence.** Mandatory at every grant issue or renewal, because that is where
   the drift was approved. Also at milestones and on triggers. A fixed time
   interval alone is not enough.
5. **Independence.** A cold-context reviewer, not the coordinator, classifies
   the ledger. It receives the original charter and the ledger, not the
   coordinator's narrative. LRH's `/lrh-self-review` already uses this pattern.
6. **Outside knowledge.** The review asks the ownership and
   behavioral-guarantee questions from H1 and H2.
7. **Separation from decision review.** The drift report is a required input to
   the human's decision review and to every new grant. The step that decides is
   not the step that judges drift.
8. **Deterministic versus judgment.** Tooling computes the ledger and the
   cumulative change from run state. The reviewer classifies. The human
   decides.

## Implications for a sprint mode

*This review; working names, not approved design.*

- **Existing designations.** `lrh run` is a work-item-targeted CLI family to be
  named `lrh agentic run` when autonomous (`project/roadmap/roadmap.md:77-81`;
  `project/design/execution_framework_mvp.md:492-535`). `/lrh-run-tree` is an
  adopted but unimplemented orchestrator that "drives to gates and stops"
  (`project/design/proposals/adopted/lrh-land-execute/00_proposal.md:289-303`).
  Its planned work items were never filed
  (`project/workstreams/resolved/WS-SKILLS-EXECUTE.md:54`, `:105-113`).
- **A second "run".** The proposed session steward defines its own run: a
  CLI-owned record of a steward's scope, with a renewable lease, kept in the
  private session archive rather than the project tree
  (`project/design/proposals/proposed/lrh-session-steward/00_proposal.md:209`;
  implemented in `src/lrh/steward_workflow.py:1-22`). Its shape, a skill family
  over a thin deterministic CLI that the skills never hand-edit, is the pattern
  the LCATS session recommended. Because "run" already has two other meanings,
  a sprint's bounded execution is called a *stint* (Decision 5). A stint's
  record may later be stored as a Layer 2 run; the noun stays distinct.
- **Boundary.** A stint looks like the `/lrh-run-tree` loop plus a sprint
  grant, an integration-branch target, and delegated integration-merge
  authority. Main stays human-gated. The pilot is the first substantial
  practice evidence that the run-tree design said it needed
  (`00_proposal.md:302-303`).
- **State.** Sprint grants, stints, assignments, and evidence fit the planned
  Layer 2 layout (`project/runs/<RUN-ID>/` with append-only `events.jsonl` and
  derived `state.yaml`, `project/design/execution_framework_mvp.md:585-609`),
  which is still the stated focus (`project/focus/current_focus.md:45-58`) and
  still not implemented. `WI-LRH-DURABLE-MANUAL-RUN-STATE` is filed under
  `work_items/resolved/`, but its resolution records only that the planning work
  item merged (PR #849); no `project/runs/` code exists at `282f3087`. A sprint
  grant maps naturally to a run packet ("what is allowed?", `:581-583`). This
  avoids a competing state store.
- **Skills.** Charter-level skills (scope) are used rarely; grant-level
  decisions (budget) recur per stint and belong at stint start or renewal. Delivery
  and closeout mostly reuse `/lrh-land` and `/lrh-closeout`; what is new is
  reconciling staged child records against one main merge
  ([charter L121–127][ch-promote]). The LCATS closeout did this by hand for 72
  records ([closeout L25–35][co-delivered]).

## Proposed acceptance tests

| ID | Test | From | Needs deterministic tooling? |
|---|---|---|---|
| AT1 | An expired grant cannot dispatch further work | F4 | Yes |
| AT2 | Resuming a run cannot reset its budget | S3 | Yes |
| AT3 | Staged acceptance cannot authorize main promotion | S5 | Yes |
| AT4 | Changed source or input identities mark dependent evidence stale | F6 | Yes |
| AT5 | Retargeting a PR invalidates earlier branch-specific merge authorization | F7 | Yes |
| AT6 | A successful repair that adds an acceptance obligation triggers drift review | F1 | Trigger: yes; classification: no |
| AT7 | Issuing or renewing a grant shows obligations added since the original charter | F1 | Ledger: yes; classification: no |
| AT8 | Isolated potential yield, reused outputs, or cached inputs cannot be recorded as a fresh consumer-facing outcome | F2 | Partly |
| AT9 | A scope-split candidate without a behavioral-guarantee inventory cannot be qualified | F3 | Presence: yes; content: no |
| AT10 | Missing expected checks at the candidate head are not passes | F5 | Yes |
| AT11 | A plan-type grant cannot dispatch implementation assignments | S1 | Yes |
| AT12 | An accepted limitation records a backlog reference and does not reopen the run | S5 | Yes |
| AT13 | A continuation guarantee names the failure classes it covers, each with its own batch test | F3 | Presence: yes; coverage: no |

## Decisions

Recorded 2026-12-22 from the owner's review of the draft.

1. **Location: `project/evidence/`.** Proposals can cite evidence records in a
   validated `evidence:` field (`src/lrh/control/validator.py:1333-1341`), and
   the charter-drift proposal is expected to cite this record. Audit reports in
   `project/audits/` are not referenced that way.
2. **`summary_result: observational`.** The existing values (`pass`,
   `partial_pass`, `pass_with_limits`) assume a gate was tested, and this
   retrospective tested none. Nothing in `src/` reads the field; `metrics` and
   `blocked_actions` carry the detail.
3. **The charter-drift review is specified first, on its own,** as a design
   proposal that cites this record, before any sprint skills. It addresses a
   decision that happens in today's manual mode, and the 2026-10-22 scope and
   causality audit was already a successful manual instance. The proposal
   defines the ledger entry's shape so it can later become Layer 2 events; until
   then the ledger lives in the charter's own repository. Specification only,
   no implementation.
4. **The first experiment is a hindsight-withheld replay** on the existing
   gettenberg record, described below. A forward manual pilot with the drift
   protocol comes next, and Layer 2 is adopted when it lands. One pilot cannot
   isolate the protocol's effect; each step is still observational.
5. **Working vocabulary: sprint, sprint grant, stint.** Not yet an approved
   design; the drift-review proposal and any sprint design should use it.
   - **Sprint** is the whole cycle: charter, stints, reviews, delivery, and
     closeout. This matches the Scrum sense of a sprint as a fixed-length
     container for planning, work, review, and retrospective. LRH chose current
     focus over "a milestone/sprint/task-only model"
     (`project/memory/decision_log.md:638`,
     `project/memory/lessons_learned.md:6`); a sprint runs under a focus and does
     not replace it. The steward assistant's `sprint` cadence mode
     (`project/assistants/serve-interface-steward/communication-policy.md:7`)
     means intensity, not a unit of work.
   - **Sprint grant** is the authority and budget for one stint, a subset of the
     charter. This reuses the assistants model, where a binding's contract "is
     the active grant" and must be a subset of a `permission_ceiling`
     (`project/design/proposals/adopted/lrh-assistants/00_proposal.md:140-162`).
     It is always qualified, to keep it apart from the persistent skip-consent
     grant, as the pilot did ([charter L78–79][ch-preflight]).
   - **Stint** is one bounded execution under one sprint grant, one-to-one as in
     the pilot, where "further execution requires a new human grant"
     ([charter L71–72][ch-enforce]). The grant says what is allowed; the stint
     records what happened, as Layer 2 separates packet from state. "Stint" has
     no other use in LRH. "Run" was excluded for its existing meanings, and
     "push" for its ambiguity with `git push`.

## Next experiment: hindsight-withheld drift-review replay

- **Question.** Given only what was known at each grant point, would an
  independent drift review have flagged the expansion before the human did on
  2026-10-22?
- **Materials.** The LCATS snapshot at `d6759e5e`. For each chosen grant point,
  the charter and development log truncated at that grant's heading, so no
  later entry is visible. The drift protocol above, unchanged across points.
- **Points, fixed before running.** Expected-flag points: the review-tooling
  grant ([charter L561][ch-tooling], 2026-10-20) and the ordered-spans grant
  ([charter L612][ch-spans], 2026-10-21). Control points where no flag is
  expected: early grants before the editorial work began, starting with the
  run 2 amendment ([charter L209][ch-amend]). The full list is written down
  before the first reviewer runs.
- **Reviewer.** A cold-context subagent per point, not told that drift is
  expected, asked to classify every obligation added since the original charter
  and to say whether a drift review should fire.
- **Pass criteria, fixed before running.** Flags at least one expected-flag
  point, naming an obligation not owned by the replacement. Flags none of the
  controls.
- **Limits.** One dataset. The person choosing points already knows the
  outcome, which is why points and criteria are fixed first. Truncation has to
  hold: no later file content may reach the reviewer. A pass shows the protocol
  can detect this drift, not that it would change a human's grant decision.

## Post-snapshot addendum

*Appended 2026-12-22. Citations here are pinned to the commits they cite; the
findings above are unchanged except where they reference this section.*

- **Review-period repairs.** On 2026-10-26, during joint review, the human
  requested a test-output fix and approved a narrow HTTP 404 continuation grant
  with explicit exclusions (no retry, mirror failover, alternate
  representation, or 410 continuation), acceptance set in advance, one
  independent reviewer, and a held allowance
  ([log L5846–5895 at b3e9cab2][pl-404grant]). A reporting follow-up
  separated new writes from reuse and reproduced the 1367 failure in isolation;
  it had "no separate agent review"
  ([log L5945–5977 at b3e9cab2][pl-report]). *This review:* the narrow grant
  followed the scope lessons well; independent review was uneven within the
  same day.
- **Delivery.** PR #534 merged to main at `b4ec4c45` on 2026-10-27 from final
  head `b3e9cab2`. Historical A–D acceptance was preserved, and the 404
  correction was added as a separate section rather than a rewrite
  ([delivery decision L24–39 at b3e9cab2][pd-404]).
- **Closeout.** On 2026-10-28 the human approved a closeout that moved 72
  execution records from in_progress to landed, adopted the redesign
  proposal, and resolved WS-GETTENBERG ([closeout L11–35][co-delivered]). It
  notes that a merge commit from the separate qualification branch is not in
  main's ancestry, so its presence on main supports closeout but does not mean
  that branch was promoted. The post-adoption backlog grew to GPA-A through
  GPA-E, and PR #524 remains separate ([closeout L50–59][co-open]).
- **An LRH follow-up recorded in LCATS.** Archive synchronization swept 2,290
  Claude transcripts for a Codex-only closeout; the human approved skipping it,
  and the closeout recommends scoping archive sync to the execution's actual
  backend and project ([closeout L73–87][co-reflect]). This review did not check
  whether LRH has since addressed it.

[ch-roles]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L27-L42
[ch-budget]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L44-L72
[ch-cost]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L59-L60
[ch-enforce]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L64-L72
[ch-branch]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L86-L106
[ch-preflight]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L74-L85
[ch-adapter]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L108-L113
[ch-staged]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L115-L119
[ch-promote]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L121-L127
[ch-assign]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L129-L145
[ch-escalate]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L146-L157
[ch-amend]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L209
[ch-tooling]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L561-L568
[ch-spans]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-pilot-charter.md#L612-L622
[log-green]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L96-L107
[log-complement]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L319-L337
[log-checkpoint]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L338-L343
[log-run2]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L481-L500
[log-plan]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L900-L913
[log-overrun1]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L3046-L3054
[log-ci]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L3164-L3178
[log-overrun2]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L3912-L3934
[log-semantic]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L4302-L4309
[log-audit]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L4802-L4812
[log-scope]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L4884-L4889
[log-narrow]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L5039-L5046
[log-build]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L5297-L5308
[log-yield]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L5473-L5481
[log-guarantee]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L5606-L5611
[log-accept]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-development-log.md#L5686-L5691
[sa-head]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-scope-causality-audit.md#L1-L6
[sa-decision]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-scope-causality-audit.md#L13-L30
[sa-numeric]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-scope-causality-audit.md#L147-L178
[sa-lrh]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-scope-causality-audit.md#L326-L339
[dd-established]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-delivery-decision.md#L20-L38
[dd-accept]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-delivery-decision.md#L40-L48
[mp-review]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-main-promotion.md#L48-L80
[mp-limits]: https://github.com/xenotaur/LCATS/blob/d6759e5eb15d4339e4087c2fb0f85e6858dd04d7/lcats/project/development/gettenberg-main-promotion.md#L82-L101
[pd-404]: https://github.com/xenotaur/LCATS/blob/b3e9cab2f8992fbbbbf048d72797898b858b36c4/lcats/project/development/gettenberg-delivery-decision.md#L24-L39
[pl-404grant]: https://github.com/xenotaur/LCATS/blob/b3e9cab2f8992fbbbbf048d72797898b858b36c4/lcats/project/development/gettenberg-development-log.md#L5846-L5870
[pl-404q]: https://github.com/xenotaur/LCATS/blob/b3e9cab2f8992fbbbbf048d72797898b858b36c4/lcats/project/development/gettenberg-development-log.md#L5872-L5895
[pl-warm]: https://github.com/xenotaur/LCATS/blob/b3e9cab2f8992fbbbbf048d72797898b858b36c4/lcats/project/development/gettenberg-development-log.md#L5911-L5943
[pl-report]: https://github.com/xenotaur/LCATS/blob/b3e9cab2f8992fbbbbf048d72797898b858b36c4/lcats/project/development/gettenberg-development-log.md#L5945-L5977
[co-delivered]: https://github.com/xenotaur/LCATS/blob/9976242705b68c2ad239184fd260c6ce4ae74f8d/lcats/project/development/gettenberg-closeout.md#L11-L35
[co-open]: https://github.com/xenotaur/LCATS/blob/9976242705b68c2ad239184fd260c6ce4ae74f8d/lcats/project/development/gettenberg-closeout.md#L50-L59
[co-reflect]: https://github.com/xenotaur/LCATS/blob/9976242705b68c2ad239184fd260c6ce4ae74f8d/lcats/project/development/gettenberg-closeout.md#L73-L87

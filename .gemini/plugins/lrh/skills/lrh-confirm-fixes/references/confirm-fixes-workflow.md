# lrh-confirm-fixes Workflow Context

Where `/lrh-confirm-fixes` sits in the LRH lifecycle, the verification
taxonomy, the `lrh github threads` thread-listing command and its
comment-correlation contract, the `gh api graphql` `resolveReviewThread`
primitive, the CI check mechanism, the `_CONFIRM` execution-record
convention, and idempotency / re-run edge cases. Read this before Step 2,
Step 5, Step 7, and Step 8 of `SKILL.md`.

---

## Lifecycle placement

```
/lrh-implement WI-<ID>              ← opens the PR
    │
    ▼
PR review (Codex, Copilot, human)   ← reviewers post comments
    │
    ▼
/lrh-review-response <pr-url>       ← fetches comments, fixes, pushes
    │
    ▼
(repeat if further review rounds)
    │
    ▼
/lrh-confirm-fixes <pr-url>         ← THIS SKILL
    │  Fresh-eyes verification against the current HEAD diff
    │  Resolves threads the diff plainly satisfies (single batch gate)
    │  Surfaces exceptions: unaddressed / partial / ambiguous / problematic
    │  Ends at a merge-readiness verdict + lrh vcs merge one-liner
    │  Creates AD_HOC _CONFIRM execution record with rerun_of link
    │
    ▼
Merge PR (human, or agent given         ← update records to landed, resolve WI
  unambiguous authorization) + closeout
```

`/lrh-confirm-fixes` is the pre-merge complement `/lrh-review-response` cannot
be (it writes the fixes, so a same-run check is self-attestation) and
`/lrh-closeout` cannot be (it requires `state: MERGED`, so it runs too late).
See `PROP-LRH-CONFIRM-FIXES` for the full design — 14 decisions covering
independence, the verification taxonomy, the confirm-gate shape, and why
merge stays out of scope.

---

## Verification taxonomy

Applied to every unresolved thread at Step 3. The guardrail: **never mark a
thread Clear-satisfied unless the current diff plainly resolves it.**

| Bucket | Definition | Action |
|---|---|---|
| Clear-satisfied | The diff plainly resolves the comment — the exact concern raised is fixed at the location described | Resolve (batch) |
| Unaddressed | The diff does not act on the comment at all | Surface; offer `/lrh-review-response` |
| Partial | Some instances of the pattern are fixed, others are not (e.g. "you fixed line 17, please also fix line 19" and only line 17 changed) | Surface; do not resolve |
| Ambiguous | The diff does not give enough information to decide either way | Surface; do not resolve |
| Problematic resolution | A fix is present but appears wrong, incomplete, or introduces a new issue | Surface as a genuine finding — this is not the same as Clear-satisfied even though *something* changed |
| Problematic comment | The reviewer's comment is itself wrong, or conflicts with a documented design decision (a Non-Goal, a decision in the governing proposal, a trade-off discussed in the implementing session) | Surface with skip-rationale — reuses `/lrh-review-response`'s validity-check reasoning |

Ambiguous is the honest default when uncertain. Resolving a thread is an
outward, GitHub-visible action; a wrong resolution is more costly to notice
and correct than an over-cautious surface.

---

## Thread listing: `lrh github threads`

### List unresolved threads

```bash
lrh github threads <pr-url> --mode raw --state all
```

Filter the returned `threads[]` client-side to `isResolved == false` —
**deliberately ignore `isOutdated`.** A thread whose commented-on diff line
later moved or was removed is marked `isOutdated: true` by GitHub, but it is
still an open, unresolved concern until a human or `resolveReviewThread`
actually resolves it. Do not use `--state unresolved`: that built-in filter
(`_matches_state` in `src/lrh/integrations/github/formatters.py`) requires
*both* `not isResolved` and `not isOutdated`, which silently drops
outdated-but-unresolved threads — exactly the threads a "did the fix really
address this" verification pass most needs to see. This is the authoritative
list per Decision 12: every thread GitHub still considers unresolved,
regardless of diff drift.

`lrh request review_response` uses that narrower `state="unresolved"` filter
internally (`src/lrh/assist/request_service.py`,
`formatters.has_threads_for_state(threads_data, state="unresolved")`), so its
`Nothing to resolve:` report and this broader `isResolved`-only list **can
legitimately disagree** when outdated-but-unresolved threads exist — that is
`/lrh-confirm-fixes` doing its job, not a bug. Both commands still read the
same underlying `get_pull_review_threads()` data (see Step 2 in `SKILL.md`);
only the state filter applied on top differs, and by design.

`get_pull_review_threads()` fully paginates both the thread list (100 per
page, following `pageInfo.hasNextPage`/`endCursor`) and each thread's
comments — there is no 50-thread cap and no missed-thread risk on large PRs,
unlike a hand-rolled single-page GraphQL query.

`--mode raw` returns (verified empirically — the underlying GraphQL query
requests only these fields, no `path`/`line`/`startLine`):

```json
{
  "pull_request": {"owner": "...", "repo": "...", "number": N},
  "threads": [
    {
      "id": "PRRT_...",
      "isResolved": false,
      "isOutdated": false,
      "comments": {
        "nodes": [
          {"id": "PRRC_...", "body": "...", "author": {"login": "..."}, "url": "https://github.com/.../pull/N#discussion_r..."}
        ]
      }
    }
  ]
}
```

`threads[].id` (a `PRRT_...` string) is the thread ID used by the resolve
mutation below. `threads[].comments.nodes[]` includes every comment in the
thread (also fully paginated), each with its own `url`. There is no
file-path or line-number field on a thread — locate the comment's context
via `gh pr diff <pr-url>` and the comment `body` text instead.

### Correlate a thread to its comment data

`lrh request review_response`'s formatter (`formatters.py`,
`format_threads_review`) surfaces the **latest** comment in each thread
(`nodes[-1]`), not the first — a thread with a reply has its earlier
comments dropped from that output. Correlate by matching `threads[].comments.nodes[-1].url`
from the `lrh github threads` output against the `url:` line in
`lrh request review_response`'s comment-data output — both are the same
comment, from the same underlying data, so this match is exact, not
heuristic.

### Resolve one thread

```bash
gh api graphql -f query='
mutation {
  resolveReviewThread(input:{threadId:"<PRRT_...>"}) {
    thread { id isResolved }
  }
}'
```

Check `isResolved` on the thread (from the Step 2 listing) before calling
this — skip threads already resolved. The mutation is idempotent in effect
(resolving an already-resolved thread is a no-op from GitHub's side), but
skipping avoids an unnecessary API call and keeps the execution record's
"resolved by this run" count accurate.

### Tagging bot vs. human authors

GraphQL's `author { login }` does not reliably distinguish bots via
`__typename` alone — several automated reviewers observed in practice post as
regular-looking logins rather than GitHub App/Bot accounts (e.g.
`copilot-pull-request-reviewer`, `chatgpt-codex-connector`). Tag an author as
bot if either:

- the login ends in `[bot]`, or
- the login matches a known automated-reviewer name (maintain a small list
  seeded with `copilot-pull-request-reviewer`, `chatgpt-codex-connector`,
  `github-actions`; extend as new reviewers are observed).

Otherwise tag as human. This tag drives resolution pre-selection at the
confirm gate (Decision 6) — bot threads are always pre-selected; human
threads are pre-selected unless `--surface-human` was passed.

---

## CI check mechanism

`gh pr view --json statusCheckRollup` returns an *array* of per-check
`CheckRun`/`StatusContext` objects — there is no single top-level rollup
`state` field. Reading it as one aggregate value either fails to parse or
misclassifies CI. Use `gh pr checks` instead, which pre-normalizes each
check into a `bucket`:

```bash
gh pr checks <pr-url> --required --json name,state,bucket
```

`bucket` is one of `pass`, `fail`, `pending`, `skipping`, `cancel`. Aggregate:

- **green** iff every bucket is `pass`
- **failing** if any bucket is `fail` or `cancel`
- **pending** otherwise

`gh pr checks` also exits with code `8` specifically for "checks pending" —
usable as a fast short-circuit before parsing JSON. `--required` scopes the
aggregation to required checks only, avoiding false negatives from optional
or intentionally-skipped checks — always attempt it first, exactly as shown
above; the example above is the default invocation, not an option to skip.
The one documented exception, where `--required` is deliberately dropped
after the distinguishing check below rules out a timing race, is covered
next.

### `--required` error: two different causes, one message

`--required` filters to checks GitHub's branch-protection rules mark as
required. If the target repo has no branch-protection rule marking any
check as required, there is nothing for the flag to filter to and the
command **exits non-zero** with the message `no required checks reported on
the '<branch>' branch` — it does not return an empty list. Observed on this
repo (`logical_robotics_harness` has no required-status-check branch
protection) verifying PR #399: 5 checks (`coverage`, `installed-wheel-smoke`,
`lint`, `Check workflow files`, `tests`) were all `SUCCESS`, yet `--required`
still exited 1. Treating that exit code as "CI failing" would produce a
false not-ready verdict against genuinely green CI.

**But the exact same error also fires for a second, unrelated reason:** `gh
pr checks --required` only reports required checks that have already posted
a status — a required check that is configured but hasn't started yet (or
hasn't posted its first status update) is silently absent from the rollup,
not shown as `pending` (upstream-confirmed, `cli/cli` issue #8855; verified
in the installed `gh` v2.95.0 source, `pkg/cmd/pr/checks/checks.go`: the
error is raised whenever the required-filtered check list is empty,
regardless of *why* it's empty). This is most likely to bite immediately
after a push — exactly when Step 8 runs, right after Step 7 pushes the
`_CONFIRM` commit — because the fresh `HEAD`'s required checks may not have
started reporting yet.

**Do not fall back to the unfiltered aggregate on this error alone** — a
repo with real required-check protection could get a false green built only
from optional/non-required checks. First distinguish which case applies:

```bash
OWNER_REPO=$(echo "<pr-url>" | sed -E 's#https://github.com/([^/]+/[^/]+)/pull/.*#\1#')
BASE_BRANCH=$(gh pr view <pr-url> --json baseRefName --jq '.baseRefName')
gh api "repos/${OWNER_REPO}/rules/branches/${BASE_BRANCH}" --jq '[.[] | select(.type=="required_status_checks")] | length'
```

This is the "Get rules for a branch" REST endpoint, which lists every
active rule (from branch protection *and* repository rulesets) affecting
the branch. Unlike the legacy `repos/{owner}/{repo}/branches/{branch}/protection`
endpoint — which 404s for an unprotected branch and requires admin
permissions to read when protection *does* exist — `rules/branches/{branch}`
returns `200` with a plain array for both protected and unprotected
branches, using the same read access `gh pr checks` already has. Verified
live against this repo: `main` returns
`["copilot_code_review","deletion","non_fast_forward"]` — no
`required_status_checks` entry, confirming the PR #399 case was genuinely
"no protection," not a timing race.

Branch the fallback on that count:

- **Count is `0`** — no `required_status_checks` rule exists on the base
  branch. Confirmed no required-check protection; safe to fall back to the
  unfiltered form and aggregate over every reported check:

  ```bash
  gh pr checks <pr-url> --json name,state,bucket
  ```

  Apply the same green/failing/pending aggregation rules to its output.

- **Count is `> 0`** — a `required_status_checks` rule exists, but
  `--required` reported zero checks. Per the `gh` limitation above, this
  means the required checks likely haven't started reporting yet, not that
  none are required. **Do not fall back.** Treat CI as **pending**
  (re-check later — a Step 8 re-run after the required checks start
  reporting will either resolve cleanly or surface a real failure) — never
  report green in this state.

- **The `gh api rules/branches` call itself fails** (e.g. unexpected
  permission error) — the distinguishing check is inconclusive. Treat CI as
  **pending** and note in the report that required-check status could not
  be verified; do not assume either case.

**Partial live verification — read carefully before treating this as a full
confirmation of the `count is > 0` branch.** The `count is 0` case was
confirmed on this repo (above): no `required_status_checks` rule exists, and
`--required` reliably errors. For `count is > 0`, two narrower things were
confirmed against `vercel/next.js` (default branch `canary`), which does have
an active `required_status_checks` rule with 3 named contexts (`thank you,
next`, `thank you, build`, `Potentially publish release`):

```bash
gh api repos/vercel/next.js/rules/branches/canary \
  --jq '[.[] | select(.type=="required_status_checks")]'
```

1. **The detection query itself works on a real rule** — the command above
   returns the non-empty array, confirming the query correctly identifies a
   `required_status_checks` rule when one genuinely exists (not just in a
   hand-constructed example).
2. **`--required` behaves normally in the steady state** — `gh pr checks
   --required` against a live open PR on that repo (#95928) succeeded and
   returned the correctly filtered checks, rather than erroring.

**What remains unverified: the actual failure mode this branch exists to
handle.** The `count is > 0` logic only matters when `--required` *still*
reports the empty "no required checks reported" error on a repo that
genuinely has required-check protection — the timing race described above,
where a required check is configured but hasn't posted its first status yet
(most likely to occur right after Step 7's `_CONFIRM` push, before Step 8's
re-check). Neither test above reproduces that race; #95928 was a stable,
already-checked PR, not one caught in the narrow post-push window. This case
is still supported only by the `gh` source reading and the linked upstream
issue (`cli/cli#8855`), not a live reproduction — reproducing it reliably
would require write access to a repo with `required_status_checks`
protection, timed immediately after a fresh push, which this verification
pass did not attempt.

This distinguishing check applies independently at both CI reads — Step 2's
provisional read and Step 8's post-push re-check — since either may hit a
`--required`-empty result, and each needs its own base-branch rules lookup
(the PR's base branch does not change between the two reads, so the lookup
result may be cached within a single skill run if convenient).

### Why CI is checked twice

Step 2 reads CI early, before any thread is resolved, purely as context shown
at the confirm gate (a human deciding whether to proceed benefits from
knowing CI state, even provisionally). But Step 7 pushes the `_CONFIRM`
execution record as a new commit — this moves `HEAD`. A verdict computed from
the Step 2 read would describe the pre-push commit, not the commit the human
is actually being told to merge. Step 8 re-fetches CI against the post-push
`HEAD` SHA before emitting the final verdict, so the report never claims
"ready to merge" against a commit whose checks haven't actually run yet.

### Bounded background-poll wait

Step 8's post-push CI read can hit real pending state, not just the
`--required`-empty ambiguity above — genuinely unfinished checks that
have posted but not completed. Waiting in the foreground (repeated
manual re-checks, or a blocking `sleep` loop in the session itself) is
explicitly discouraged by this harness's own tool guidance against long
or chained foreground sleeps. The supported mechanism instead is a
single backgrounded shell command running a bounded poll loop, relying
on the invoking agent harness's own background-task-completion
notification as the wake signal rather than the session polling for it
directly. This is a property of the harness currently driving these
sessions, not something this LRH repository itself can verify or
guarantee — an implementer on a different harness/backend should confirm
the equivalent notify-on-completion behavior exists there before relying
on it; absent that, fall back to a bounded foreground poll instead of an
unbounded one.

`STALE_AGE_SECONDS=900` (15 minutes) below is this mechanism's own
constant — the retired bot-retrigger mechanism (`round-cap-gate.md`'s
historical risk notes) used the same name and value for its own stalled-
session threshold, but that file no longer defines it; nothing currently
in this repository still exports a shared constant of this name, so this
is a fresh definition matching the prior value by precedent, not an
import.

**The poll predicate must reuse the branch-rules distinguishing check
above, not bypass it.** A predicate that maps `gh pr checks --required`'s
raw exit codes straight to pending (`8`) / success (`0`) / failure (`1`)
is wrong: exit `1` is ambiguous — it also fires when no
`required_status_checks` rule exists at all, the case the distinguishing
check above exists to rule out. Treating exit `1` as a terminal failure
signal would misfire on exactly the post-push race this section already
documents. `check_ci_predicate` below is a real, runnable implementation
of that logic — not illustrative shorthand — using a three-way return
code (`0` success, `1` terminal failure, `2` still pending) so the outer
loop can distinguish all three states explicitly, rather than inferring
"pending" from the absence of the other two.

**An empty check list is pending, never green.** Immediately after a
push — exactly when Step 8 runs — no check may have posted yet. Real
`gh pr checks` then errors with empty output ("no checks reported")
rather than printing `[]`, and on a base branch with no
`required_status_checks` rule the unfiltered fallback below hits that
same empty result. With zero entries, both `fail_count` and
`nonpass_count` come out `0` (or empty), so a predicate that only counts
failing and non-passing entries would report a false "CI green" for a
commit nothing has run against yet. The predicate therefore returns `2`
(pending) whenever the check list is empty, `[]`, or unparseable, before
counting anything. One consequence: a repository with no CI at all never
reads as green — the outer loop below times out with "CI still pending"
instead, which is the intended "no evidence, no green" outcome rather
than a hang.

**Check `mergeable` before reading an empty list as CI silence.** A PR whose
merge state is `CONFLICTING` stops triggering Actions and bot reviewers
entirely, and `gh pr checks` then reports "no checks reported" exactly as it
does for a push that CI simply has not picked up yet. Before the empty-list
branch treats the result as pending and keeps waiting, read
`gh pr view <pr-url> --json mergeable,mergeStateStatus`. `CONFLICTING` is a
**stop-and-report**: waiting will never turn it green, and the human resolves
the conflict. `UNKNOWN` is GitHub still computing the state, so re-read it
once or twice before treating the empty list as pending. This check applies
before the empty-list rule above and is the same one `/lrh-land` Steps 5 and 6 make.

**The checks must belong to the pushed commit.** `gh pr checks` reads the
status rollup of the PR's *latest commit as GitHub currently records it*
(`commits(last: 1)`), and the PR's head ref updates asynchronously after
`git push`. In that window, the rollup still describes the previous head
— whose checks may all have passed — so a non-empty, all-pass list is not
by itself proof about the commit just pushed. `gh pr checks --json`
exposes no commit SHA to compare against, so the predicate takes the
expected head SHA as an optional second argument and returns `2` until
the PR's `headRefOid` matches it. Always pass it at Step 8:

```bash
check_ci_predicate() {
  local pr_url="$1" expected_sha="${2:-}"
  local head_sha ci_json owner_repo base_branch required_count total fail_count nonpass_count

  if [ -n "$expected_sha" ]; then
    head_sha=$(gh pr view "$pr_url" --json headRefOid --jq '.headRefOid' 2>/dev/null)
    if [ "$head_sha" != "$expected_sha" ]; then
      return 2   # PR not yet at the pushed commit -- checks would describe the old head
    fi
  fi

  ci_json=$(gh pr checks "$pr_url" --required --json name,state,bucket 2>/dev/null)
  if [ -z "$ci_json" ]; then
    # --required errored -- disambiguate per the branch-rules check above
    owner_repo=$(echo "$pr_url" | sed -E 's#https://github.com/([^/]+/[^/]+)/pull/.*#\1#')
    base_branch=$(gh pr view "$pr_url" --json baseRefName --jq '.baseRefName')
    required_count=$(gh api "repos/${owner_repo}/rules/branches/${base_branch}" \
      --jq '[.[] | select(.type=="required_status_checks")] | length' 2>/dev/null)
    if [ -z "$required_count" ]; then
      return 2   # rules lookup itself failed -- inconclusive, treat as pending
    elif [ "$required_count" -eq 0 ]; then
      ci_json=$(gh pr checks "$pr_url" --json name,state,bucket 2>/dev/null)
    else
      return 2   # required checks exist but haven't posted yet -- pending
    fi
  fi

  total=$(echo "$ci_json" | jq 'length' 2>/dev/null)
  if [ -z "$total" ] || [ "$total" -eq 0 ]; then
    return 2   # no checks posted yet (or unparseable output) -- pending, never green
  fi

  fail_count=$(echo "$ci_json" | jq '[.[] | select(.bucket=="fail" or .bucket=="cancel")] | length')
  nonpass_count=$(echo "$ci_json" | jq '[.[] | select(.bucket!="pass")] | length')

  if [ "$fail_count" -gt 0 ]; then
    return 1
  elif [ "$nonpass_count" -gt 0 ]; then
    return 2
  else
    return 0
  fi
}

STALE_AGE_SECONDS=900
POLL_INTERVAL_SECONDS=30
EXPECTED_SHA=$(git rev-parse HEAD)   # the commit Step 7 just pushed
START=$(date +%s)
while true; do
  check_ci_predicate "<pr-url>" "$EXPECTED_SHA"
  STATUS=$?
  if [ "$STATUS" -eq 0 ]; then
    echo "CI green"
    exit 0
  elif [ "$STATUS" -eq 1 ]; then
    echo "CI failing" >&2
    exit 1
  fi
  if [ $(( $(date +%s) - START )) -ge "$STALE_AGE_SECONDS" ]; then
    echo "CI still pending after ${STALE_AGE_SECONDS}s" >&2
    exit 1
  fi
  sleep "$POLL_INTERVAL_SECONDS"
done
```

**Exit the backgrounded command itself with a distinguishing status, not
a bare `break`.** The loop's own `break` paths (terminal failure, and
timeout) would otherwise typically leave the command's exit status at
whatever the last-run statement inside the loop returned (an `echo`,
`sleep`, or the `[ ]` test itself) — usually `0` regardless of which
path was taken, which defeats the point of backgrounding this for a
caller that checks the process's own exit code afterward. `exit 0` on
success and `exit 1` on both terminal failure and timeout (report is via
the printed message, not the exit code, for that one) make the outcome
checkable from outside the loop.

Run this as a single backgrounded shell command at Step 8's CI re-check;
do not spread it across multiple foreground tool calls with the session
itself sleeping between them.

This predicate is CI-specific. A bot-response wait (waiting for the
automatic first-push reviewer's own reply, as opposed to a CI check)
needs a different predicate entirely — matching a review, issue comment,
or inline thread citing the current SHA, not a check-run state — and is
out of scope here. `round-cap-gate.md`'s own "reasonable wait" language
(`SKILL.md` Step 8) still leaves that predicate unspecified — this is a
known, deliberate gap this WI does not close, deferred to Stage 4 per
`PROP-INVOCATION-AND-GATE-RESET`'s own Non-Goals.

---

## `_CONFIRM` execution-record convention

Confirm-fixes executions use `AD_HOC` as the work item bucket, mirroring
`/lrh-review-response`'s `AD_HOC` convention — one primary execution entry per
work item, with side records linked via `rerun_of`.

**Filename suffix:** `_CONFIRM.md`, parallel to `/lrh-review-response`'s
`_REVIEW.md`.

**Slug derivation:** strip `<username>/<type>/` from the branch name, append
`-confirm`:

```
xenotaur/feat/wi-skills-lrh-confirm-fixes → wi-skills-lrh-confirm-fixes-confirm
```

**`rerun_of` population:** convert the branch slug to upper-underscore
form (`UPPER_SLUG`), then verify whether a genuine primary record with
exactly that slug exists — not a bare filename-suffix exclusion, which
would misclassify a primary record whose own topic slug ends in "review,"
"confirm," etc., and not a uniform substring/trailing-exact glob applied
to every candidate alike (both were tried in this project's own history
and both broke). See `/lrh-land/references/land-workflow.md` § A separate,
narrower algorithm for the two slug-based `rerun_of` searches for the full
algorithm (shared with `/lrh-review-response`'s own `rerun_of` search) and
why the two simpler attempts each failed:

```bash
UPPER_SLUG=$(echo "<branch-slug>" | tr '-' '_' | tr '[:lower:]' '[:upper:]')
```

Run the target-verification algorithm from that section against
`UPPER_SLUG` to get `$primary` and `$ambiguous`. If `$primary` is found, set
`rerun_of: <execution_id-from-the-primary-record>`. If both are empty (the
PR was created outside `/lrh-implement`, as in a planning-only PR with no
primary record), leave `rerun_of:` empty and note it in the body. If
`$ambiguous` is non-empty, also leave `rerun_of:` empty but note the
ambiguity explicitly rather than guessing — see `land-workflow.md`'s
provenance-check section for why this case can't be resolved from naming
alone.

**Cross-skill consistency:** because the provenance check identifies side
records by their actual naming convention rather than a hand-maintained
exclusion-glob, `/lrh-review-response`'s own `rerun_of` search uses the same
algorithm — there is no separate glob to keep in sync between the two
skills. This shared algorithm is applied to both
`src/lrh/skills/lrh-review-response/SKILL.md` and
`references/review-response-workflow.md` (and mirrored to `.claude/skills/`)
as part of this skill's implementation, not as a follow-up.

---

## Idempotency and re-run edge cases

The source of truth is **live GitHub thread state**, not the execution
record. Each run re-queries unresolved threads against the current `HEAD`;
threads resolved by a prior run drop out of the query automatically. This
makes re-runs naturally idempotent without special-casing.

### A prior `_CONFIRM` record exists on this branch

Unlike `/lrh-review-response`'s hard stop on a prior `_REVIEW` record (a
re-run there would double-push code), a prior `_CONFIRM` record is **not** a
blocker. Warn the user and proceed. Rationale: a confirm-fixes re-run is
cheap (mostly reads plus, at most, thread-resolution API calls) and safe —
GitHub thread state may have legitimately changed since the last run (a
reviewer replied, `/lrh-review-response` addressed more comments, CI
finished). A hard stop here would force an unnecessary explicit-rerun dance
for the normal "verify again after another review round" flow.

### All threads already resolved, CI green

A re-run in this state is a clean no-op after the empty-thread gate: Step 2's
thread list is empty, Step 6's thread-resolution verdict is green with nothing
to do (unless a top-level PR comment finding is still open), Step 7 writes the `_CONFIRM` execution record, and Step 8 reports
"already ready to merge" with the post-record `HEAD` SHA. No execution record
content changes meaningfully, but the record is still created for audit
continuity (each run's `_CONFIRM` record documents what was checked and when).
Do not skip the empty-thread gate's own summary and check just because there
are no threads; that gate replaced the old ungated fast path. What can now
change is only whether that gate's *live wait* is satisfied by a human reply
or by the `confirm_fixes_batch: auto_unless_unusual` autopilot predicate
(`WI-LRH-CHAIN-DEFAULTS-INCREMENT-2`) — the summary is always shown either
way, so the run is never silent about what happened.

### Partial resolution across rounds

Run 1 resolves 3 of 5 threads, surfaces 2 as Unaddressed, and the user runs
`/lrh-review-response` to address them. Run 2 of `/lrh-confirm-fixes` sees
only the 2 previously-unaddressed threads (the 3 resolved ones no longer
appear in `lrh github threads`' output) — this is the designed flow, not an
error condition.

### No open comments at all

Treat `lrh github threads --mode raw --state all`, filtered to
`isResolved == false`, as authoritative — not `lrh request review_response`'s
`Nothing to resolve:` report, which uses a narrower filter that excludes
outdated threads (see the Thread listing section above). Proceed to the
empty-thread gate, Step 6's empty-thread verdict, Step 7's `_CONFIRM` record,
and then the CI-only verdict path (Step 8) only when the `isResolved == false`
list itself is empty. A `Nothing to resolve:` report with a non-empty
`isResolved == false` list means outdated-but-unresolved threads exist —
proceed to verify them normally; do not skip.

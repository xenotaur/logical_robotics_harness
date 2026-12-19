# Session Triage Report Format

The report `/lrh-session-triage` presents, and the judgment block that ends
it. The block uses the steward snapshot schema's vocabulary
(`docs/reference/schemas/steward-snapshot.md` in the LRH repository). It is
meant to be one session's entry, keyed by the session id, in the judgments
file of the planned `lrh steward snapshot build`
(`WI-LRH-STEWARD-SNAPSHOT-BUILD`); that format is not defined yet, so adapt
the block if it differs.

## Report sections, in order

1. **Verdict** — one line: the `lifecycle` value, `task_done` when true,
   and a short reason. Example: "`waiting_on_user` (task done): its last
   turn asks whether to merge PR #12, which has since merged."
2. **Session** — title, folder, branch (and the app's branch when it
   differs), app state, last activity, PRs, and which transcript file was
   scanned (or why none was identified). For a session that was woken, its
   last few lines (at most 300 characters).
3. **Evidence** — what `lrh steward evidence` found: repository, branch PR
   and merge state, execution records on the default branch, worktree dirt,
   branch content on main. Cite fields, not impressions.
4. **Hard stops and review flags** — each `scan` finding with its code and
   detail, plus this skill's own `transcript_unidentified` when it applies.
   For each hard stop, what would clear it. For each review flag, a
   one-line finding: asked for (quote the preceding prompt) or not. After a
   wake, name the stops the wake itself will cause (`recent_activity`, and
   `open_question` or `open_offer` if the session ended on a question).
5. **Loose ends** — open PRs, unlanded execution records, a dirty worktree,
   unpushed commits, scratchpad deliverables, unapproved risky actions,
   claims from the woken session that git or GitHub contradicts. "None"
   when there are none.
6. **What archiving touches** — the worktree (kept or removed by the app),
   the branch, any open PR, and the transcript (kept by the app; export is
   a separate step).
7. **Recommendation** — one of: keep working; answer it (with the ready
   reply); wait (with the trigger); clean up (the loose ends, in order);
   archive (only for `ready_to_archive`); archive only with the
   maintainer's explicit yes (a session that could not be woken).
8. **Proposed follow-ups** — gaps in `evidence` or `scan` themselves, worded
   as inbox rows for a steward to file. Never filed by this skill.
9. **Judgment** — the fenced YAML block below.

Quote at most 300 characters of any one passage from the session, and never
code or diffs.

## Verdict → lifecycle

| Situation | `lifecycle` | Required detail |
|---|---|---|
| Active, or active within the scan's recency window with no open ask | `working` | `next_step` recommended |
| An open question, offer, card or gate for the maintainer | `waiting_on_user` | `ask` |
| Waits on a contributor, CI, another PR or a date | `parked` | `parked.waits_on`, `parked.trigger` |
| Task finished, loose ends remain | `cleanup` | `next_step` lists the loose ends |
| Task finished, no loose ends, not yet woken and verified | `done` | `done.reason`, `done.evidence` |
| Woken, its `/lrh-work-remains` report checked, nothing outstanding, no hard stop | `ready_to_archive` | `work_remains` |

`archived` is never this skill's verdict: archiving is someone else's step.

Any hard stop rules out `ready_to_archive`. `recent_activity` alone usually
means `working`; `open_question` and `open_offer` usually mean
`waiting_on_user`; `user_interrupted` means `waiting_on_user` (the session
waits to hear what the user wanted);
`open_pr_acted_on` means `waiting_on_user`, `parked` or `cleanup`, depending
on who the PR waits on.

## Filling `ask`

| Field | Rule |
|---|---|
| `kind` | `simple_yes` (one obvious reply), `choose` (pick among the session's options), `real_decision` (needs the maintainer's thought), `outside_step` (the maintainer acts outside the session first), `moot` (the question no longer matters, for example its PR already merged). |
| `gate` | `merge`, `closeout`, `plan_confirm`, `review_response`, `chain`, `question` or `offer`. |
| `question` | A quote of the session's question, at most 300 characters. |
| `ready_reply` | Required for `simple_yes` and `choose`: the exact text to paste, which must never be relayed by a steward. |
| `locks` | For a merge reply: a list of `{pr, head_sha}`, each `pr` a key in the snapshot's `prs` with a known `head_sha`, with the same SHA stated in the reply. |
| `after_reply` | What the session does next. |

Set `task_done: true` with `kind: moot`, and with a closeout gate whose work
is done.

## Filling the rest

- `done`: `reason` is `completed`, `abandoned`, `permanently_blocked` or
  `superseded`; `evidence` names the merged PR, the closeout record or the
  superseding session.
- `work_remains`: `{verdict, checked_at}`. `verdict` is a short summary of
  the woken session's `/lrh-work-remains` report after checking, such as
  "nothing outstanding (checked against gh and evidence)".
- `triage`: `verified` when this run checked the facts now; `stale` when it
  relied on facts older than 24 hours; `untriaged` is never written by this
  skill.
- `verified`: `{at, by, method}` — the UTC time, `lrh-session-triage`, and
  what was checked, such as "evidence + scan + woken work-remains".
- `next_step`: for `working` and `cleanup`, one line.

## The judgment block

Exactly these keys, omitting any that do not apply (the same keys as an
entry in the judgments file of `lrh steward snapshot build`):

```yaml
judgment:
  session_id: local_0a1b2c3d-0000-4000-8000-000000000001
  lifecycle: waiting_on_user
  triage: verified
  task_done: true
  ask:
    kind: moot
    gate: merge
    question: "Shall I merge PR #12 now?"
    after_reply: "Runs the closeout for PR #12."
  verified:
    at: "2026-12-15T09:30:00Z"
    by: lrh-session-triage
    method: "evidence + scan"
```

Facts such as `review_flags`, `prs`, `branch` and `repo` are not repeated
in the block: snapshot build is meant to copy them from the `evidence` and
`scan` output. The scan's `hard_stops` are not repeated either, but a stop
of this skill's own, `transcript_unidentified`, has no scan output to come
from: include it as `hard_stops: ["transcript_unidentified: <reason>"]` in
the block, so it is never lost downstream. `references/judgment-example.json` wraps a judgment in a
minimal snapshot so it can be checked with
`lrh steward snapshot validate`.

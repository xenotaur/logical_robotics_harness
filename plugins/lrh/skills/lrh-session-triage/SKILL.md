---
name: lrh-session-triage
description: >
  Judge one Claude Code desktop session and recommend what to do with it,
  report-only: a verdict (working, waiting on the user, parked, done,
  cleanup or ready to archive), the evidence for it, the hard stops and
  review flags from `lrh steward scan`, the git and GitHub facts from
  `lrh steward evidence`, loose ends, what archiving would touch, and a
  recommendation, ending with a machine-readable judgment in the steward
  snapshot schema's vocabulary. Before it ever recommends archiving, it
  wakes the session with one read-only /lrh-work-remains request and checks
  that report against git and GitHub. It never archives, answers, exports
  or writes anything. Sibling of /lrh-pr-triage, reusable inside or outside
  a session steward.
when_to_use: >
  Use when the user (or /lrh-steward-triage, for each candidate) wants a
  grounded judgment of one specific session: whether it is still working,
  waits on the user, is done, or can be archived. Do not use to triage the
  current session itself, to sweep many sessions at once, or to act on the
  verdict; acting is a separate, user-approved step.
argument-hint: "<session-id | exact title | folder>"
---

# lrh-session-triage Skill

Judges one Claude Code desktop session and recommends what to do with it,
following `PROP-LRH-SESSION-STEWARD` Decisions 3 and 7. Mechanical facts come
from `lrh steward evidence` (git and GitHub) and `lrh steward scan` (the
transcript); the judgment is this skill's, and every claim in the report
cites one of those outputs, a `gh` query, or the session's own words.

This skill is **report-only**. Its one outward action is waking the session
with a single read-only `/lrh-work-remains` request, and only when the
verdict would otherwise be "ready to archive". It never archives, stops,
renames or deletes a session, never answers a question or gate in it, never
exports a transcript, never writes the steward store, and never files
anything in any repository. Acting on the recommendation is the user's call,
made separately (for example through `/lrh-steward-triage`'s own gate).

---

## Inputs

```
/lrh-session-triage local_0a1b2c3d-...
/lrh-session-triage "Exact sidebar title"
/lrh-session-triage /path/to/the/session/folder
```

One session, named by its app session id (`local_...`), its exact sidebar
title, or its working folder. It must resolve to exactly one session other
than the current one. Optional: `--no-wake` to stop short of waking (the
verdict is then never `ready_to_archive`).

---

## Reference Knowledge

1. **`references/report-format.md`** — The report's sections, the verdict →
   `lifecycle` mapping, how to fill `ask`, `parked`, `done`, `work_remains`
   and `verified`, and the judgment block's exact keys. Load before Step 6.
2. **`references/judgment-example.json`** — A minimal steward snapshot whose
   one session entry is a worked judgment. It passes
   `lrh steward snapshot validate`; use it as the model for Step 7's block.
3. **`docs/reference/cli/steward.md`** (in the LRH repository, when
   available) — the `evidence` and `scan` output fields and every hard-stop
   and review-flag code.

---

## Execution Steps

### 1. Check the tools

Both must exit 0:

```bash
lrh steward evidence --help >/dev/null
lrh steward scan --help >/dev/null
```

If either fails, stop: say that this skill needs an `lrh` with `steward
evidence` and `steward scan` (`pip install -U` the LRH package, or install
from the repository with `scripts/develop`), and judge nothing.

The app's session tools (`list_sessions`, `get_session`, `list_events`, and
`send_message` or `SendMessage`) must be available. They are often deferred:
load them with ToolSearch first. **They work from a subagent too** (checked
for `WI-LRH-SESSION-TRIAGE`: a general-purpose subagent loaded and called
`list_sessions`, `get_session` and `list_events`, and ran both `lrh steward`
commands), so a caller may run this skill per candidate in a subagent. If
they are unavailable, stop and say so.

### 2. Resolve the session

- A `local_...` id: `get_session` with it.
- A title or folder: `list_sessions` (raise `limit` until the list is
  complete, and pass `include_archived: true` only if the user asked about
  an archived session), then keep rows whose `title` matches exactly, or
  whose `cwd` equals the folder.

Exactly one row must remain. Zero, or more than one, is a stop: list the
candidates (title, folder, last activity) and ask which one. Refuse the
current session (`get_session self` gives its id); a session can't triage
itself.

Record from `get_session`: `sessionId`, `title`, `cwd`, `branch`, `state`,
`isRunning`, `isArchived`, `prNumber`, `prState`, `lastActivityAt`,
`worktreePath`, `group`. `state` is the app's own mark (`needs_input`,
`working`, `unread`, `idle`, `failed`) and is reported raw as `app_state`;
it is evidence, never a verdict by itself.

The app's `branch` and `prNumber` can be stale: a session that switched
branches keeps reporting its first one. Read the folder's real branch with
`git -C "<cwd>" branch --show-current` and use that for `evidence`; when it
differs from the app's `branch`, say so in the report. A folder that no
longer exists is a loose end, and the session can't be woken.

### 3. Find the transcript

The app's session id is not the transcript's file name. Transcripts are
`<app-data-dir>/projects/<slug>/<child-id>.jsonl`, where `<app-data-dir>` is
`$CLAUDE_CONFIG_DIR` or `~/.claude`. The `<slug>` is usually the session's
`cwd` with every character that is not a letter or digit replaced by `-`,
but not always: some folders keep `_`, and very long paths are cut short
with a hashed suffix.

- Look in the folder named by that rule; if it is missing, try the same
  rule keeping `_`; if that is missing too, take every folder under
  `projects/` whose name starts with the first 100 characters of the slug.
- List the `.jsonl` files there. Several sessions can share a folder, and
  one session can leave several files.
- Scan every candidate in batch mode (Step 4) and keep those whose
  `last_activity_at` is within 5 minutes of the session's `lastActivityAt`.
- A time match alone does not prove identity: another session in the same
  folder can end at nearly the same time while the target's own transcript
  is missing. Confirm the single match by content: the last assistant text
  in the candidate file must be the same message `list_events` shows as the
  session's last assistant turn (compare its first 200 characters).
- If no candidate matches, more than one does, or the content check fails,
  the transcript is **unidentified**.
  That is a stop of this skill's own, not a scan finding: record it as
  `transcript_unidentified` in the judgment's `hard_stops` (Step 8), read
  the session with `list_events` only, and never recommend archiving.

### 4. Gather the facts

Run both, keeping the JSON:

```bash
lrh steward evidence --folder "<cwd>" --branch "<branch>" \
  --session-id "<sessionId>" --format json
lrh steward scan --transcript "<transcript path>" \
  --session-id "<sessionId>" --format json
```

Do not pass `--folder` to `scan`: it would override the working folder
recorded on each transcript entry, so bare PR numbers from a session that
worked in more than one checkout would be checked in the wrong repository.
Without it, each entry's own folder decides, and a PR whose repository
can't be resolved stays an `uncertain:` hard stop. For several candidate
transcripts, write a scan `--input` list of `{session_id, transcript}`
entries to the scratchpad and run once.
If `evidence` can't resolve a repository (a folder outside git, or no
`origin`), pass `--repository owner/name` only when the user named it; else
record the gap. `evidence` searches only the folder's own repository, so a
session working in one repository can own a PR in another. The app's
`prNumber` carries no repository; take each PR's repository and number
from the scan's `prs_acted_on[]` (`url`, or `repository` and `number`),
which lists merged and closed PRs too. Check each open one with
`gh pr view <url> --json state,headRefOid,mergeable` (a `CONFLICTING` PR is
a loose end the session may not know about).

Read the session's last turns with `list_events` (`limit` 20 to 40): what
it was asked, what it did last, and its last words to the user. Quote at
most 300 characters of any one passage, and never code or diffs.

### 5. Read the flags

- **Hard stops**: every entry in the scan's `hard_stops`, whatever its
  code (`open_question`, `open_offer`, `user_interrupted`,
  `open_pr_acted_on`, `recent_activity`, including those whose detail
  starts with `uncertain:`), plus this skill's own `transcript_unidentified`,
  rules out an archive recommendation, whatever the reading. Only the
  maintainer can override one; this skill never does, and says what would
  clear each.
- **Review flags** (`multi_day_prompts`, `memory_write`, `risky_action`,
  `pr_not_found`): read *all* the user's prompts, not just the tail
  (`list_events`, paging back with `before_uuid`). For each flag, state in
  one line whether the flagged action was asked for, using the scan's
  preceding prompt, and why the session's standing task is or isn't
  finished. An unapproved risky action is a loose end, reported first.
- **`pr_not_found`**: gh could not find a PR the session acted on. Decide
  whether it was ever real: a placeholder in a test command (such as
  `o/r#1`) needs only a note. If the flag says gh could not see the
  repository and the session's own words show a real PR there, treat it as
  an open PR you cannot check: a loose end, so no archive recommendation
  until the maintainer confirms its state.

### 6. Judge

Load `references/report-format.md`. Choose one `lifecycle`:

- `waiting_on_user` — the session waits on the maintainer (an open
  question, offer, card or gate). Fill `ask`: quote the question, choose
  `kind` and `gate`, and write a ready reply where one is plain.
- `working` — active, or recently active with no open ask.
- `parked` — waits on someone or something else (a contributor, CI, another
  PR); fill `parked.waits_on` and `parked.trigger`.
- `cleanup` — the task is done but loose ends remain (unlanded records,
  an open PR, a dirty worktree, scratchpad deliverables, an unapproved risky
  action); `next_step` lists them.
- `done` — finished with no loose ends, but not woken or not yet verified;
  fill `done.reason` and `done.evidence`.
- `ready_to_archive` — only after Step 7 succeeds.

Set `task_done: true` when the task is finished even though the session
still waits (a moot question, a closeout gate).

### 7. Wake before any archive recommendation

Only when Step 6 reached `done` with no hard stop and no loose end, and
`--no-wake` was not given:

1. Send exactly one message (`SendMessage` to the session id, or
   `send_message`):

   > Read-only request from /lrh-session-triage: please run
   > /lrh-work-remains and report. Do not change files, git state, PRs or
   > sessions, and do not start new work.

2. Wait for that turn to end: re-check `get_session` until `isRunning` is
   false, and confirm with `list_events` that a reply to the request has
   arrived (`state` alone can lag), at most every 30 seconds for up to 10
   minutes (use a background wait if the harness blocks a foreground
   `sleep`). Never send a second message, and never reply to what the
   session says. No reply in 10 minutes means the session could not be
   woken (below).
3. Waking can move a session's worktree or branch. Re-read `get_session`
   and `git -C "<cwd>" branch --show-current`, and rerun `lrh steward
   evidence` with the current folder and branch; keep the Step 4 scan for
   hard stops. Read the session's report with `list_events` and check every
   claim against the refreshed evidence and fresh `gh` queries: a session's
   report is input, not proof. A claim git or GitHub contradicts is a loose end. Quote the
   session's last few lines (at most 300 characters) in the report.
4. If the report shows nothing outstanding and nothing contradicts it, the
   verdict becomes `ready_to_archive`, with `work_remains: {verdict,
   checked_at}`. Otherwise it stays `done` or becomes `cleanup`. A question
   or offer in the report itself (for example "want me to file these?")
   means something is outstanding: not `ready_to_archive`.

Hard stops are judged on the Step 4 scan, taken before the wake. The wake
itself adds a new turn, so a later scan will show `recent_activity`, and
`open_question` or `open_offer` if `/lrh-work-remains` ended with a
question; the report names these wake-caused stops so a caller does not
count them against the session.

If the session can't be woken (its folder or transcript is gone, or the
message is refused), say so. The recommendation may then only be "archive
with the maintainer's explicit yes", and the report notes the fallback for
the close log.

### 8. Report

Present the report in the order `references/report-format.md` gives:
verdict, evidence, hard stops and review flags, loose ends, what archiving
touches, recommendation, then the judgment block. Gaps found in `evidence`
or `scan` themselves are listed under **Proposed follow-ups**; filing them
in the steward inbox is a separate, authorized steward action.

End there. Do not offer to archive or act: the caller or the user decides.

---

## Quality Checklist

- [ ] `lrh steward evidence` and `scan` were available, or the skill stopped
- [ ] The argument resolved to exactly one session, not the current one
- [ ] The transcript was identified by folder and last activity, or an
      `uncertain` hard stop was recorded
- [ ] Every claim cites `evidence`, `scan`, `gh`, or a quote of at most 300
      characters from the session
- [ ] No archive recommendation with any hard stop
- [ ] Every review flag has a one-line approval finding
- [ ] `ready_to_archive` only after one read-only wake whose report was
      checked against git and GitHub
- [ ] At most one message was sent to the session, and it was the
      read-only `/lrh-work-remains` request
- [ ] The judgment block uses only the keys and values in
      `references/report-format.md`
- [ ] Nothing was archived, answered, exported, filed or written

---

## What This Skill Does Not Do

- Does not archive, stop, rename, delete, export or reply to any session,
  and sends nothing but the one read-only wake.
- Does not write the steward store, its inbox or close log, or anything in
  any repository.
- Does not override a hard stop; only the maintainer can.
- Does not sweep several sessions or build a batch table — that is
  `/lrh-steward-triage`.
- Does not assemble a snapshot. The planned `lrh steward snapshot build`
  (`WI-LRH-STEWARD-SNAPSHOT-BUILD`) is meant to read the judgment block as
  one entry of its judgments file; adapt the block if that format, once
  defined, differs.
- Does not triage the current session.

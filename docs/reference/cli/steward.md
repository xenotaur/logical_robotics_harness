# `lrh steward`

`lrh steward` owns the session steward's store: its run records, their
leases, and the run-tagged rows in the shared inbox and close log. It also
gathers read-only evidence about individual sessions (`evidence`) and
scans their transcripts for hard stops and review flags (`scan`). The
steward skills read and write the store only through these commands, so
nothing in it is hand-edited. See `PROP-LRH-SESSION-STEWARD` for the design
and `WS-LRH-SESSION-STEWARD` for the build order.

The CLI only reads and writes files. It never calls the Claude desktop app's
session tools; the skills do that.

## Subcommands

```bash
lrh steward init [options]
lrh steward start --scope KIND:VALUE [--scope ...] --steward-session ID [options]
lrh steward status [--session ID] [--folder PATH] [--repository NAME] [options]
lrh steward renew RUN_ID [options]
lrh steward handover RUN_ID --handoff-file PATH [--successor RUN_ID] [options]
lrh steward inbox add --run RUN_ID --destination D --summary TEXT --source TEXT [options]
lrh steward log append --run RUN_ID --session TEXT [options]
lrh steward evidence --folder PATH --branch NAME [options]
lrh steward evidence --input FILE [options]
lrh steward scan --transcript PATH | --transcript-id ID [options]
lrh steward scan --input FILE [options]
lrh steward snapshot validate PATH [--format text|json]
lrh steward snapshot render PATH [--out PATH] [--format artifact|standalone] [--check]
lrh steward snapshot build --sessions FILE --threads FILE [options]
lrh steward threads validate PATH [--format text|json]
lrh steward threads resolve THREADS FACTS [--format text|json]
```

| Subcommand | Behavior |
|---|---|
| `init` | Creates the store, or adopts an existing one without changing any file in it. |
| `start` | Opens a run over one or more scopes. Refuses an equal-specificity overlap with an active run unless `--allow-overlap` is given. |
| `status` | Read-only. Lists active, stale and closed runs and, given a target, which run owns it. |
| `renew` | Renews an open run's lease by setting `heartbeat_at` to now. |
| `handover` | Closes a run, writes its handoff section, and links the successor both ways. |
| `inbox add` | Allocates the next `INBOX-NNN` from `next_id` and appends a run-tagged row. |
| `log append` | Appends one run-tagged row to the append-only close log. |
| `evidence` | Read-only. Reports a session's repository, PR, merge state, execution records, worktree dirt and whether its branch is on the default branch. Does not touch the store. |
| `scan` | Read-only. Reads a session transcript and reports hard stops (open question or offer, interrupt, open PR acted on, recent activity) and review flags (multi-day prompts, memory writes, risky actions). Does not touch the store. |
| `snapshot validate` | Read-only. Checks a steward snapshot JSON file against schema v1. |
| `snapshot render` | Writes the work dashboard page from a valid snapshot. Changes no other file. |
| `snapshot build` | Assembles a snapshot from the session list, `threads.yaml` and the optional evidence, scan, inbox and judgments files. Writes only to stdout, `--out`, or a named store's `snapshots/`. |
| `threads validate` | Read-only. Checks a `threads.yaml` thread map. |
| `threads resolve` | Read-only. Assigns each session in a session-facts file to one thread. |

Every subcommand except `evidence`, `scan`, `snapshot validate`, `snapshot
render`, `snapshot build`, `threads validate` and `threads resolve` takes
these options (`evidence` and `scan` take only `--format`; the two
validators take a path and `--format` only; `snapshot render`, `snapshot
build` and `threads resolve` take the options in their own sections):

| Option | Behavior |
|---|---|
| `--archive-root` | Session archive root. The store is `<archive-root>/claude/triage/`. Default: `$LRH_SESSION_ARCHIVE_ROOT`, else `~/.local/share/lrh/session-archive` (the same resolution as `lrh sessions`). Tests and dry runs should point this at a temporary directory. |
| `--format` | `text` (default) or `json`. JSON goes to stdout; errors go to stderr only. |

Exit codes: `0` on success, `1` when `start` refuses an overlap or `renew`
refuses a run whose scope was taken over, `2` for any other error (no store,
unknown or closed run, bad scope, non-positive `--stale-hours`, malformed
file, missing subcommand).

## Store layout

```text
<archive-root>/claude/triage/
  runs/<run-id>.md        one record per run (CLI-owned frontmatter)
  inbox.md                shared inbox; frontmatter holds next_id
  session-close-log.md    append-only close log
  snapshots/  digests/  rescued/
```

Other files already in the store, such as a pilot `controller.md`, `tools/`
or dated folders, are left untouched and reported by `init` under
`left untouched` (`other` in JSON).

Commands that write to the store (`init`, `start`, `renew`, `handover`,
`inbox add`, `log append`) hold an advisory lock on `.steward.lock` in the
store where the platform supports one, and every write is atomic. `init`
holds it while it checks for and creates `inbox.md` and
`session-close-log.md`, so two `init` runs, or an `init` racing an append,
can't replace a file that already has rows. Filesystem and decoding errors
(an unwritable archive root, a file that isn't UTF-8) are reported as
`error: ...` with exit `2`.

## `init`

Creates `claude/triage/`, `runs/`, `snapshots/`, `digests/`, `rescued/`,
`inbox.md` (with `next_id: INBOX-001`) and `session-close-log.md`, each only
if missing. An existing file is never rewritten or reformatted. It is
reported as adopted. Running `init` twice is safe; the second run creates
nothing.

JSON fields: `store`, `created`, `adopted`, `other`.

## `start`

| Option | Behavior |
|---|---|
| `--scope KIND:VALUE` | Repeatable. `KIND` is `session`, `folder`, `repository` or `machine`. Folder values are made absolute and normalized. |
| `--steward-session` | Id of the session running this steward run. |
| `--predecessor RUN_ID` | The run this one continues. Refused if that run already has a successor or another run already continues it. If it is closed, it gets this run as its successor; if it is still open, `handover` links this run when it closes it. |
| `--allow-overlap` | Open the run even when an active run already holds one of the same scopes. A warning goes to stderr. |
| `--stale-hours` | Lease age after which a run stops counting as active when checking overlaps (default `24`). |

The run id is the UTC start time plus a random suffix, such as
`20261205T120000Z-3fa9`, so ids sort by start time. The record's
frontmatter holds `run_id`, `steward_session`, `scope` (a list of
`{kind, value}`), `status` (`active` or `closed`), `started_at`,
`heartbeat_at`, `closed_at`, `predecessor` and `successor`, all as UTC
timestamps or ids. The body has `## Notes` (free for the steward) and
`## Handoff` (written by `handover`).

An overlap means an active run already has a scope entry of the same kind
and value. All `machine` entries count as the same target whatever their
value, since the store belongs to one machine. A more specific scope inside
a broader one, such as a session inside a folder run, is not an overlap.

## `status`

| Option | Behavior |
|---|---|
| `--session`, `--folder`, `--repository` | Describe a session to resolve ownership for. Give any combination. |
| `--stale-hours` | Lease age after which an open run is reported as `stale` (default `24`). |

Each run is reported as `active`, `stale` (open, but its `heartbeat_at` is
older than the threshold) or `closed`. Stale and closed runs own nothing.

**Ownership.** Among active runs whose scope matches the target, the most
specific one owns it:

1. `session` (the exact session id),
2. `folder` (the target folder, or any folder under it; a deeper folder
   beats a shallower one),
3. `repository` (the exact repository name),
4. `machine` (covers every session on the machine).

If two or more runs tie at the most specific level, no run owns the target
and the tie is reported as a conflict. Matching runs at a broader level are
listed as delegating: they must leave that session to the owner.

JSON fields: `store`, `now`, `stale_hours`, `counts` (`active`, `stale`,
`closed`), `runs` (each with its frontmatter plus `state` and `path`), and
`resolution` (`target`, `owner`, `owner_scope`, `conflict`, `delegating`),
which is `null` when no target was given.

## `renew`

Sets an open run's `heartbeat_at` to now. A steward renews its lease while
it works; a run that stops renewing goes stale after `--stale-hours`
(default `24`) and another steward can take over its scope. A closed run
can't be renewed. A stale run can't be renewed once an active run has taken
over one of its scopes (exit `1`), since reviving it would tie with that
run.

## `handover`

| Option | Behavior |
|---|---|
| `--handoff-file` | Markdown for the handoff: what's in flight, linked sessions, last questions asked. |
| `--successor RUN_ID` | The run taking over. Its `predecessor` is set to this run. It is refused if that run already has a different predecessor, if another run was already started with `--predecessor` pointing at this run, if it is closed, or if it comes earlier in this run's handover chain (which would make a cycle). Without it, that run, if any, is linked as the successor. |

Sets `status: closed` and `closed_at`, replaces the `## Handoff` section with
the file's contents, and records the successor. Handing over an already
closed run is an error.

## `inbox add`

| Option | Behavior |
|---|---|
| `--run` | Run id the row is tagged with. The run must exist and be open. |
| `--destination` | Where the item should end up, such as `lrh-wi`, `cleanup` or `decision`. |
| `--summary` | The item and its evidence. |
| `--source` | Where it came from, such as a session. |
| `--where` | Optional pointer (default empty). |
| `--status` | Item status (default `open`). |

Reads `next_id: INBOX-NNN` from the frontmatter, uses it as the new item's
id, and increments it, keeping its zero padding. The row is appended to the
end of the first table whose first column is `ID`. Columns are matched by
header name (`ID`, `Status`, `Destination`, `Item...`, `Source`, `Where`,
`Run`). If the table has no `Run` column, the run tag `` (run `<id>`) `` is
added to the `Source` cell instead; the header is never rewritten. Only the
`next_id` line and the new row change. The file keeps its permission bits
and its line endings (LF or CRLF).

JSON fields: `inbox_id`, `next_id`, `path`.

## `log append`

| Option | Behavior |
|---|---|
| `--run` | Run id the row is tagged with. The run must exist and be open. |
| `--session` | The session's title and id. |
| `--date` | Row date (default: today, UTC). |
| `--verdict`, `--inbox-items`, `--export`, `--worktree-removed`, `--archived` | The other columns (default empty). |

Appends one row to the end of the first table whose first column is `Date`,
matching columns by header name. If the table has no `Run` column, the run
tag goes in the `Session` cell. Earlier rows are never edited.

JSON fields: `path`, `row`.

## `evidence`

Gathers the mechanical facts a steward needs to triage a session, without
waking it. The session list (folder, branch) comes from the desktop app's
session tools, which only skills can call, so the skill passes the values in.

| Option | Behavior |
|---|---|
| `--folder`, `--branch` | The session's working folder and branch (single-session mode). |
| `--session-id` | Optional id echoed in the result. |
| `--repository OWNER/NAME` | Overrides, or supplies, the repository the folder's `origin` resolves to. A mismatch with the folder's origin is reported (`repository.mismatch`), not silently resolved. |
| `--pr URL` | Use this PR instead of matching by head branch. Refused (`pr.status: refused`, `reason: pr_repository_mismatch`) unless both the requested URL and the URL gh returns for it are in the resolved repository (a returned URL elsewhere also records a `repository_redirect` error); a different head branch is flagged (`head_mismatch`). |
| `--input FILE` | Batch mode: a JSON list of `{"session_id", "folder", "branch"}` objects (optionally `repository` and `pr`). Prints one JSON array. Not combinable with `--folder`, `--branch`, `--session-id`, `--pr` or `--repository`. |
| `--fetch` / `--no-fetch` | Whether to fetch `origin` before reading the default branch (default: fetch). |
| `--format` | `text` (default) or `json`. |

What it checks, in order:

1. **Folder.** `folder_status` is `ok`, `folder_missing` or
   `not_a_git_repo`. Without a git folder the git-based sections are
   `not_checked`, but `--repository` still lets the PR be matched.
2. **Repository.** The raw `remote.origin.url` (not `git remote get-url`,
   so `insteadOf` rewrites don't change the answer), normalized from GitHub
   HTTPS or SSH form to `owner/name`. `origin_status` is `ok`, `no_origin`
   or `non_github_remote`; no repository is guessed.
3. **PR.** `gh pr list --repo <owner/name> --head <branch> --state all`.
   Only PRs whose URL is in that repository and whose head is that branch
   count, so a PR with the same number in another repository can never
   match. If gh returns PRs only from another repository (for example after
   a rename or transfer), nothing matches and a `repository_redirect` error
   explains why. `pr.status` is `matched`, `no_pr`, `ambiguous_pr` (with
   `candidates`), `refused`, `not_checked` or `error`.
4. **Execution records.** On `origin/<default>`, not the working tree:
   records under the repository root's `project/executions/` (also when the
   folder is a subdirectory) whose frontmatter `pr:` equals the matched PR's
   URL, quoted or not, with their `status`. `records.status` is `ok`,
   `no_pr` (no single matched PR: `no_pr`, `ambiguous_pr`, `refused` or
   `error`), `not_lrh_project` (no `project/executions/`) or
   `default_branch_unknown`.
5. **Worktree.** Counts of modified and untracked paths, the current branch,
   and `on_branch` (whether the worktree is still on the reported branch).
6. **Branch content.** The branch tip (local branch, else
   `origin/<branch>`; `branch_missing` if neither exists) compared with
   `origin/<default>` by patch id (`git cherry`): `unique_commits`.

The default branch is `origin/HEAD`, falling back to `origin/main` and then
`origin/master`.

### Merged-PR coverage

Squash merges change patch ids, so a squash-merged branch still shows unique
commits. A merged PR can override that, but only for the revision it
merged. `covered_by_merged_pr` is true only when all of these hold:

- exactly one PR matched (else `coverage_reason: no_unique_pr`) and it is
  merged (else `not_merged`);
- its merge commit is in the local clone (else
  `merge_commit_missing_locally`, typical under `--no-fetch`) and reachable
  from `origin/<default>` (else `merged_into_other_branch`);
- its head as merged is in the local clone (else
  `merged_head_missing_locally`) and the branch tip has no commits after it
  (else `commits_after_merged_head`).

`on_default_branch` is true when the branch is covered. Otherwise it is
false when `unique_commits` is above 0. When `unique_commits` is 0 it depends
on the merge check, because `git cherry` skips merge commits: each merge
commit on the branch is re-run with `git merge-tree --write-tree` and its
recorded tree compared with the result. If every merge reproduces
(`merge_check: clean`, or `no_merges`), `on_default_branch` is true. If any
merge carries its own changes, had a conflict, or has more than two parents
(`merge_check: unverified`, listed in `unverified_merges`), it is null:
unknown, never true. `merge_check` is `not_needed` when the check didn't run.
A branch that gained commits after its PR merged, or whose PR merged into
another branch, is never reported as on the default branch.

### Side effects

Evidence never changes the inspected checkout's working tree, index or
branches. Every git call sets `GIT_OPTIONAL_LOCKS=0` and
`GIT_TERMINAL_PROMPT=0`, and, unless you set `GIT_SSH_COMMAND` or
`GIT_SSH` yourself, `GIT_SSH_COMMAND="ssh -o BatchMode=yes"` so ssh never
prompts. Status runs as `git --no-optional-locks
status`. The fetch runs as `git fetch --no-auto-maintenance
--no-write-commit-graph --no-write-fetch-head --no-tags --no-prune
--recurse-submodules=no --refmap= origin
+refs/heads/*:refs/remotes/origin/*`: the empty refmap ignores the
repository's own `remote.origin.fetch` mappings, so it moves only
`refs/remotes/origin/*` refs and writes the fetched objects, and nothing
else. `--no-fetch` skips it; the result's `fetched` field says whether it
ran. The merge check writes its trees to a throwaway object directory, so
the inspected repository gains no objects, with `GIT_NO_LAZY_FETCH=1` so a
partial clone never fetches missing blobs.

### Errors and exit codes

A failure on one session (gh authentication, network, a git error) is
recorded in that session's `errors` list as `{step, category, message}` and
never stops the batch. gh failures keep `gh`'s own categories (`network`,
`authentication`, `api`, `command`); other categories are `git`, `timeout`,
`input`, `repository_redirect` and `internal` (an unexpected failure,
recorded rather than raised; if it escapes every step, the entry has
`folder_status: error`). The `gh` calls themselves have no timeout. Exit `0` when every session produced a
result, even with negative findings; `2` for usage or input-file errors.

JSON fields per session: `session_id`, `folder`, `branch`, `folder_status`,
`repository` (`name`, `source`, `folder_repository`, `origin_status`,
`mismatch`), `fetched`, `pr` (`status`, `searched_repository`, `reason` for
`not_checked` and `refused`, `requested_pr` for a refused `--pr`,
`candidates` for `ambiguous_pr`, and for a match `number`, `url`, `state`,
`merged_at`, `merge_commit`, `base`, `head`, `head_oid`, `source`, plus
`head_mismatch` with `--pr`), `default_branch`, `records` (`status`, `ref`,
`items[]` of `path` and `status`), `worktree` (`status`, `modified`,
`untracked`, `current_branch`, `on_branch`), `branch_content` (`status`,
`default_ref`, `tip_ref`, `tip`, `unique_commits`, `covered_by_merged_pr`,
`coverage_reason`, `merge_check`, `unverified_merges`, `on_default_branch`),
and `errors`.

## `scan`

```bash
lrh steward scan --transcript tests/fixtures/steward_scan/open_offer_no_question_mark.jsonl \
  --now 2026-12-12T00:00:00Z --format json
```

Reads one Claude Code session transcript (JSONL) and reports what triage
must know before it judges the session, without waking it
(`PROP-LRH-SESSION-STEWARD` Decision 7). It never writes to the transcript,
the store or the session, and it decides nothing: the skills do.

| Option | Behavior |
|---|---|
| `--transcript PATH` | The transcript file. |
| `--transcript-id ID` | Finds `<app-data-dir>/projects/*/<ID>.jsonl`; zero or several matches is an error for that session. |
| `--app-data-dir PATH` | Default `$CLAUDE_CONFIG_DIR`, else `~/.claude`. |
| `--session-id ID` | Echoed in the result, to match it to an app session. |
| `--folder PATH` / `--repository NAME` | The repository for bare PR numbers (`gh pr comment 5`). Default: the GitHub `origin` of the working folder recorded on the entry that ran the command. |
| `--input FILE` | Batch mode: a JSON list of `{session_id, transcript | transcript_id, folder, repository}` entries (exactly one of `transcript` and `transcript_id`). Prints a JSON list. |
| `--now TIME` | ISO-8601 time to judge recency against (a bare time is UTC). Default: now. Pin it to rerun a scan reproducibly. |
| `--recent-days N` | Activity within `N` days of `--now` is a hard stop. Default `2`. |
| `--format` | `text` (default) or `json`. |

Each finding is `{code, detail, evidence}`, where `evidence` is the
transcript entry's 0-based line `index` and `timestamp` (or null). Details
quote at most a short excerpt.

**Hard stops** (`hard_stops`) keep a session out of any archive proposal:

| Code | When |
|---|---|
| `open_question` | The last turn has a wrap-up `ask`, or an `AskUserQuestion` or `ExitPlanMode` card with no answering tool result (one finding each). A later wrap-up with no `ask` clears an earlier one; a card result that is an interrupt does not answer it. Also reported, prefixed `uncertain:`, when lines in the last turn can't be parsed, or when no line forms a readable conversation. |
| `open_offer` | Otherwise, assistant text the user was left with ends in `?` (closing brackets and quotes ignored) or contains an offer phrase such as "waiting on your", "let me know", "just say", "want me to", "shall I", "would you like", "your call". That is the last text of the turn, and also the last text before each message from another session or harness event, which are not replies. Also reported when any unanswered text block of the last turn, not only the final one, hands the next step to the user with an instruction: "paste back", "paste … here", "report back", "send me/it/them" at the start of a sentence or of a list item (indented or bold allowed), optionally after "please", or after another imperative and "and"/"then" ("Run it and paste the output here"), or "once you have run/done/pasted/…". Narration such as "it will report back" or "I'll paste it here" does not count. Answering a card addresses the text before it. |
| `user_interrupted` | The last conversation entry is the user's `[Request interrupted…]`, as text or as an interrupted tool result. The detail quotes the assistant text before it. |
| `open_pr_acted_on` | A PR the session linked, created, merged, reviewed, commented on, edited, closed, reopened, marked ready or checked out, or wrote to through `gh api` (`-X POST`/`PUT`/`PATCH`/`DELETE`, or fields without a method; a plain GET is a read), is `OPEN` per `gh pr view`. A PR gh cannot find ("Could not resolve to a Repository" or "…a PullRequest") is recorded with state `NOT_FOUND` and raises the `pr_not_found` review flag instead. Reported with an `uncertain:` detail when the PR's state or repository can't be established for any other reason, or when the command named no PR (`gh pr merge --merge` on the current branch, or a branch name). |
| `recent_activity` | The newest entry timestamp is within `--recent-days` of `--now`. File modification times are never used: mirrored and copied transcripts change them. Reported as `uncertain:` when no entry has a readable timestamp, or an entry after the newest readable one has none or an unreadable one. |

**Review flags** (`review_flags`) are things to check, not blockers:

| Code | When |
|---|---|
| `multi_day_prompts` | User prompts on three or more calendar days, counted in UTC; `days` lists them. |
| `memory_write` | A `Write`/`Edit` to a `.claude/memory/` or `.claude/projects/<p>/memory/` path; a shell redirect, `tee`, or in-place `sed -i`/`perl -i` into one; a `cp`, `mv`, `install`, `rsync` or `ln` whose destination is one (copying out of memory is not a write); or a `memory write` command run through `lrh`, a shell alias `L`, or python running lrh's CLI, with any options before `memory` (not `--help`). A `memory` directory elsewhere, such as `project/audits/docs/memory/`, is not one. |
| `pr_not_found` | A PR the session acted on that gh reports does not exist or cannot see (a placeholder such as `o/r#1` in a test command, or a private repository without access). `pr` names it, and the detail says whether gh could not see the repository (it may not exist, or the token may lack access) or saw it but found no such PR. Not a hard stop; check whether it was real. |
| `risky_action` | `gh pr merge`, any `vcs merge`, a push whose destination is `main` (`HEAD:main`, `branch:main`, `refs/heads/main`), a forced branch delete (`-D`, `-d -f`, `--delete --force`), `git reset --hard`, `rm`, or a session archive or delete tool. `action` names it. |

Every review flag carries `preceding_prompt` (`index`, `timestamp`,
`excerpt`): the last real user prompt before it, so a reader can see
whether the user asked for it.

What counts as the user's turn: a `user` entry that is not a tool result,
an interrupt, a subagent (`isSidechain`) or meta entry, a compaction
summary, a harness event (`<task-notification>`, `<side-sessions-event>`,
local command output), or a message from another session (an entry whose
`origin.kind` is `peer`, or that starts "Another Claude session sent a
message"). `<system-reminder>` blocks are removed first, so a reply sent
from a question card counts.

Shell commands are split on newlines, `;`, `&`, `|`, parentheses, `$(`
and backquotes outside quotes, and the script inside `sh -c '...'` is
scanned too. Each command is judged by its executable, found after
`VAR=value` assignments and wrapper commands (`env`, `sudo`, `timeout`,
`nice`, `nohup`, `xargs`, with their options and values), so `echo gh pr
merge 12` is only text; command paths (`/bin/rm`) count, and gh's global
`-R`/`--repo` before the subcommand is read. Heredoc bodies are dropped
first, so a script that only contains `git push origin HEAD:main` as text is
not a push; `<<` inside quotes, a here-string (`<<<`) or arithmetic does not
start one, and quoted or hyphenated delimiters (`<<'EOF-CASE'`) are read
whole. This is a heuristic, not a shell parser: it
errs towards reporting.

JSON fields per session: `session_id`, `transcript`, `status` (`ok`,
`transcript_missing`, `unreadable`, `error`), `entries`, `malformed_lines`,
`last_activity_at`, `prompt_days`, `repository` (for the last entry),
`prs_acted_on[]` (`repository`, `number`, `how`, `evidence`, `state`, and
`url` when the PR could be named, or `note` when it couldn't), `hard_stops`,
`review_flags` and `errors` (`{step, category, message}`, as for
`evidence`). The only network calls are `gh pr view` for PR state. Exit `0`
when every session produced a result; `2` for usage or input-file errors
and a bad `--now`.

## `snapshot validate`

```bash
lrh steward snapshot validate PATH [--format text|json]
```

Checks one steward snapshot JSON file against schema v1, documented in
[Steward Snapshot](../schemas/steward-snapshot.md). It reads only the file at
`PATH`: it never opens the store, the app's sessions or GitHub, so it works
on a hand-written snapshot as well as on one a command wrote.

| Exit code | Meaning |
|---|---|
| `0` | Valid. Warnings may still be reported. |
| `1` | Invalid: at least one error. |
| `2` | Usage error, or the file could not be read or is not valid JSON. The message goes to stderr and nothing goes to stdout. |

Text output is a verdict line, then one line per finding:

```text
snapshots/latest.json: invalid (1 error(s), 1 warning(s))
error [unknown_lock_pr] sessions[1].ask.locks[0].pr: example-org/alpha#99 has no entry in prs
warning [missing_pr] sessions[0].prs[0]: example-org/alpha#40 has no entry in prs
```

JSON fields: `path`, `valid`, `errors`, `warnings`. Each finding is
`{code, location, message}`; the codes are listed in the schema reference's
[Validation rules](../schemas/steward-snapshot.md#validation-rules).

## `snapshot render`

```bash
lrh steward snapshot render PATH [--out PATH] [--format artifact|standalone] [--check]
```

Turns one steward snapshot into the work dashboard page
([`PROP-LRH-WORK-DASHBOARD`](../../../project/design/proposals/proposed/lrh-work-dashboard/00_proposal.md)
Decisions 5-6). It validates the snapshot first, exactly as `snapshot
validate` does, and renders nothing if there is any error. Like the
validator, it reads only the file at `PATH`. It does not publish the page:
publishing a private artifact is the steward digest's job.

| Argument or option | Behavior |
|---|---|
| `PATH` | The snapshot JSON file. |
| `--out PATH` | Output path. Default: `dashboard.html` next to the snapshot, so rendering `snapshots/latest.json` in the store writes `snapshots/dashboard.html` there. An existing page is replaced atomically, with the mode an ordinary write would give it. The snapshot itself is never overwritten, even through a symlink or a name differing only in case. |
| `--format` | `artifact` (default) writes the page body for a claude.ai artifact publish, with no doctype wrapper. `standalone` wraps it in a complete HTML document to open directly from disk. Session titles are links only in `standalone`; `artifact` has a **Copy session link** button beside each title, because the claude.ai artifact viewer refuses `claude://` links. Paste the copied link into a browser's address bar, or pass it to `open` on macOS. |
| `--check` | Validate only and print the verdict as `snapshot validate` does; write nothing. |

| Exit code | Meaning |
|---|---|
| `0` | Rendered (or, with `--check`, valid). Warnings go to stderr (stdout with `--check`). |
| `1` | The snapshot has errors; they go to stderr (stdout with `--check`) and nothing is written. |
| `2` | Usage error, the file could not be read or is not valid JSON, `--out` names the snapshot itself, or the page could not be written (including text that cannot be encoded as UTF-8). |

The page shows, in order:

1. A header: counts of sessions, waiting on you, working, parked, ready to
   close and Unsorted, and the snapshot time. All counts and ages are
   derived from the snapshot; none are stored in it.
2. **Needs you:** the steps outside any session (`user_actions`), then each
   `waiting_on_user` session in exactly one group, shown in this order:
   outside steps, merges, one reply to resume, real decisions, close-outs.
   A session goes to the first group it matches, in this order:
   `ask.kind: outside_step`; `moot`; `real_decision`; a `closeout` gate with
   `task_done`; a `merge` gate; anything else (`simple_yes` or `choose`).
   It ends with **Untriaged signals**, which are unverified and not counted:
   sessions whose scan found an open question or offer (`open_question` or
   `open_offer` hard stops), and open inbox rows that name no listed session
   (`inbox_items`). Left out are sessions already waiting on you, and those
   whose `triage` is `verified` with a `verified.at` at most 24 hours before
   `generated_at`.
3. **Threads:** the thread tree, with lifecycle counts at every node (a node
   counts its descendants), each opening to a table of its sessions.
4. **Parked**, **Ready to close** (`ready_to_archive`, with any hard stops),
   **Unsorted** (with the tied threads) and **Ready to start**.

Threads, Parked, Ready to close and Unsorted show each session's PRs with a
link and state.

Each Needs-you card shows the exact sidebar title and group, the quoted
question, its evidence (`verified`) and age, and, when `ask.ready_reply` is
present, the reply with a **Copy** button and every `{pr, head_sha}` lock it
is pinned to. A card is marked **Check before sending** when it has no
`verified` evidence, when its evidence or any locked PR's `checked_at` is
more than 24 hours older than `generated_at`, or when any lock's `head_sha`
names a different commit from that PR's recorded head (a short SHA that
prefixes the other counts as the same commit).

The page is self-contained and safe to publish privately:

- Every snapshot value is HTML-escaped and shown exactly as written.
- The snapshot is embedded as JSON in a `<script type="application/json">`
  element, escaped so no value can close it.
- It loads nothing external (system fonts, no images or remote scripts).
- Its only links are same-page `#` anchors, PR keys linked to their GitHub
  pages, `https://` URLs found in text and, in the `standalone` format only,
  session titles. A title links to `claude://claude.ai/epitaxy/<id>`, which
  opens the session in the desktop app. That link is built by the
  [shared route](../../conversations/session_deep_links.md) from an id of the
  form `local_<uuid>`, never copied from the snapshot. A title whose id has
  any other form gets neither a link nor a copy button.
- Status is a text label plus a shape, never colour alone.

## `snapshot build`

```bash
lrh steward snapshot build --sessions FILE --threads FILE [--evidence FILE]
    [--scan FILE] [--inbox FILE] [--judgments FILE] [--now TIME] [--run ID]
    [--steward-session ID] [--out FILE | --archive-root PATH]
```

Assembles one steward snapshot (schema v1) from the steward's input files,
assigns each session a thread by
[Thread resolution](../schemas/steward-snapshot.md#thread-resolution), and
validates it as `snapshot validate` does before writing anything. It reads
only the files it is given and makes no network, git or `gh` calls. The
input formats and the field-by-field mapping are in
[Snapshot build](../schemas/steward-snapshot.md#snapshot-build).

| Option | Behavior |
|---|---|
| `--sessions FILE` | Required. The session-list JSON the steward skill dumps from the app. |
| `--threads FILE` | Required. The `threads.yaml` thread map. |
| `--evidence FILE` | The JSON list `lrh steward evidence --input FILE --format json` prints. A text report fails to parse (exit 2); a single object is an input error (exit 1). |
| `--scan FILE` | The JSON list `lrh steward scan --input FILE --format json` prints, with the same rules. |
| `--inbox FILE` | The steward `inbox.md`; open rows add their IDs to the sessions they name, and rows that name no listed session go to `inbox_items`. |
| `--judgments FILE` | The steward's judgments. Without it, every session is `working`, `untriaged`. |
| `--now TIME` | `generated_at`, an ISO-8601 time with an offset. Default: now, in UTC. The same inputs and `--now` give byte-for-byte the same output. |
| `--run ID` | `generator.run_id`. |
| `--steward-session ID` | `generator.steward_session`; must start with `local_` (otherwise exit 2). |
| `--out FILE` | Write the snapshot to `FILE`: a temporary file in the same folder, with the mode an ordinary write would give it, then renamed into place. An existing file is replaced. A path that is one of the inputs (even through a link or a name differing only in case) is refused. |
| `--archive-root PATH` | Write into the store at `<PATH>/claude/triage/` (no default: build writes to a store only when one is named). See below. An empty `--out` or `--archive-root` is a usage error, never a fallback. |

With neither `--out` nor `--archive-root`, the snapshot goes to stdout as
UTF-8, whatever the locale's encoding.
`--out` and `--archive-root` are mutually exclusive.

An `--archive-root` write needs the store and its `snapshots/` folder (it
does not run `init`). It holds the store lock through both steps, so its
steps don't interleave with another store write; where the platform has no
advisory lock it runs unlocked, like the other store commands.

1. It publishes `snapshots/<YYYYMMDDTHHMMSSZ>.json`, named from
   `generated_at` in UTC, from a temporary file with a hard link, which never
   replaces a file. If that name exists (a rerun with the same `--now`, or
   two builds in one second), build exits 2 and changes nothing.
2. **Newer wins.** It compares the existing `latest.json`'s `generated_at`
   with its own, both parsed as timezone-aware times, never as strings.
   - If `latest.json` is later, it is left alone and a `latest_newer`
     warning is printed; the timestamped file is kept and build exits 0.
   - Otherwise (equal instants included, or no `latest.json`), it writes
     `latest.json` from its own temporary file and renames it into place,
     so `latest.json` and the timestamped file are never one file.
   - A `latest.json` that cannot be read or parsed, or has no valid
     `generated_at`, is replaced with a `latest_unreadable` warning.

If step 2 fails, the file published in step 1 is removed and `latest.json`
is unchanged. This is best effort: a crash between the steps can leave the
timestamped file, and the lock may create `.steward.lock` in a store that
had none.

| Exit code | Meaning |
|---|---|
| `0` | A valid snapshot was written. Warnings may still be reported. |
| `1` | An input file or the assembled snapshot is invalid. Each input's `snapshot validate`-style report (or the assembled snapshot's, followed by the build warnings) goes to stderr, and nothing is written. |
| `2` | Usage error (including a bad `--now` or `--steward-session`, or an empty `--out` or `--archive-root`), an input that cannot be read or parsed, `--out` naming an input, a missing store or `snapshots/`, an existing timestamped snapshot, or a write failure. |

Everything except the snapshot goes to stderr: a `wrote:` line per file
written (`wrote: stdout` for stdout), `sessions: N (U unjudged)`, then one
`warning [code] location: message` line per warning. The warning codes are
listed in
[Build input errors and warnings](../schemas/steward-snapshot.md#build-input-errors-and-warnings).

## `threads validate`

```bash
lrh steward threads validate PATH [--format text|json]
```

Checks one `threads.yaml` thread map: thread ids, titles, parents, match keys
and pins. Exit codes, text output and JSON fields are the same as for
`snapshot validate`; `2` covers a file that is not valid YAML.

## `threads resolve`

```bash
lrh steward threads resolve THREADS FACTS [--format text|json]
```

Assigns each session in the session-facts file `FACTS` to one thread of the
thread map `THREADS`, by the precedence in
[Thread resolution](../schemas/steward-snapshot.md#thread-resolution). It
validates both files first (the thread map exactly as `threads validate`
does, the facts as in
[Session facts](../schemas/steward-snapshot.md#session-facts)), and resolves
nothing if either has an error. It reads only its two files and writes
nothing: it never edits `threads.yaml` or a snapshot.

| Exit code | Meaning |
|---|---|
| `0` | Resolved. Unsorted sessions are not an error. |
| `1` | `THREADS` or `FACTS` is invalid; the findings for both files are printed and nothing is resolved. |
| `2` | Usage error, or a file could not be read or parsed. The message goes to stderr and nothing goes to stdout. |

Text output (the default) is one line per session, then the counts and any
warnings (`warning [code] location: message`). Whitespace in a title,
including a newline, is shown as single spaces. For the test fixtures
`threads_valid.yaml` and `session_facts_valid.json`:

```text
local_00000000-0000-4000-8000-000000000001  Build the example parser: alpha-tools-cli (by pin)
local_00000000-0000-4000-8000-000000000002  Wire the CLI flags: alpha-tools-cli (by work_item)
local_00000000-0000-4000-8000-000000000003  Plan the tooling stream: alpha-tools (by workstream)
local_00000000-0000-4000-8000-000000000004  Review the bot's PR: alpha-tools (by pr_author)
local_00000000-0000-4000-8000-000000000005  Delete the stale branch: beta (by pin)
local_00000000-0000-4000-8000-000000000006  Fix a docs typo: alpha (by repo)
local_00000000-0000-4000-8000-000000000007  Triage incoming issues: beta (by sidebar_group)
local_00000000-0000-4000-8000-000000000008  Beta project follow-up: Unsorted; suggested: beta
local_00000000-0000-4000-8000-000000000009  Unrelated exploration: Unsorted
counts: pin 2, work_item 1, workstream 1, pr_author 1, repo 1, sidebar_group 1, unsorted 2
```

JSON fields when resolved:

| Field | Meaning |
|---|---|
| `threads`, `facts` | The two input paths, as given. |
| `valid` | `true`. |
| `sessions` | One `{session_id, title, thread, suggestions?}` per session, in input order. `thread` has the snapshot's `sessions[].thread` shape; `suggestions` is present only for Unsorted sessions. |
| `unsorted` | The Unsorted session ids. |
| `counts` | Sessions per `assigned_by` value, plus `unsorted`. |
| `warnings` | Findings from either file, plus `stale_pin` for a pin whose session is not in the facts. |

When either file is invalid, the JSON is `{threads, facts, valid: false,
inputs}`, where `inputs` holds each file's `snapshot validate`-style result
(`path`, `valid`, `errors`, `warnings`).

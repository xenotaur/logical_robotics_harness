# Steward Snapshot (schema v1) and `threads.yaml`

The steward snapshot is the JSON file the work dashboard is rendered from.
`threads.yaml` is the private thread map that sessions are assigned to. Both
live in the steward store (`<archive-root>/claude/triage/`), never in a
repository. The design is `PROP-LRH-WORK-DASHBOARD`, Decisions 1–4.

A snapshot is derived and recomputable; it is never a source of truth. The
hand-run steward can write one by hand, and `lrh steward snapshot build`
assembles one from the steward's input files (see
[Snapshot build](#snapshot-build)).

Check a file with:

```bash
lrh steward snapshot validate snapshots/latest.json
lrh steward threads validate threads.yaml
lrh steward threads resolve threads.yaml facts.json
```

See [`lrh steward`](../cli/steward.md#snapshot-validate) for options and exit
codes. The validators check the file only. They never look up sessions, pull
requests or work items anywhere else.

## Conventions

- **Required** fields must be present and not `null`. A required text field
  must also be non-empty. **Optional** fields may be absent or `null`.
- **Timestamps** are ISO-8601 date-times with seconds and an explicit offset:
  `2026-01-15T12:00:00Z` or `2026-01-15T07:00:00-05:00`. A date alone, or a
  time with no offset, is an error.
- **PR keys** are always `owner/repo#n`, such as
  `xenotaur/logical_robotics_harness#891`. A bare `#891` is an error: PR
  numbers repeat across repositories.
- **Session ids** are Claude desktop session ids and start with `local_`.
  Copy them from tool output; never type them from memory.
- **Thread ids** are lowercase slugs: letters, digits and single hyphens,
  such as `lrh-steward`.
- **Unknown fields are ignored** everywhere, so a reader of version 1 accepts
  optional fields added later.

## Snapshot top level

| Field | Required | Type | Meaning |
|---|---|---|---|
| `schema` | yes | string | Always `"lrh.steward.snapshot"`. |
| `schema_version` | yes | integer | Always `1` for this format. Any other value is an error. |
| `generated_at` | yes | timestamp | When the snapshot was written. |
| `generator` | yes | object | Who wrote it; see below. |
| `sources` | yes | list | What was read, and when; see below. May be empty. |
| `threads` | yes | list | The declared threads; see below. May be empty. |
| `user_actions` | yes | list | Steps the maintainer does outside any session; see below. May be empty. |
| `sessions` | yes | list | One entry per session; see below. May be empty. |
| `prs` | yes | object | PR facts keyed by `owner/repo#n`; see below. May be empty. |
| `ready_to_start` | yes | list | Work ready to start in a new session; see below. May be empty. |
| `inbox_items` | no | list | Open steward inbox rows that name no listed session; see below. |

### `generator`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `kind` | yes | string | `hand` (written by the hand-run steward) or `lrh-steward` (written by a command). |
| `tool_version` | no | string | Version of the command that wrote it. `null` for `hand`. |
| `run_id` | no | string | The steward run that wrote it. `null` until steward runs exist. |
| `steward_session` | no | session id | The session acting as steward. |

### `sources[]`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `name` | yes | string | What was read, such as `app.list_sessions`, `github` or `triage/inbox.md`. |
| `fetched_at` | yes | timestamp | When it was read. |

### `threads[]`

A copy of the threads from `threads.yaml` (see [below](#threadsyaml)), so the
snapshot can be rendered on its own.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes | thread id | Unique within the list. |
| `title` | yes | string | Display name. |
| `parent` | no | thread id | The parent thread. Absent or `null` for a workflow (a root thread). |

Match rules may be copied too; the snapshot validator ignores them.

### `user_actions[]`

Section 0 of the action batch: a step the maintainer takes outside any
session, such as approving a contributor's CI run.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes | string | Stable within the snapshot, such as `UA-1`. |
| `text` | yes | string | What to do. |
| `url` | no | string | Where to do it. |
| `unblocks` | no | list of session ids | Sessions waiting on this step. |
| `verified_at` | no | timestamp | When the step was last confirmed still needed. |

### `sessions[]`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `session_id` | yes | session id | Unique within the snapshot. |
| `title` | yes | string | The title exactly as in the sidebar. |
| `lifecycle` | yes | string | See [Lifecycle](#lifecycle). |
| `triage` | yes | string | Data quality: `untriaged`, `verified` or `stale`. Not a lifecycle state. |
| `thread` | yes | object | The session's thread assignment; see below. |
| `task_done` | no | boolean | The task is done even though the session still waits (a moot question, a closeout gate). Default `false`. |
| `app_state` | no | string | The app's own state (`needs_input`, `unread`, `idle`), shown raw. Never read as a lifecycle value. |
| `sidebar_group` | no | string | The sidebar group, if any. |
| `last_activity_at` | no | timestamp | The session's last activity. |
| `repo` | no | string | `owner/repo` resolved from the worktree and branch. |
| `branch` | no | string | The session's branch. |
| `ask` | waiting only | object | Required when `lifecycle` is `waiting_on_user`; see below. |
| `parked` | parked only | object | Required when `lifecycle` is `parked`; see below. |
| `done` | done only | object | Required when `lifecycle` is `done`; see below. |
| `close_log_row` | archived only | string | Required when `lifecycle` is `archived`: the session's row in the close log. |
| `next_step` | no | string | For `working` and `cleanup`: what happens next, or the loose ends. |
| `work_remains` | no | object | For `ready_to_archive`: `{verdict, checked_at}` from `/lrh-work-remains`. |
| `prs` | no | list of PR keys | The session's PRs. Each should have an entry in the top-level `prs`. |
| `work_items` | no | list of strings | Work item ids the session works on. |
| `inbox` | no | list of strings | Steward inbox ids, such as `INBOX-036`. |
| `hard_stops` | no | list of strings | Reasons the session must not be archived. |
| `review_flags` | no | list of strings | Things to check when the session wakes. |
| `verified` | no | object | `{at, by, method}`: when, by whom and how this entry was last checked. All three are required when `verified` is present. |

#### `thread`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes, may be `null` | thread id | The assigned thread. `null` means **Unsorted**. |
| `assigned_by` | yes, may be `null` | string | The rule that assigned it; see below. `null` exactly when `id` is `null`. |
| `candidates` | no | list of thread ids | For an Unsorted session, the threads that tied, for the maintainer to choose between when pinning. |

`assigned_by` names the assignment rule that decided (Decision 2):

| Value | Rule |
|---|---|
| `pin` | 1: a manual pin in `threads.yaml`. |
| `work_item` | 2: the session's work item, from its PR or branch. |
| `workstream` | 2: the session's workstream, from its PR or branch. |
| `pr_author` | 3: the session's PR author. |
| `repo` | 4: the repository resolved from worktree and branch; assigns only to that repository's root thread. |
| `sidebar_group` | 5: the session's sidebar group. |

Rule 6 (title keywords) only suggests a thread, so it has no value. An
Unsorted session has no thread, so it has none either.

#### `ask`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `kind` | yes | string | `outside_step`, `simple_yes`, `choose`, `real_decision` or `moot`. |
| `gate` | yes | string | `merge`, `closeout`, `plan_confirm`, `review_response`, `chain`, `question` or `offer`. |
| `question` | yes | string | A quote of the session's question, at most 300 characters. |
| `ready_reply` | for `simple_yes` and `choose` | string | The reply to paste. Required and non-empty for `simple_yes` and `choose`; optional for `outside_step`, `real_decision` and `moot`, which may have no ready text. |
| `locks` | no | list | `{pr, head_sha}` pairs the reply is pinned to. Each `pr` must be a key in the top-level `prs` with a known `head_sha`, and the reply text should state the same SHA. |
| `after_reply` | no | string | What the session does once it gets the reply. |
| `question_record` | no | string | Id of the [gate question record](gate-question-record.md) the session published for this question, such as `gq-20261222T205225Z-0123456789ab`. Only the id's form is checked, not whether the record still exists. |

#### `parked`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `waits_on` | yes | string | Who or what the session waits on. |
| `trigger` | yes | string | The event that wakes it. |
| `check` | no | string | How to check whether the trigger fired. |
| `since` | no | timestamp | When it was parked. |
| `fired` | no | boolean | Whether the trigger has fired. Must be `true` or `false`, not a string. |

#### `done`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `reason` | yes | string | `completed`, `abandoned`, `permanently_blocked` or `superseded`. |
| `evidence` | yes | string | What shows it: a merged PR, a closeout record, the superseding session. |

### `prs`

An object keyed by PR key (`owner/repo#n`). Each value records what was
observed:

| Field | Required | Type | Meaning |
|---|---|---|---|
| `state` | yes | string | GitHub's state, such as `OPEN` or `MERGED`. |
| `head_sha` | yes, may be `null` | string | The head commit when checked. `null` means it is not known, as for a PR seen only by the transcript scan; no `ask.locks` entry may name such a PR. |
| `checked_at` | yes | timestamp | When it was checked. |
| `ci` | no | object | The CI result as observed: `{passed, total}`, both required when `ci` is present. |
| `open_threads` | no | integer | Unresolved review threads. |
| `mergeable` | no | string | GitHub's merge state, such as `CLEAN`. |

### `ready_to_start[]`

| Field | Required | Type | Meaning |
|---|---|---|---|
| `task` | yes | string | The work to start. |
| `pointer` | no | string | Where it is defined, such as a work item id. |
| `why_ready` | no | string | Why it can start now. |
| `checked_at` | no | timestamp | When readiness was checked. |

### `inbox_items[]`

Unverified signals: the page shows them apart and never counts them as
waiting on the maintainer.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes | string | The inbox id, such as `INBOX-036`. |
| `destination` | no | string | The row's `Destination`. |
| `text` | no | string | The row's `Item and evidence`. |
| `where` | no | string | The row's `Where`, or its `Source` when `Where` is empty. |

## Lifecycle

`lifecycle` takes exactly the steward pilot's agreed values. Some need detail:

| Value | Meaning | Required detail |
|---|---|---|
| `working` | Active. | none (`next_step` recommended) |
| `waiting_on_user` | Waits on the maintainer. | `ask` |
| `parked` | Waits on someone or something else. | `parked.waits_on`, `parked.trigger` |
| `done` | The task is finished. | `done.reason`, `done.evidence` |
| `cleanup` | Loose ends remain. | none (`next_step` recommended) |
| `ready_to_archive` | Checked and ready to archive. | none (`work_remains` recommended) |
| `archived` | Archived and logged. | `close_log_row` |

`task_done` and `triage` sit beside `lifecycle`; they are not states.

## Action-batch mapping

The pilot's action batch maps onto the snapshot like this:

| Section | Maps to |
|---|---|
| 0. Do outside any session first | a top-level `user_actions[]` entry, with `unblocks` listing the sessions |
| A. Close out: task done, question moot | `waiting_on_user`, `ask.kind: moot`, `task_done: true` |
| B. Unlanded closeouts to redo | `waiting_on_user`, `ask.gate: closeout`, `task_done: true` |
| C. Land a PR | `waiting_on_user`, `ask.kind: simple_yes`, `ask.gate: merge` |
| D. One reply to resume work | `waiting_on_user`, `ask.kind: simple_yes` or `choose` |
| E. Real decisions | `waiting_on_user`, `ask.kind: real_decision` |
| F. Parked | `lifecycle: parked` |

## Content limits

- `question` is a quote of at most 300 characters, with no code or diffs.
  Nothing else from transcripts is stored.
- Dashboard aggregates, such as status counts per thread or the number of
  sessions waiting on the maintainer, are not stored. Readers derive them
  from `sessions`.
- Observed per-PR facts, such as the `ci` result, are stored as reported.

## Files

- `snapshots/<UTC-timestamp>.json`, plus `snapshots/latest.json`, in the
  steward store. `lrh steward init` creates `snapshots/`, and
  `lrh steward snapshot build --archive-root` writes both.
- The work dashboard page is rendered from a snapshot by
  [`lrh steward snapshot render`](../cli/steward.md#snapshot-render); it is
  derived output, not part of the store's contract.

## Evolution

- Readers ignore unknown fields.
- Adding an optional field does not change `schema_version`.
- Adding a value to a fixed vocabulary (`lifecycle`, `triage`, `ask.kind`,
  `ask.gate`, `done.reason`, `generator.kind`, `assigned_by`), or renaming or
  removing a field, increments `schema_version`. A validator for one version
  rejects the next instead of misreading it.

## `threads.yaml`

The thread map is one tree, curated by the maintainer. A workflow is a thread
with no `parent`; nesting is by explicit `parent`, recommended at most three
deep. The steward edits the file only with the maintainer's yes.

```yaml
threads:
  - id: alpha
    title: Alpha project
    match:
      repos: [example-org/alpha]
  - id: alpha-tools
    title: Alpha tooling
    parent: alpha
    match:
      workstreams: [WS-EXAMPLE-TOOLS]
pins:
  local_00000000-0000-4000-8000-000000000005: alpha-tools
```

| Field | Required | Type | Meaning |
|---|---|---|---|
| `threads` | yes | list | The declared threads. |
| `threads[].id` | yes | thread id | Unique; stable once used. |
| `threads[].title` | yes | string | Display name. |
| `threads[].parent` | no | thread id | The parent thread; absent for a workflow. |
| `threads[].match` | no | object | Matching rules; see below. |
| `pins` | no | object | Manual pins: session id → thread id. A pin always wins (rule 1). |

`match` keys, each a list of strings:

| Key | Matches |
|---|---|
| `repos` | `owner/repo` of the session's worktree and branch. |
| `workstreams` | `WS-*` ids. |
| `work_items` | `WI-*` ids. |
| `pr_authors` | PR author logins. |
| `sidebar_groups` | Sidebar group names. |

## Session facts

`lrh steward threads resolve` reads the facts it needs about each session
from a JSON file. The steward gathers them from the app's session list and
`lrh steward evidence`; the resolver never looks anything up itself.

```json
{
  "sessions": [
    {
      "session_id": "local_00000000-0000-4000-8000-000000000002",
      "title": "Wire the CLI flags",
      "repo": "example-org/alpha",
      "branch": "feat/cli-flags",
      "work_items": ["WI-EXAMPLE-CLI"],
      "workstreams": ["WS-EXAMPLE-TOOLS"]
    }
  ]
}
```

| Field | Required | Type | Meaning |
|---|---|---|---|
| `sessions` | yes | list | One entry per session to resolve. |
| `sessions[].session_id` | yes | session id | Unique `local_` id. |
| `sessions[].title` | yes | string | The exact sidebar title; also used for suggestions. |
| `sessions[].repo` | no | string | `owner/repo` of the session's worktree and branch. |
| `sessions[].branch` | no | string | The branch; recorded only, no rule reads it. |
| `sessions[].sidebar_group` | no | string | The sidebar group name. |
| `sessions[].work_items` | no | list of strings | `WI-*` ids from the session's PR or branch. |
| `sessions[].workstreams` | no | list of strings | `WS-*` ids from the session's PR or branch. |
| `sessions[].pr_authors` | no | list of strings | Logins of the session's PR authors. |

Unknown fields are ignored, so the `sessions` of a snapshot can usually be
passed as facts. The facts check is stricter, though: `repo`, `branch` and
`sidebar_group` must be strings, and `work_items` a list of strings, even
where `lrh steward snapshot validate` accepts other types.

## Thread resolution

Each session gets one primary thread by Decision 2's precedence. The rules are
tried in order, and the **first rule that yields any candidate decides**:

| Rule | `assigned_by` | Candidates | Comparison |
|---|---|---|---|
| 1 | `pin` | `pins[session_id]` | exact |
| 2 | `work_item` | threads whose `match.work_items` lists one of the session's `work_items` | exact |
| 2 | `workstream` | threads whose `match.workstreams` lists one of its `workstreams` (tried after work items, which are more specific) | exact |
| 3 | `pr_author` | threads whose `match.pr_authors` lists one of its `pr_authors` | case-insensitive |
| 4 | `repo` | threads whose `match.repos` lists its `repo`, each replaced by its **root** thread | case-insensitive |
| 5 | `sidebar_group` | threads whose `match.sidebar_groups` lists its `sidebar_group` | exact |

- **One candidate** assigns the session: `thread` is `{id, assigned_by,
  candidates: []}`.
- **More than one** is a tie. The session is **Unsorted**: `{id: null,
  assigned_by: null, candidates: [...]}`, listed in the thread map's
  declared order. Later rules are
  not tried, so a tie is never broken by a weaker rule; pinning breaks it.
- **No candidate at any rule** is Unsorted with `candidates: []`.
- **Rule 4 assigns only roots.** A repository listed on a child thread maps
  to that child's root, so a repository alone never places a session below
  its workflow. Two matching threads under one root are one candidate.
- **Rule 6, suggestions:** for Unsorted sessions only, the threads whose
  `title` or `id` appears in the session title as whole words. Case is
  ignored the same way as in rules 3 and 4, and spaces and hyphens count as
  the same separator, so `alpha-tools` matches "Alpha Tools" and
  "alpha-tools". Suggestions never assign.

The resolved `thread` object has exactly the snapshot's `sessions[].thread`
shape, so it can be copied into a snapshot as is.

## Snapshot build

`lrh steward snapshot build` writes a snapshot from the files the steward
already has. See [`lrh steward`](../cli/steward.md#snapshot-build) for the
options, writes and exit codes. Build reads only the files it is given: it
makes no network, git or `gh` calls, so it never runs `evidence` or `scan`
itself.

Facts and judgments are kept apart. Facts come only from the session list,
evidence, scan and inbox. Every judgment (`lifecycle`, `triage`, `ask`,
`parked`, `done`, `close_log_row`, `next_step`, `task_done`, `work_remains`,
`verified`, `user_actions` and `ready_to_start`) comes only from the
judgments file. Build never turns a hard stop or a merged PR into a
lifecycle.

### Session list

The session-list dump the steward skill writes from the app's session list.
Each entry is a superset of a [session-facts](#session-facts) entry; unknown
fields are ignored.

```json
{
  "fetched_at": "2026-12-12T23:50:00Z",
  "sessions": [
    {
      "session_id": "local_00000000-0000-4000-8000-000000000001",
      "title": "Build the CLI parser",
      "folder": "/work/alpha/.claude/worktrees/cli-parser",
      "branch": "feat/cli-parser",
      "repo": "example-org/alpha",
      "app_state": "needs_input",
      "sidebar_group": "Alpha work",
      "last_activity_at": "2026-12-12T23:40:00Z",
      "work_items": ["WI-EXAMPLE-CLI"]
    }
  ]
}
```

| Field | Required | Type | Meaning |
|---|---|---|---|
| `fetched_at` | yes | timestamp | When the list was read; becomes `app.list_sessions`'s `fetched_at`. |
| `sessions` | yes | list | One entry per session, checked by the session-facts rules. |
| `sessions[].folder` | no | string | The worktree folder; not copied into the snapshot. |
| `sessions[].app_state` | no | string | The app's own state, copied raw. |
| `sessions[].last_activity_at` | no | timestamp | The session's last activity. |
| other fields | | | As in [Session facts](#session-facts). |

### Judgments

The steward writes one judgment per session it has judged:

```json
{
  "sessions": {
    "local_00000000-0000-4000-8000-000000000001": {
      "lifecycle": "waiting_on_user",
      "triage": "verified",
      "ask": {"kind": "simple_yes", "gate": "merge", "question": "Merge it?", "ready_reply": "Yes, merge it."}
    }
  },
  "user_actions": [],
  "ready_to_start": []
}
```

| Field | Required | Type | Meaning |
|---|---|---|---|
| `sessions` | no | object | Judgments keyed by session id. Every key must be in the session list. |
| `sessions[id].lifecycle` | yes | string | See [Lifecycle](#lifecycle). |
| `sessions[id].triage` | no | string | Default `untriaged`. |
| `sessions[id].ask`, `parked`, `done`, `work_remains`, `verified` | no | object | Copied as is; shapes as in [`sessions[]`](#sessions). |
| `sessions[id].close_log_row`, `next_step` | no | string | Copied as is. |
| `sessions[id].task_done` | no | boolean | Copied as is. |
| `user_actions`, `ready_to_start` | no | list | Copied as is; `[]` when absent. |

A session with no judgment is written as `lifecycle: working` with
`triage: untriaged`. The dashboard keys on `untriaged`, so it is never read
as a verified "working"; the build report gives the unjudged count.

### Mapping

| Snapshot field | Source |
|---|---|
| `schema`, `schema_version` | Always `lrh.steward.snapshot`, `1`. |
| `generated_at` | `--now`, or the build time (UTC, whole seconds). |
| `generator` | `{kind: lrh-steward, tool_version, run_id: --run, steward_session: --steward-session}`. |
| `sources[]` | One per input read, in this order: `app.list_sessions` (the list's own `fetched_at`), then `lrh.steward.evidence`, `lrh.steward.scan`, `triage/inbox.md`, `judgments` and `threads.yaml`, which carry no timestamp of their own and get `generated_at`. That overstates their freshness, so the digest should run evidence, scan and build together. |
| `threads[]` | `id`, `title` and `parent` of each thread in `threads.yaml`; match rules are not copied. |
| `sessions[].session_id`, `title`, `app_state`, `sidebar_group`, `last_activity_at`, `repo`, `branch` | The session list. |
| `sessions[].repo` | Otherwise evidence `repository.name`. |
| `sessions[].last_activity_at` | Otherwise scan `last_activity_at`. |
| `sessions[].work_items` | The list's `work_items`, then the work item ids from evidence's matched execution-record paths (`project/executions/<WI-id>/...`; `AD_HOC` and other buckets are ignored), without duplicates. |
| `sessions[].prs`, top-level `prs`, from evidence | An evidence `pr` with `status: matched`. The key is `owner/repo#n` from its `url`; the entry is `{state, head_sha: head_oid, checked_at: generated_at}`. Sessions that saw one PR differently drop it (`pr_conflict`). |
| `sessions[].prs`, top-level `prs`, from the scan | Each `prs_acted_on` entry with a GitHub PR `url` and a known `state`, only when the scan's `status` is `ok`. The entry is `{state, head_sha: null, checked_at: generated_at}`. A PR that evidence already added keeps its evidence entry, and one dropped for conflicting evidence stays dropped. |
| `sessions[].hard_stops`, `review_flags` | Scan findings as `"<code>: <detail>"` (or `<code>` alone when there is no detail), only when the scan's `status` is `ok`. |
| `sessions[].inbox` | IDs of open inbox rows whose `Source` or `Where` names the session. Only the ID is stored. |
| `inbox_items[]` | The open inbox rows that name no listed session. Written, possibly empty, whenever `--inbox` is given. |
| `sessions[].thread` | [Thread resolution](#thread-resolution) on facts from the list and evidence (the merged `work_items` and `repo`). |
| `sessions[].lifecycle`, `triage` and the judgment fields | The judgments file; defaults above. |
| `user_actions`, `ready_to_start` | The judgments file, or `[]`. |
| top-level `prs` | `{}` when no session has a PR from either source. |

The inbox is read as `lrh steward inbox add` reads it: the first table
whose first column is `ID`, columns matched by case-insensitive header
prefix (so "Item and evidence" is `item`). A row is open when its `Status`
is `open`, ignoring case and outer spaces.

### Build input errors and warnings

Input errors stop the build (exit 1, nothing written). The session list is
checked by the [session-facts](#session-facts-errors-and-resolve-warnings)
rules and `threads.yaml` by its own; these are added:

| Code | Kind | Rule |
|---|---|---|
| `missing_field` | error | The session list has no `fetched_at`, a judgment has no `lifecycle`, or an evidence or scan entry has no `session_id`. |
| `timestamp` | error | The session list's `fetched_at` is not a timestamp. |
| `wrong_type` | error | A session's `folder` or `app_state`, or a judgment field, has the wrong type; the judgments file is not an object (`null` included); an evidence or scan entry is not an object. |
| `vocabulary` | error | A judgment's `lifecycle` or `triage` is outside its vocabulary. |
| `unknown_session` | error | A judgment names a session that is not in the session list. |
| `not_a_list` | error | An evidence or scan file is not a JSON list (for example the single object these commands print without `--input`, or `null`). |
| `duplicate_session` | error | An evidence or scan file has two entries for one session. |
| `unlisted_session` | warning | An evidence or scan entry names a session not in the list; it is ignored. |
| `missing_evidence`, `missing_scan` | warning | A listed session has no evidence or scan entry. |
| `evidence_status`, `scan_status` | warning | The entry's `folder_status` or `status` is not `ok`. |
| `pr_url` | warning | A matched or scanned PR's `url` is not a GitHub pull-request URL; no `prs` entry. |
| `pr_incomplete` | warning | A matched PR has no `state` or `head_oid`; no `prs` entry. |
| `pr_conflict` | warning | Two sessions' evidence saw one PR with different `state` or `head_oid`. Neither is kept: the PR gets no `prs` entry and is left out of every session's `prs`. A judgment's `ask.locks` naming that PR then fails as `unknown_lock_pr` (exit 1), so a merge ask is never pinned to a head that may be stale. Two scans that saw a PR only they know in different states drop it the same way. |
| `scan_pr_no_state` | warning | A scan `prs_acted_on` entry has a `state` of `null` (the lookup failed) or `NOT_FOUND`; the entry is skipped. |
| `inbox_no_table` | warning | The inbox has no table whose first column is `ID`. |
| `inbox_no_status` | warning | The inbox table has no `Status` column, so no row is read as open. |
| `inbox_no_id` | warning | An open inbox row has an empty `ID` cell. |
| `inbox_unplaced` | warning | An open inbox row names no listed session; it goes to `inbox_items`. |
| `stale_pin` | warning | `threads.yaml` pins a session that is not in the list. |
| `latest_newer`, `latest_unreadable` | warning | From an `--archive-root` write; see [`lrh steward`](../cli/steward.md#snapshot-build). |

Then the assembled snapshot is checked by the [snapshot rules](#snapshot-errors);
an error there also exits 1 and writes nothing.

## Validation rules

Each finding has a stable `code`.

### Snapshot errors

| Code | Rule |
|---|---|
| `schema` | `schema` is not `lrh.steward.snapshot`. |
| `schema_version` | `schema_version` is not `1`. |
| `missing_field` | A required field is missing or `null`, or a required text field is empty or not text. |
| `wrong_type` | A field that must be an object, a list or a boolean has another type, such as a list where an object belongs. This covers every documented object, list and boolean field when it is present and not `null`; other scalar types are not checked. |
| `vocabulary` | A value is outside its vocabulary: `lifecycle`, `triage`, `ask.kind`, `ask.gate`, `done.reason`, `generator.kind` or `assigned_by`. |
| `lifecycle_detail` | A lifecycle lacks its required detail (see [Lifecycle](#lifecycle)). A `parked`, `done` or `work_remains` object is checked whenever it is present, even when the lifecycle no longer needs it. |
| `ready_reply` | A `simple_yes` or `choose` ask has no non-empty `ready_reply`. |
| `assignment` | `thread.id` and `thread.assigned_by` are not both set or both `null`. |
| `unknown_thread` | `thread.id` or a `thread.candidates` entry names no declared thread. |
| `thread_id` | A thread id is not a lowercase slug. |
| `duplicate_thread` | Two threads share an id. |
| `unknown_parent` | A thread's `parent` is not a declared thread. |
| `parent_cycle` | Thread parents form a cycle. |
| `pr_key` | A PR key is not of the form `owner/repo#n`. |
| `unknown_lock_pr` | An `ask.locks[].pr` has no entry in `prs`. |
| `lock_pr_no_head` | An `ask.locks[].pr` has a `prs` entry whose `head_sha` is `null`. |
| `timestamp` | A timestamp is not an ISO-8601 date-time with a `Z` or `±HH:MM` offset. |
| `session_id` | A session id (`session_id`, `generator.steward_session` or a `user_actions[].unblocks` entry) does not start with `local_`. |
| `duplicate_session` | A session id appears twice. |
| `question_length` | `ask.question` is longer than 300 characters. |
| `question_record` | `ask.question_record` is not a gate question record id. |

### Snapshot warnings

| Code | Rule |
|---|---|
| `missing_pr` | A session's `prs` entry has no entry in the top-level `prs`. |
| `stale_verification` | `verified.at` is more than 24 hours before `generated_at`. |
| `deep_nesting` | A thread is nested more than three deep. |

### `threads.yaml` errors and warnings

| Code | Kind | Rule |
|---|---|---|
| `duplicate_thread` | error | Two threads share an id. |
| `missing_field` | error | `threads`, or a thread's `id` or `title`, is missing. |
| `thread_id` | error | A thread id is not a lowercase slug. |
| `unknown_parent` | error | A `parent` is not a declared thread. |
| `parent_cycle` | error | Parents form a cycle. |
| `match_key` | error | A `match` key is not one of `repos`, `workstreams`, `work_items`, `pr_authors`, `sidebar_groups`. |
| `wrong_type` | error | The file is not a mapping, `threads` is not a list, or a `match` value is not a list of strings. |
| `unknown_pin_thread` | error | A pin names no declared thread. |
| `pin_session_id` | error | A pin's key does not start with `local_`. |
| `deep_nesting` | warning | A thread is nested more than three deep. |

### Session-facts errors and resolve warnings

| Code | Kind | Rule |
|---|---|---|
| `facts_not_object` | error | The facts file is not a JSON object. |
| `missing_field` | error | `sessions`, or a session's `session_id` or non-empty `title`, is missing. |
| `wrong_type` | error | `sessions` is not a list, an entry is not an object, a text field is not a string, or a list field is not a list of strings. |
| `session_id` | error | A `session_id` does not start with `local_`. |
| `duplicate_session` | error | Two entries share a `session_id`. |
| `stale_pin` | warning | `threads.yaml` pins a session that is not in the facts (`threads resolve` only). |

Freshness and a missing PR entry are warnings because the hand-run steward
must be able to write snapshots in Phase 1. A thread or lock that names
nothing is an error, because the dashboard cannot place the session or show
the lock.

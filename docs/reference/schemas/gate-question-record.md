# Gate Question Record

A gate question record holds one question an LRH gate asked, together with the
full plan the gate showed. It exists so that a signed answer can be tied to
exactly that plan (`PROP-LRH-SIGNED-GATE-ANSWERS`, Decision 1).

A record carries no authority. Any process running as the user can write one,
so nothing may be executed because a record exists. No gate accepts signed
answers yet, and no gate publishes records yet; the live question is always
asked.

[`lrh approval publish`](../cli/approval.md#publish) writes records and
[`lrh approval list`](../cli/approval.md#list) shows the pending ones.

## Location

`~/.local/state/lrh/gates/<id>.json`, or `$XDG_STATE_HOME/lrh/gates/<id>.json`
when that variable is set. The directory is per user, not per checkout, so one
tool can see the questions of every worktree. A missing directory is created
with mode `0700`; records are written atomically with mode `0600`. Other files
may sit in the directory; readers ignore every name that is not a record id
plus `.json`.

## Record

UTF-8 JSON. Every field is required, and an unknown field makes the record
invalid: a field a reader does not know is one it cannot show.

| Field | Type | Meaning |
|---|---|---|
| `schema` | string | `lrh.gate.question-record`. |
| `schema_version` | integer | `1`. |
| `id` | string | `gq-<created_at as YYYYMMDDTHHMMSSZ>-<first 12 characters of nonce>`; also the file name. |
| `repository` | string | `owner/repo`. |
| `pr` | integer | Pull request number. |
| `head_sha` | string | Full lowercase commit id the plan is locked to. |
| `gate` | string | `lrh-land-step-6`, the only gate in version 1. |
| `session_id` | string | The asking session. Letters, digits and `_.:-`. |
| `question` | string | The question as asked. |
| `plan` | object | The full presented plan; see [Plan](#plan). |
| `plan_hash` | string | `sha256:<hex>` over the plan's [canonical form](#canonical-form-and-plan-hash). |
| `valid_replies` | list of strings | The replies the gate declares for this plan; see [Valid replies](#valid-replies). |
| `nonce` | string | 32 lowercase hex characters, random per record. |
| `created_at` | string | UTC time, `YYYY-MM-DDTHH:MM:SSZ`. |
| `expires_at` | string | Same form. 2 hours after `created_at` by default, at most 24. |

Text fields may contain newlines and tabs, but no character a reader could miss:

- other control characters, surrogates, and Unicode line or paragraph separators;
- format characters, such as zero-width and direction-changing ones, so an
  emoji joined with U+200D is refused;
- private-use characters, and characters the running Python's Unicode data does
  not assign, which can include very new emoji;
- blank and placeholder characters, such as Hangul fillers, the blank braille
  pattern and U+FFFC;
- variation selectors, except U+FE0F directly after a symbol (category So) or
  another character that has an emoji form, as in "⚠️" and "1️⃣".

Letters that merely look alike are not detected.

## Plan

For `/lrh-land` Step 6 the plan is everything that step presents. Every field
is required; a list with nothing to report is empty. Unknown fields are
refused.

| Field | Type | Meaning |
|---|---|---|
| `text` | string | The summary exactly as the session presented it, Markdown included. |
| `merge_command` | string | `lrh vcs merge https://github.com/<repository>/pull/<pr> --merge\|--squash\|--rebase --match-head-commit <head_sha>`, matching the record's own fields. |
| `deferred_threads` | list of strings | Review threads left open by a "defer" answer. |
| `execution_records` | list of objects | `execution_id`, `action` (`land` or `create`) and `session_transcript`, for every record the closeout touches. A record still to be created has no id yet: use `create` and, as `execution_id`, the wording the summary uses for it. |
| `work_items` | list of objects | `id` and `resolution` for each work item to resolve. |
| `blocked_updates` | list of objects | `id` and the full `blocked_reason` to write, or `null` to clear it. |
| `workstreams` | list of objects | `id` and the full `exit_criteria` list (not empty) for each workstream offered for closeout. |
| `proposals` | list of strings | Proposals to adopt. Refused when `workstreams` is empty, because Step 6 adopts a proposal only together with a workstream closeout. |
| `commands` | list of strings | Commands the closeout runs, such as `lrh sessions closeout-sync ...`. |

Every value in the other fields must appear in `text`, or the record is
refused. Two are not checked and must be described there: `action`, and a
`blocked_reason` of `null`. If a value is refused although a reader can see it,
the gate is asked live.

- **Commands** (`merge_command` and `commands`) must appear exactly, as a whole
  line or as a whole code span. Only indentation, `>` quote markers and, in a
  table row, `\|` escapes are ignored. A line that continues one ending in `\`
  does not count. Shell syntax is not read otherwise, so a line that follows one
  ending in `&&` does.
- **Other values** must have a space, table bar or line end on both sides, with
  only quotes, brackets, `*`, backticks or closing punctuation in between. So
  `WI-A` is not shown by `WI-A.2`, `2:WI-A` or `WI-A,WI-B`. Line wrapping within
  a paragraph, `>` quote markers and `\|` escapes are ignored. A value may be
  wrapped as a whole in `_` or `__`, end a path, be the text of a link, or name a
  Markdown file (`work_items/WI-A.md`). Other Markdown escapes and `<br>` inside
  or next to a value make it fail.

This is a consistency check, not proof that a reader noticed the value: a value
inside an HTML comment passes. The reverse is not checked either: a closeout
described in `text` but missing from the lists is the publishing session's
error.

## Canonical form and plan hash

The canonical form of a plan is JSON encoded as ASCII bytes, with:

- object keys sorted by code point;
- no whitespace outside strings;
- list order kept;
- every non-ASCII character written as a lowercase `\uXXXX` escape (a surrogate
  pair above U+FFFF), with no Unicode normalization;
- no floating-point numbers, which are refused.

This is Python's `json.dumps(plan, sort_keys=True, separators=(",", ":"),
ensure_ascii=True)`. `plan_hash` is `sha256:` plus the SHA-256 of those bytes
in lowercase hex. The stored file may use any layout or key order; only the
canonical form is hashed.

## Valid replies

`lrh approval publish` fills these in from the gate and the plan; the caller
does not choose them. They are the replies `/lrh-land` Step 6 declares on its
"Valid replies" line.

| Plan | Replies |
|---|---|
| `workstreams` is empty | "Merge it" · "I'll merge" · "Not now" |
| `workstreams` is not empty | "Merge, criteria met" · "Merge only" · "I'll merge" · "Not now" |

"Merge only" merges and runs the rest of the closeout without accepting the
exit criteria: it never closes the workstream or adopts a proposal.

An explicit `n` to the exit-criteria question is not one of the replies. Step 6
answers it by changing the plan and showing the summary again, so the record no
longer matches. The session withdraws the record by deleting its file, then
either asks live or publishes a new record for the revised plan.

Step 6's separate "Update the stored default to match?" question is never
answered by a record's replies. It is asked live.

## When no record is published

No record is published while the gate still needs an input that no fixed reply
can supply, such as a work item's `resolution` text nobody has stated. The gate
stays live-only for that run. `lrh approval publish` refuses, with exit code 1,
when:

- a `work_items` entry has a `null` or empty `resolution`; or
- the request's `unsettled` list names anything. The session must list every
  other open input there; an empty list is its statement that there are none.

## Publish request

The input to `lrh approval publish` is a JSON object with exactly these fields:
`repository`, `pr`, `head_sha`, `gate`, `session_id`, `question` and `plan`, as
in the record, plus `unsettled`, a list of strings. The command supplies the
rest.

## Evolution

Adding, removing or renaming a field, or adding a gate, increments
`schema_version`. A reader for one version rejects the others.

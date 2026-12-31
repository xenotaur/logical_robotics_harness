# `lrh hooks`

`lrh hooks` holds opt-in commands for Claude Code hooks. Each reads a hook
payload as JSON on stdin and prints a hook decision as JSON on stdout, or
nothing when it makes no decision. To install one, see
[Block closing questions that offer an unready work item](../../how-to/block-unready-closing-questions.md).

## Subcommands

```bash
lrh hooks closing-question < payload.json
```

| Subcommand | Behavior |
|---|---|
| `closing-question` | `PreToolUse` hook for `mcp__ccd_turn__wrap_up`: deny a closing question that offers `/lrh-execute` or `/lrh-implement` for a work item that `/lrh-execute` Step 1 would stop on. |

## `closing-question`

It takes no options. In order, it:

1. Parses stdin as JSON. Input that is not JSON, or a `tool_name` other than
   `mcp__ccd_turn__wrap_up`, gets no decision.
2. Finds the offered work items: in `tool_input.ask` and each
   `tool_input.actions[].label`, a `WI-*` ID directly after `/lrh-execute`,
   `/lrh-implement`, `/lrh:lrh-execute` or `/lrh:lrh-implement`, separated only
   by spaces or backticks. Other IDs in the text are then ignored. If a command
   is present but no `WI-*` or `WS-*` ID directly follows any command, every
   `WI-*` ID in those texts is a fallback offer (`<WI-ID>` placeholders are not
   IDs). With no offered ID it makes no decision and does not fetch.
3. Finds the LRH project: the nearest directory at or above the payload's `cwd`
   (or the process's working directory) that contains `project/work_items/`.
   With none, it makes no decision.
4. Runs `git fetch --quiet --no-tags --no-write-fetch-head origin
   +refs/heads/main:refs/remotes/origin/main` once, with a 20-second timeout and
   no prompts, then reads every work item from that one `origin/main` commit.
5. Checks each offered ID in order, skipping a fallback offer that is
   `status: resolved`, and denies on the first failure:
   - the file `project/work_items/<bucket>/<WI-ID>.md` exists in exactly one
     bucket, its frontmatter parses, and it has `status: proposed`;
   - `blocked` parses as the YAML boolean false (`false`, `no`, `off`, in any
     of YAML's spellings). A missing field, `null`, a quoted string or any other
     value denies;
   - `depends_on` is absent or a list, and every entry is found in exactly one
     bucket with `status: resolved`.

A failed fetch, an `origin/main` that cannot be resolved, or a work item that
cannot be read denies too, with a reason that says so.

### Output

A deny prints one line:

```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}
```

The reason names the offered command and why it would stop: it quotes
`blocked_reason` word for word, says that none is recorded, or names the failed
rule or dependency. It tells Claude to ask about that instead and to put any
"After that (not actionable yet)" line with the command in its closing message
text, never in `ask` or a button label. For a fallback offer it instead asks
Claude to remove the bare command or the ID from the box.

No decision prints nothing. The exit code is always `0`.

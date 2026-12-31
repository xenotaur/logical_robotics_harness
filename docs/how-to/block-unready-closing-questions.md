# Block closing questions that offer an unready work item

## Purpose

In the Claude desktop app a session ends its turn with a next-step box: a
question and up to two buttons, set by the `mcp__ccd_turn__wrap_up` tool. One
click on a button starts the work it names. LRH skills tell Claude not to offer
`/lrh-execute <WI>` there while that work item is blocked or waiting on
something, but that rule is advisory. This guide installs an opt-in
`PreToolUse` hook that enforces it: `lrh hooks closing-question` denies the
`wrap_up` call, and Claude retries with a question about what the work item is
waiting on.

The hook is not installed by default. The repository's checked-in
`.claude/settings.json` does not include it, because checked-in settings affect
every contributor. Design: D5 in
[`open_prerequisite_closing_questions.md`](../../project/design/open_prerequisite_closing_questions.md).

## What it checks

The hook acts only on `mcp__ccd_turn__wrap_up`. It looks in the question
(`ask`) and each button label for `/lrh-execute`, `/lrh-implement`,
`/lrh:lrh-execute` or `/lrh:lrh-implement`. A `WI-*` ID directly after a
command is an offer. In "Run /lrh-execute WI-A instead of WI-B?" only `WI-A`
is checked.

If there is a command but no `WI-*` or `WS-*` ID directly follows any command,
as in "Implement WI-A now with /lrh-execute?" or with a bare `/lrh-execute`
button, every `WI-*` ID in the box is checked, except items already `resolved`
on `origin/main`. The deny reason then asks Claude to remove the command or the
ID from the box.

If at least one ID is offered, it runs `git fetch origin main` once and checks
each ID against that `origin/main` commit with `/lrh-execute` Step 1's rules.
It denies the call for the first ID where any of these fails:

- the work item is on `origin/main` with `status: proposed`;
- its `blocked` field is a bare YAML false (`blocked: false`); a missing field,
  a quoted `"false"` or any other value denies;
- every `depends_on` entry is on `origin/main`, in any status bucket, with
  `status: resolved`.

The reason Claude gets quotes the work item's `blocked_reason` word for word,
or says that none is recorded, or names the failed rule or dependency. It
tells Claude to ask about that instead and to keep any
"After that (not actionable yet): /lrh-execute WI-X" line in its closing
message, not in the box, where the hook would deny it again.

It also denies when the fetch fails or the work item cannot be read. When no ID
is offered, or the session's folder is not in an LRH project (no
`project/work_items/` at or above it), it makes no decision and does not fetch.
State is read on every call, so once a decision is settled and that change is
on `origin/main`, the offer is allowed.

## Prerequisites

- LRH installed, and the full path of the `lrh` you want the hook to run.
  Find it with:

  ```bash
  command -v lrh
  ```

  Use that absolute path in the snippet below. The desktop app may not start
  hooks with your shell's `PATH`, and a different `lrh` (for example an editable
  install of another checkout) would run that checkout's version of the check.
- A repository with an `origin` remote that has a `main` branch.

## Install the hook for one repository

Add this to `.claude/settings.local.json` in the repository (create the file
if it doesn't exist). Replace `/path/to/lrh` with the path from
`command -v lrh`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "mcp__ccd_turn__wrap_up",
        "hooks": [
          {
            "type": "command",
            "command": "/path/to/lrh hooks closing-question",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

`.claude/settings.local.json` is for your own settings and should not be
committed. Check that git ignores it:

```bash
git check-ignore -v .claude/settings.local.json
```

To use the hook in every repository instead, put the same `hooks` block in
`~/.claude/settings.json`. Outside an LRH project it makes no decision.

Start a new session for the change to take effect.

## Check that it works

Pipe a sample payload through the command from the repository root. Use a
work item that is blocked on `origin/main`, or an ID that does not exist:

```bash
printf '%s' '{"tool_name":"mcp__ccd_turn__wrap_up","tool_input":{"ask":"Run /lrh-execute WI-DOES-NOT-EXIST?"}}' | /path/to/lrh hooks closing-question
```

It prints a JSON object with `"permissionDecision": "deny"` and the reason. For
a ready work item, or a question that offers none, it prints nothing.

## What you see when it denies

The denied `wrap_up` call never reaches the app, so that question box is not
shown. Claude gets the reason as a tool error, then calls `wrap_up` again with
a question built from it, usually about the open decision the reason quotes. Its
closing message names the item and lists the command as "After that (not
actionable yet)".

## Limits

- Claude only, and only the desktop app's closing box. `AskUserQuestion` cards
  and questions in plain message text are not checked.
- When one ID directly follows a command, other IDs in the box are not
  checked. A box with no command ("Implement WI-X now?") is not checked, and
  neither are workstream targets (`/lrh-execute WS-X`).
- An item that is only mentioned, in a box with a bare command, is checked and
  can be denied although it was not being offered. Claude then rewords.
- It sees only what is recorded on `origin/main`. A decision that lives only in
  chat, or a blocker cleared on a branch that has not merged, is invisible to it.
- Each `wrap_up` that offers a work item fetches `origin/main`, which usually
  takes about a second. Offline, every such offer is denied, and the reason says
  the fetch failed.
- If the hook fails to run (for example the `lrh` path is wrong) or passes its
  `timeout`, Claude Code lets the call through, so the box is shown unchecked.
  Without a `timeout`, Claude Code waits up to its default of 600 seconds. To
  block the call instead, add `"onFailure": "block"` to the hook entry; then a
  broken install (such as a wrong `lrh` path) denies every closing box, with or
  without an offer, until it is fixed.

## Remove the hook

Delete the `PreToolUse` entry from the settings file and start a new session.

## Reference

- [`lrh hooks`](../reference/cli/hooks.md) — exact command behavior.

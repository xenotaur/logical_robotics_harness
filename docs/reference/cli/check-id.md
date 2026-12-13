# `check-id`: planning-artifact ID collision check

## Command purpose

`check-id` answers one question before a new planning artifact is written: is
this identifier already used? It only reads; it never allocates an identifier
or writes a project file. The `/lrh-work-item`, `/lrh-workstream` and
`/lrh-proposal` skills run it both on an identifier you supply and on one they
propose.

It is separate from `lrh prompt check-execution --slug`, which asks whether a
prompt slug already has an execution record.

## Syntax

```bash
lrh work-items check-id WI-EXAMPLE
lrh workstreams check-id WS-EXAMPLE
lrh proposals check-id example-proposal
```

| Option | Meaning |
|---|---|
| `--project-root PATH` | Repository root that contains `project/` (default: current directory). |
| `--no-remote` | Search only the local checkout, without contacting GitHub. |

## What is searched

| Group | Identifier | Matches |
|---|---|---|
| `work-items` | `WI-*` | `<ID>.md` anywhere under `project/work_items/` |
| `workstreams` | `WS-*` | `<ID>.md` anywhere under `project/workstreams/` |
| `proposals` | slug | `<bucket>/<slug>/00_proposal.md` or `<bucket>/<slug>.md` under `project/design/proposals/`, and, locally, any proposal declaring `id: PROP-<slug>` |

Matching ignores case. A partial name is not a match.

The identifier you pass must be well formed, because it may name a new file:
`WI-*` and `WS-*` need an uppercase prefix (LRH discovers only `WI-*.md` and
`WS-*.md`), and no identifier may have an empty segment, such as `a--b` or `a-`.

Unless `--no-remote` is given, two more places are searched by path: the default
branch of `origin`, and every open pull request (including forks) through
`refs/pull/<N>/head`. Searching the default branch means a stale checkout does
not report an identifier as free when it was merged after the checkout was last
updated. A file a PR merely inherited from its base branch is not attributed to
that PR. This needs `gh`, an `origin` remote on GitHub and network access, and
takes longer as the number of open PRs grows.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Free. |
| `1` | Taken. Each match is listed with its path and `source=local`, `source=origin` or `source=PR#<N>`. |
| `2` | The identifier does not have the expected shape (or, on an older `lrh`, `check-id` is an invalid choice). |
| `3` | The check could not be completed. This is not the same as free. |

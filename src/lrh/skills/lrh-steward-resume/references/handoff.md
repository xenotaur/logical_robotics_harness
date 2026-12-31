# Handoff format

The handoff is the text `lrh steward handover` writes into a run's
`## Handoff` section. The next steward has only this and the store, so it must
make sense to someone who never saw the conversation.

## Rules

- Use the five `###` headings below, in this order. Don't use `#` or `##`
  headings: the record has its own.
- Write "None." under a heading with nothing to report. A missing heading
  can't be told apart from a forgotten one.
- Name each session by title and app id (`local_<uuid>`), and each PR by its
  full URL.
- State facts and where they came from. Mark anything not checked as
  "not checked".
- Quote at most 300 characters of any one passage. Leave out code, diffs,
  secrets and tokens.
- Don't pass on permissions. "The maintainer approved archiving X" is history,
  not an approval the next steward can use; write what still needs a yes.
- The text stays in the private store. Never put it in a repository, a PR or
  an issue.

## Template

```markdown
### In flight

- <item>: <current state>. Next: <the next step, and who takes it>.

### Linked sessions

- "<title>" (<local_uuid>): <what it is doing or waiting for>, as of <UTC time>.

### Last questions asked

- "<question>" to the maintainer, <UTC time>: answered, "<answer>".
- "<question>" to the maintainer, <UTC time>: not answered.

### Still needs a yes

- <action and its target>, proposed <UTC time>.

### Store files touched

- <file in the store>: <what changed>.
```

"Linked sessions" are the sessions this steward started or follows. After the
handover they stay linked to the outgoing session in the app, and their
reports still go there; the new steward follows them by reading them.

## When the outgoing steward left no handoff

Used when a run is taken over while still open. Close it with this text:

```markdown
### In flight

Unknown. The outgoing steward left no handoff.

### Linked sessions

Unknown.

### Last questions asked

Unknown.

### Still needs a yes

Unknown. Treat nothing as approved.

### Store files touched

Unknown. Closed by the next steward on <UTC date>, with the maintainer's yes,
because <reason the maintainer gave>.
```

---
name: lrh-work-audit
description: >
  Survey open work items, score them for priority, and identify drift between
  declared state and repository reality. Produces a structured audit artifact
  with a drift table, priority ranking, and orphaned-record forensics — the
  same structured-audit pattern used by /lrh-doc-audit.
when_to_use: >
  Invoke when the user wants a structured work-item audit artifact written, or
  as a preparatory step before triaging and executing work items. Do not invoke
  for a general question about work items with no request for the audit artifact
  itself. The Step 7 confirm gate before Step 8's write is the write-protection
  regardless of invocation route.
argument-hint: "[--scope proposed|all] [WI-ID ...]"
---

# lrh-work-audit Skill

This skill audits the repository's open work items, identifies drift between
declared status and repository reality, scores items for priority, and
forensically traces orphaned execution records to their actual merged PRs. It
writes a structured audit artifact at
`project/audits/work_items/work-audit-YYYY-MM-DD.md`. It does not resolve or
modify work items — that is `/lrh-execute` and `/lrh-closeout`.

---

## Inputs

Provide an optional scope or a specific list of work-item IDs:

```
/lrh-work-audit
/lrh-work-audit --scope proposed
/lrh-work-audit WI-SKILLS-LRH-SETUP WI-LRH-BRANCH-HYGIENE
```

Without arguments the skill audits all `proposed` and `active` work items.
`--scope all` extends coverage to `resolved` and `abandoned` items (useful for
drift detection after a large batch close). Specific WI-IDs restrict the audit
to those items.

---

## Reference Knowledge

Load these before running any step:

1. **`references/drift-detection-lens.md`** — The three-lens audit frame (Repo
   Reality, Declared State, Alignment and Drift). Read at Step 2 and apply at
   Step 4.

2. **`references/pr-tracing-and-scoring.md`** — How to trace orphaned execution
   records to merged PRs via `git log --grep` and `gh pr view`, and how to score
   items for priority. Read at Step 2 and apply at Steps 5 and 6.

The bundled `references/` files are the skill's portable operational references
and must be resolved relative to this installed skill directory, not relative to
the client's working directory.

<!-- Template counterpart: src/lrh/assist/templates/request/audit_work_items.md -->

---

## Execution Steps

Work through these steps in order. Do not skip Step 7 (confirm gate).

### Step 1 — Parse input

Record the scope and any explicit WI-IDs from the argument. Defaults:
- scope: `proposed` and `active` only
- WI-IDs: all items in scope

Identify the key paths:
- `repo_root`: current working directory (`.`)
- `project_root`: `project/`
- `audit_output`: `project/audits/work_items/work-audit-<YYYY-MM-DD>.md`
  where the date is today's date

### Step 2 — Load references

Read `references/drift-detection-lens.md` and
`references/pr-tracing-and-scoring.md` in full before proceeding. The
three-lens analysis (Step 4), priority scoring (Step 5), and orphaned-record
forensics (Step 6) all derive from these files.

### Step 3 — Collect work items

Run the deterministic audit:

```bash
lrh work-items audit --format md
```

Collect the item list by walking `project/work_items/` for the in-scope buckets
(`proposed/`, `active/`, and optionally `resolved/`, `abandoned/`). Record for
each item: ID, title, status, `depends_on`, `blocked_by`, `related_workstreams`,
and whether an execution record directory exists under `project/executions/<WI-ID>/`.

### Step 4 — Three-lens drift analysis

Apply the three-lens frame from `references/drift-detection-lens.md` to each
in-scope item:

1. **Repo Reality** — what git history and open PRs actually show: merged
   branches, `in_progress` or `landed` execution records, open PRs touching the
   WI's acceptance-criteria files.
2. **Declared State** — what the WI frontmatter says: `status`, `blocked`,
   `blocked_reason`, `resolution`.
3. **Alignment verdict** — one of `aligned`, `likely-done`, `stale-active`,
   `missing-prereq`, or `orphaned`. Definitions are in the reference doc.

Build the drift table with one row per item:

| WI-ID | Title | Declared | Repo Reality | Verdict |
|-------|-------|----------|--------------|---------|

For `likely-done` and `stale-active` items, note the specific signal (e.g.,
"merged PR #NNN touches acceptance-criteria files" or "execution record
`landed` but WI still `active`").

### Step 5 — Priority scoring

Score each `proposed` and `active` item using the rubric from
`references/pr-tracing-and-scoring.md`:

- **Impact** (1–3): how many other items depend on this, or how central it is
  to the project's stated goals
- **Feasibility** (1–3): `prompt_ready`, depends_on satisfied, no blockers
- **Risk** (1–3, higher = riskier): items touching core infrastructure or with
  many dependents score higher (more risk to defer)
- **Momentum** (1–3): has an `in_progress` execution record, an open PR, or
  recent git activity in its acceptance-criteria files

Composite score = Impact + Feasibility + Risk + Momentum (max 12). List the
top-10 items by score with a one-line rationale for each.

### Step 6 — Orphaned-record forensics

Identify execution records with `status: in_progress` and no `pr:` field, or
with a `pr:` field that points to a closed/merged PR where the record was never
updated to `landed`. For each:

1. Try to find the actual merged PR via `git log --grep` on the WI-ID and
   execution record slug, then confirm with `gh pr view <number>`.
2. If a matching merged PR is found, classify as **likely-landed** (note the PR
   URL) — it probably just missed closeout.
3. If no PR is found, classify as **truly-orphaned** — the work may have been
   abandoned or the record was created in error.

Report each orphaned record as a table row:

| Execution record path | WI-ID | pr: field | Classification | Suggested action |
|-----------------------|-------|-----------|----------------|------------------|

Suggested actions: `run /lrh-closeout <pr-url>` for likely-landed, or
`manually set status: failed or abandoned` for truly-orphaned.

### Step 7 — Confirm gate (human gate)

Before writing any file, show the user:

- `audit_output` path
- Drift table summary (counts: items audited, aligned, likely-done, stale-active, orphaned)
- Top-5 priority items
- Count of orphaned records found

**Wait for explicit confirmation.** If the user wants to adjust scope or
findings, incorporate the feedback and re-show. Do not write the file without
approval.

**Valid replies** (Step 7 gate; shown per Gate presentation below):
"Write audit" · "Adjust scope" · "Stop".

### Step 8 — Write audit artifact

Write the confirmed artifact to `audit_output`:

```
project/audits/work_items/work-audit-YYYY-MM-DD.md
```

Create the `project/audits/work_items/` directory if it does not exist. Do not
overwrite an existing artifact at the same path without explicit user consent.

The artifact must include these sections (in order):

```
# Work-item audit

## Summary
## Scope
## Drift table
## Priority ranking
## Orphaned-record forensics
## Recommended actions
```

Each section maps directly to the analysis from Steps 3–6. Recommended actions
lists the top-3 immediate next steps (e.g., the highest-priority proposed WI to
execute, the most likely-landed orphaned records to close out).

### Step 9 — Validate

```bash
lrh validate
```

The audit artifact is a new file in `project/`; verify the validator accepts
it. If validation fails, report the error — do not commit a failing artifact.

### Step 10 — Offer commit

The audit artifact is an additive new planning document with no regression
risk. Offer:

- **Commit directly to main** — appropriate for a planning artifact. Stage the
  file and commit with a short message: `Add work-item audit artifact YYYY-MM-DD`.
- **Open a PR** — if the user prefers review before merging. On this path,
  report the next steps: run `/lrh-review-response <pr-url>` to address
  reviewer comments (repeat as needed), then `/lrh-confirm-fixes <pr-url>` to
  verify the fixes and resolve review threads before merge. After merging, run
  `/lrh-closeout <pr-url>` to land any records the review rounds created.

Do not commit without explicit direction.

---

## Gate presentation

**Gate presentation** (`WI-GATE-CONFIRM-RENDERING`; canonical text:
`_shared/gate-presentation.md`). Show each gate in this skill the same way:

- Put the ask at the end of your final top-level message for the turn, after
  the material it asks about. Never leave it inside intermediate tool output,
  a collapsible log or a progress note, and end the turn there.
- Offer the gate's declared valid replies as a structured choice when the
  environment provides one, with the recommended reply first. In the Claude
  desktop app this is the closing next-step box: its question is the gate's
  ask and its buttons are the first replies, as many as the box allows; name
  any others in the closing text. Elsewhere use the environment's own choice
  prompt (for example `AskUserQuestion`), or list the replies in the closing
  text when there is none.
- Always leave a way to stop and ask for guidance: a declared "Stop" or "Not
  now" reply, or the free-text answer the choice allows.
- A reply outside the list is still a reply. Read it under the gate's own
  rules; do not force it into the nearest listed option.

The declared replies change how the ask is shown, not what it covers or who
may answer it.

---

## Quality Checklist

Before reporting completion, verify:

- [ ] References read at Step 2 before any discovery work
- [ ] `lrh work-items audit` run and its output incorporated
- [ ] Every in-scope item has a drift verdict
- [ ] Priority scores computed with explicit rubric values
- [ ] Orphaned-record forensics run with `git log --grep` evidence
- [ ] User confirmed at Step 7 before any file was written
- [ ] `lrh validate` passes with 0 errors after write
- [ ] Commit or PR offered, not automatically executed

---

## What This Skill Does Not Do

- Does not resolve or modify work items — use `/lrh-execute` and `/lrh-closeout`
- Does not create new work items — use `/lrh-work-item`
- Does not implement the `lrh request audit-work-items` template — that is tracked
  separately in `WI-TEMPLATE-AUDIT-WORK-ITEMS`
- Does not open a PR automatically — offers commit to main or PR after confirm
- Does not write to any path outside `project/audits/work_items/`

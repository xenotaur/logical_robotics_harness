# Drift Detection Lens

This reference defines the three-lens audit frame that `/lrh-work-audit` applies
to each work item in Step 4. The goal is to surface mismatches between what the
work item *declares* and what the repository *shows* — without modifying any
work-item files.

---

## The Three Lenses

### Lens 1 — Repo Reality

What git history, open PRs, and execution records actually show about this work
item. Signals to gather:

- **Execution records**: does `project/executions/<WI-ID>/` exist? If so, what
  is the highest-status record (`in_progress`, `landed`, `failed`)?
- **Merged PRs**: run `git log --oneline --grep="<WI-ID>"` — does any commit
  reference this WI-ID? Note the commit SHA and merge date.
- **Open PRs**: run `gh pr list --search "<WI-ID>" --state open` — is there
  an in-flight PR?
- **File changes**: do any recent commits touch the files listed in the WI's
  `artifacts_expected` or its acceptance-criteria file paths?

Repo Reality is authoritative over Declared State. If a WI is `proposed` but
its acceptance criteria files all exist and an execution record is `landed`,
the WI is likely done regardless of its declared status.

### Lens 2 — Declared State

What the work item's frontmatter asserts:

- `status`: `proposed`, `active`, `resolved`, or `abandoned`
- `blocked`: `true` or `false`
- `blocked_reason`: the stated blocker, if any
- `resolution`: set only on `resolved` items; null otherwise
- `depends_on`: WI-IDs this item depends on

Declared State is what the control plane says. It may lag behind Repo Reality
(the common case — a WI was implemented but not closed out) or lead ahead of it
(a WI was declared `resolved` before the work landed, the rarer failure mode).

### Lens 3 — Alignment and Drift

Comparing Lenses 1 and 2 yields an alignment verdict:

| Verdict | Meaning |
|---------|---------|
| `aligned` | Declared State matches Repo Reality. No action needed. |
| `likely-done` | Repo Reality shows completion signals (landed record, merged PR, acceptance files exist) but Declared State is still `proposed` or `active`. Probable missed closeout. |
| `stale-active` | Declared State is `active` but Repo Reality shows no recent execution activity (no `in_progress` record, no open PR, no recent commits). Item may have been abandoned or paused without updating status. |
| `missing-prereq` | `depends_on` lists a WI that is not `resolved` on `main`, blocking this item. Flag if the declared `blocked` field does not already capture this. |
| `orphaned` | An execution record exists (or existed) with no corresponding merged PR and no live open PR. Work may have been discarded mid-flight. |

---

## Applying the Lenses

For each in-scope work item, run these checks in order:

1. **Check depends_on**: for each entry, find the WI file and read its `status`.
   If any dependency is not `resolved`, record `missing-prereq` as a secondary
   finding (do not override a `likely-done` verdict from Lens 1 signals).

2. **Check execution records**: `ls project/executions/<WI-ID>/` and read the
   highest-status record's `status:` field.

3. **Check git log**: `git log --oneline --grep="<WI-ID>" -- HEAD` for merged
   commits referencing this WI.

4. **Check open PRs**: `gh pr list --search "<WI-ID> in:title,body" --state open`.

5. **Assign verdict**: use the table above. When multiple verdicts could apply,
   prefer the more actionable one — `likely-done` > `stale-active` > `orphaned`
   > `missing-prereq` > `aligned`.

---

## Evidence Requirements

Every non-`aligned` verdict must cite concrete evidence:

- `likely-done`: name the execution record path and/or the merged commit SHA
- `stale-active`: note the last execution record date (or its absence) and the
  date of the last commit referencing the WI-ID
- `missing-prereq`: name the unresolved dependency and its current status
- `orphaned`: name the execution record path and explain why no PR was found

Verdicts without evidence cannot be acted on. "Probably done" with no citation
is not a finding.

# PR Tracing and Priority Scoring

This reference defines two procedures for `/lrh-work-audit`:

1. **Orphaned-record forensics** (Step 6) — tracing execution records with no
   linked PR to their actual merged PRs (or confirming they are truly orphaned).
2. **Priority scoring** (Step 5) — a four-axis rubric for ranking `proposed` and
   `active` work items by urgency.

---

## Orphaned-Record Forensics

An execution record is a forensic target when it matches either condition:

- `status: in_progress` with no `pr:` field (the record was created but the
  PR was never opened, or the `pr:` backfill was skipped)
- `pr:` field present but pointing to a closed/merged PR where the record was
  never updated to `status: landed` after the merge

### Step 1 — Identify targets

Walk `project/executions/` and collect records matching the conditions above.
For each, note: file path, `work_item:` field, `execution_id:`, `pr:` (if any).

### Step 2 — Trace via git log

For each target, search git history for commits that mention the WI-ID or the
execution slug:

```bash
git log --oneline --grep="<WI-ID>" HEAD
git log --oneline --grep="<execution-slug>" HEAD
```

A hit suggests the work landed in a commit that did not trigger closeout. Note
the commit SHA and date.

### Step 3 — Identify the PR

Convert the commit SHA to a PR number using the GitHub commits API:

```bash
gh api repos/<OWNER>/<REPO>/commits/<commit-sha>/pulls \
  --jq '.[] | {number, url: .html_url, title}'
```

Replace `<OWNER>/<REPO>` with the repository's owner and name (e.g. from
`gh repo view --json owner,name --jq '"\\(.owner.login)/\\(.name)"'`).

Or search by WI-ID directly:

```bash
gh pr list --search "<WI-ID> in:title,body" --state merged --json number,url,title,mergedAt
```

If a PR is found and its merge date is later than the execution record's
creation date, it is a **likely-landed** record — the work probably merged but
closeout was skipped. Record the PR URL as the suggested closeout target.

### Step 4 — Classify and report

| Classification | Condition | Suggested action |
|----------------|-----------|-----------------|
| `likely-landed` | A matching merged PR was found | `run /lrh-closeout <pr-url>` |
| `truly-orphaned` | No matching merged or open PR found | `manually set status: failed` |
| `needs-review` | Multiple candidate PRs found | Investigate which PR is the actual one before acting |

For `likely-landed` records, include the PR URL in the audit artifact's
Orphaned-record forensics section. For `truly-orphaned` records, note the last
known state and the date the record was last modified.

---

## Priority Scoring Rubric

Score each `proposed` and `active` work item on four axes (1–3 each). The
composite score = Impact + Feasibility + Risk + Momentum (max 12). Higher
composite = higher priority to execute next.

### Axis 1 — Impact (1–3)

How much completing this WI would unblock or accelerate other work:

| Score | Condition |
|-------|-----------|
| 3 | 2+ other WIs in `depends_on` lists reference this WI, or the WI directly enables the project's current focus area |
| 2 | 1 other WI depends on this, or it is in the project's current workstream |
| 1 | No other WIs depend on this, and it is not in an active workstream |

Check via: `git grep -l "<WI-ID>" -- project/work_items/proposed/ project/work_items/active/`, then read each found file and confirm `<WI-ID>` appears in the frontmatter `depends_on:` list (not just in the body or commit notes). Block-style YAML puts each dependency on its own line under `depends_on:`, so a pipe to `grep "depends_on"` would miss them; read the frontmatter directly.

### Axis 2 — Feasibility (1–3)

How ready the WI is to execute right now:

| Score | Condition |
|-------|-----------|
| 3 | `prompt_ready: yes` (from `lrh work-items readiness`), `depends_on` empty or all resolved, no `blocked: true` |
| 2 | `prompt_ready: yes` but minor readiness warnings present, or one dependency is `active` (in-flight) |
| 1 | `prompt_ready: no`, or `blocked: true`, or a dependency is still `proposed` |

### Axis 3 — Risk (1–3, higher = higher risk to defer)

How much worse things get if this WI stays unexecuted:

| Score | Condition |
|-------|-----------|
| 3 | Deferring blocks other WIs, leaves a known defect unfixed, or accumulates drift in a critical system |
| 2 | Deferring leaves a known gap in tooling or documentation that slows future work |
| 1 | Deferring causes no known degradation (new feature, additive only) |

### Axis 4 — Momentum (1–3)

Existing signals that this WI is in motion:

| Score | Condition |
|-------|-----------|
| 3 | Has an `in_progress` execution record and/or an open PR |
| 2 | Has a `failed` or `reverted` execution record (prior attempt, worth resuming) or recent git commits reference the WI |
| 1 | No prior execution record, no recent git activity |

### Interpreting the Composite Score

| Range | Interpretation |
|-------|----------------|
| 10–12 | Execute next — high impact, ready, urgent, in motion |
| 7–9 | Execute soon — good candidate, minor friction |
| 4–6 | Plan to execute — not urgent or not ready today |
| 1–3 | Backlog — low priority or blocked |

Present the top-10 items as a ranked table in the audit artifact:

| Rank | WI-ID | Title | Impact | Feasibility | Risk | Momentum | Total | Rationale |
|------|-------|-------|--------|-------------|------|----------|-------|-----------|

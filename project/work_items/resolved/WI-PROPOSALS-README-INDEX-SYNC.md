---
id: WI-PROPOSALS-README-INDEX-SYNC
title: "Bring the design proposals README index in line with the proposal sets on main"
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: 'Implemented and merged in PR #891: proposals README index now lists all 48 proposal sets, grouped by bucket, with the ci-capability-scaffolding status corrected.'
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus:
  - FOCUS-EXECUTION-FRAMEWORK-PLANNING
related_roadmap:
  - ROADMAP-PHASE-03
related_workstreams: []
related_design:
  - project/design/proposals/adopted/design-proposal-lifecycle-traceability/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - edit_file
  - write_docs
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - "change a proposal's own frontmatter or body"
  - "move a proposal between lifecycle buckets"
artifacts_expected:
  - project/design/proposals/README.md
acceptance:
  - "Every proposal set directory under project/design/proposals/proposed/ and adopted/ has exactly one entry in the README's Current proposal sets section."
  - "Every entry's link resolves to an existing path on the branch."
  - "Every entry's Status line matches the linked proposal's own status and implementation_status frontmatter; a proposal with no implementation_status field shows its status alone."
  - "The one-off check script in Required Changes item 5 exits 0."
  - "lrh validate reports 0 errors."
---

## Summary

`project/design/proposals/README.md` is the index of proposal sets, but it has
fallen behind the tree. On `origin/main` (`f7d54d7d`), 25 of the 44 proposal set
directories have no entry. One listed entry also shows a status that differs
from its proposal's own frontmatter. This work item adds the missing entries
and corrects the stale status, so the README again lists every proposal set.

## Problem / Context

The PR #887 self-review found that several adopted proposals had no README
entry. A full check against `origin/main` shows the gap is larger.

Adopted sets with no entry (13): `lrh-assistants`, `lrh-chain-defaults`,
`lrh-closeout`, `lrh-codex-conversation-exporter`, `lrh-confirm-fixes`,
`lrh-doc-skills`, `lrh-frontmatter-parser`, `lrh-land-execute`,
`lrh-memory-command`, `lrh-pii-scan`, `lrh-secrets-command`,
`lrh-self-review`, `lrh-session-archive-sync`.

Proposed sets with no entry (12): `agent-targeted-review-response-templates`,
`contributor-identity-contract`, `invocation-and-gate-reset`,
`local-agent-dogfood`, `lrh-console-local-dogfood`, `lrh-multi-focus-support`,
`lrh-open-work`, `lrh-profiles`, `lrh-session-steward`,
`outdated-thread-recovery`, `review-wait-posture`, `taurscripts-hybrid-layout`.

Stale status: `proposed/ci-capability-scaffolding.md` is listed as
`proposed` / `not_started`; its frontmatter says `proposed` / `partial`.

Every listed entry already has a `Status:` line. One linked proposal,
`proposed/workstream-execution-framework/00_proposal.md`, has no
`implementation_status` field, so its entry correctly shows the status alone
(``Status: `proposed` ``).

The rejected, superseded and deferred buckets are empty on `main`, so they
need no entries.

**Prior-art check.**
- Duplication search: no script, CLI command or validator generates or checks
  this index (`git grep` over `src/` and `scripts/`). The `lrh-proposal` skill
  reads the README for conventions but does not add an entry for a new
  proposal. Verdict: no duplicate.
- Demand search: no open work item, workstream or `project/design/backlog.md`
  entry asks for this. The only requests are the PR #887 self-review record
  (`2026_12_04_04_05_01_WI_EXPORT_SESSION_ID_DOCS_FOLLOWUPS_SELFREVIEW`) and its
  closeout note. Verdict: no existing tracker to link.

## Scope

- The `## Current proposal sets` section of
  `project/design/proposals/README.md`.

## Required Changes

1. Re-check the list of missing sets against `main` at implementation time,
   because proposals may have been added or moved since this item was filed.
2. Add one entry per missing set, in the existing entry format: a link to the
   set directory, a one-to-three sentence description drawn from the set's own
   `00_proposal.md` summary, and `Status: \`<status>\` / \`<implementation_status>\``
   taken from its frontmatter. When the proposal has no `implementation_status`
   field, show the status alone (`Status: \`<status>\``); do not invent a
   second value.
3. Correct the `ci-capability-scaffolding` status to match its frontmatter.
4. Keep the section readable: group or order entries consistently (for example
   adopted before proposed, then alphabetical), and say in the PR which order
   was chosen.
5. Save the one-off check script below as `tmp/check_proposals_index.py`
   (`tmp/` is git-ignored) and run it from the repository root. It reads only
   the `## Current proposal sets` section and exits non-zero on a missing set,
   a duplicate entry, a broken link, or a `Status:` line that differs from the
   proposal's frontmatter. On the README as filed it exits 1, listing the 25
   missing sets and the `ci-capability-scaffolding` mismatch. Do not commit it;
   a persistent validator is a Non-Goal.

```python
import pathlib, re, sys
root = pathlib.Path("project/design/proposals")
text = (root / "README.md").read_text()
sec = text.split("## Current proposal sets", 1)[1].split("\n## ", 1)[0]
entries = [e for e in re.split(r"\n\s*\n", sec) if e.startswith("[`")]
links = [re.match(r"\[`[^`]+`\]\(([^)]+)\)", e).group(1) for e in entries]
problems = []
for link in sorted(set(links)):
    if links.count(link) > 1:
        problems.append(f"duplicate entry: {link}")
for bucket in ("proposed", "adopted"):
    for d in sorted(p for p in (root / bucket).iterdir() if p.is_dir()):
        if f"{bucket}/{d.name}/" not in links:
            problems.append(f"missing entry: {bucket}/{d.name}/")
for e in entries:
    m = re.match(r"\[`[^`]+`\]\(([^)]+)\)", e)
    if not m:
        continue
    target = root / m.group(1)
    if not target.exists():
        problems.append(f"broken link: {m.group(1)}")
        continue
    doc = target / "00_proposal.md" if target.is_dir() else target
    fm = doc.read_text().split("---")[1]
    want = [re.search(rf"^{k}:\s*(\S+)", fm, re.M) for k in ("status", "implementation_status")]
    want = [w.group(1) for w in want if w]
    got = re.search(r"Status:\s*`(\w+)`(?:\s*/\s*`(\w+)`)?", " ".join(e.split()))
    got = [g for g in got.groups() if g] if got else []
    if got != want:
        problems.append(f"status mismatch: {m.group(1)} README={got} frontmatter={want}")
print("\n".join(problems) or "proposals README index OK")
sys.exit(1 if problems else 0)
```

## Non-Goals

- Changing any proposal's own frontmatter, body, or lifecycle bucket.
- Adding a validator or test that keeps the README in step with the tree. That
  would prevent the drift from recurring but is separate work; record it as a
  follow-up if the implementer judges it worthwhile.
- Updating the `lrh-proposal` skill to add README entries for new proposals.
- Rewriting the README sections outside `## Current proposal sets`.

## Acceptance Criteria

- Every proposal set directory under `project/design/proposals/proposed/` and
  `adopted/` has exactly one entry in `## Current proposal sets`.
- Every entry's link resolves to an existing path on the branch.
- Every entry's `Status:` line matches the linked proposal's `status` and
  `implementation_status` frontmatter; a proposal with no
  `implementation_status` field shows its status alone.
- `python tmp/check_proposals_index.py` exits 0.
- `lrh validate` reports 0 errors.

## Validation

- python tmp/check_proposals_index.py
- lrh validate
- scripts/format --check --diff
- scripts/lint

`lrh validate` does not check the README index; the script from Required
Changes item 5 is the check for the first three acceptance criteria.

## Risk Notes

- Low risk: documentation only. The main risk is a description that misstates
  a proposal; draw each one from the proposal's own summary rather than its
  title alone.

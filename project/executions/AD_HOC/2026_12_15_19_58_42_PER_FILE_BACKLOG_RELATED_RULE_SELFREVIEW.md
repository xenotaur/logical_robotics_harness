---
execution_id: 2026_12_15_19_58_42_PER_FILE_BACKLOG_RELATED_RULE_SELFREVIEW
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_RELATED_RULE_SELFREVIEW)[2026-12-15T19:58:42+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/929
commit: bc3ea09481a63bbf801f696487d62e9753b89eb9
created_at: 2026-12-15T19:58:42+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/929
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

PR-mode substitute self-review of PR #929 at head `1588e5a9`, run inside
`/lrh-land` because the hosted review bots in this repository review only
when a PR opens. A cold-context `general-purpose` subagent reviewed the PR
read-only; its top findings were re-verified against the text before the
run stopped. The user then approved fixing every finding ("Fix all").

# Result

Round 1 (head `1588e5a9`): 2 BLOCKING, 6 NON-BLOCKING. The run stopped
under the agreed stop condition ("a reviewer finding marked blocking").

1. BLOCKING, verified: Decision 4 shape 4 was still "contains `/`", so
   `/Users/x/a.md`, `/lrh:lrh-land`, backtick-wrapped paths, and
   `src/a.py,src/b.py` passed as repository paths. Fixed: whole-value path
   grammar (`./<seg>` or `<seg>(/<seg>)+`, optional trailing `/`, optional
   `:<line>` or `:<start>-<end>`, no leading `/`, no `#anchor`); slash
   commands accept `/<plugin>:<name>`; migration strips backticks. The
   `_REVIEW` record's claim that shape 4 had been tightened is corrected.
2. BLOCKING, verified: a stub was recognized by `type: backlog_pointer`
   alone, so an entry appended under intact frontmatter went undetected.
   Fixed: a stub also needs a body with no heading below the title and at
   most 20 non-blank lines; search and validate share the test. The
   codex-exporter precedent file fails it and is rewritten at migration.
3. Glob underspecified. Fixed: case-sensitive basename match, plus a
   `backlog_exempt` frontmatter marker (used for the LCATS register).
4. Misclassified values. Fixed: artifact-ID regex
   `[A-Z][A-Z0-9]*(-[A-Z0-9]+)+`; a commit shape (7-40 lowercase hex)
   ahead of backlog entry IDs.
5. `(kind, subject)` scope ambiguous. Fixed: unique across `open/`
   (`open` and `deferred`).
6. Stale figures. Fixed: LRH backlog now 2,652 lines, 50 entries, field
   counts 49/44/41/39, 98 commits (as of 2026-12-15); work items "over
   300"; line references updated to `:249`, `:198`, `:310` and dated.
7. Cross-document mismatches. Fixed: "five" stages in the workstream,
   "existing backlogs" in Decision 4, work item Decisions 2-8 in both
   places, Required Change 2 restates the full path forms, workstream item
   1 lists the `closed` date check. Not changed: the struck-through
   workstream question keeps its original wording ("all four
   repositories"), since it quotes the question as asked.
8. `closed` optional. Fixed: warning when an entry in `closed/` lacks it;
   migration fills it.

Round 2 (head `b579004d`, a fresh cold-context reviewer): 2 BLOCKING, 5
NON-BLOCKING; it confirmed every figure and line reference against
`origin/main` `877b2174`. The run stopped again; the user approved fixing
all findings ("Fix all").

1. BLOCKING, verified with `yaml.safe_load`: unquoted `- PR #441` loads as
   `PR` (` #` starts a YAML comment), `[PR #441, src/a.py]` fails to parse,
   and `0123456` loads as the integer 42798. Fixed: `related:` items are
   quoted strings; `lrh validate` warns on non-string items; migration
   writes quoted references.
2. BLOCKING, verified: the work item's own
   `docs/reference/schemas/backlog-entry.md` and
   `docs/reference/cli/backlog.md` matched the stray check, and "tracked
   file" assumed git and a repository root that `validate_project` never
   receives. Fixed: the check walks only the validated project directory,
   without git; repository docs outside it are never candidates.
3. Stub test too weak. Fixed: the stub body is prose only (one leading
   `# ` title at most, no other heading, no table rows or list items, at
   most 20 non-blank lines, frontmatter excluded), which catches prosoc-style
   appended rows.
4. Misplaced entry files. Fixed: warn on `.md` files under
   `project/backlog/` outside the two buckets; files under any other
   directory named `backlog` are stray candidates.
5. `related:` edge cases. Fixed: `<seg>` excludes `.`, `..`, and a trailing
   `.`; root-level directories take `./`; scheme and `<owner>/<repo>`
   patterns are stated; backlog entry IDs need a letter; `/tmp` reading as a
   slash command is documented; "prosoc PR #148" migrates to
   `xenotaur/prosoc#148`; the commit-collision note is narrowed.
6. View rules. Fixed: `list` selects by `status`, not bucket; the
   `(kind, subject)` key covers `open` and `deferred` statuses; the legacy
   search set is the Decision 7 candidate set minus stubs, exempt files
   included, and legacy-only when `project/backlog/` is absent.
7. "15 of 50" deferred is now "about 15".

Round 3 (head `5a75048b`, a fresh cold-context reviewer): no BLOCKING
findings. It ran about 75 `related:` values through the Decision 4 patterns
with `re.fullmatch` and found every proposal example classified as stated;
on the current `project/` the stray check flags exactly the three intended
legacy files; figures and line references matched `origin/main`. Its 10
NON-BLOCKING findings are recorded in
`2026_12_16_07_01_30_PER_FILE_BACKLOG_RELATED_RULE_CLOSEOUT_NOTE` under the agreed
stop condition, not fixed in this PR.

# Validation

- `lrh validate`: 0 errors, 1 pre-existing unrelated warning.
- `lrh work-items readiness WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`: ready.
- `scripts/format --check --diff`: 337 files unchanged.
- `scripts/lint`: test-framework guardrails OK.

# Follow-up

- None; round 3 cleared the merge ask. Non-blocking findings carry to the
  closeout note.

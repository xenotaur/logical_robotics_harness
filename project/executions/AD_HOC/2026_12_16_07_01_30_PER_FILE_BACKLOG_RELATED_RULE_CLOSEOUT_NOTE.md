---
execution_id: 2026_12_16_07_01_30_PER_FILE_BACKLOG_RELATED_RULE_CLOSEOUT_NOTE
prompt_id: PROMPT(AD_HOC:PER_FILE_BACKLOG_RELATED_RULE_CLOSEOUT_NOTE)[2026-12-16T07:01:30+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_14_20_46_37_PER_FILE_BACKLOG_RELATED_RULE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/929
commit: bc3ea09481a63bbf801f696487d62e9753b89eb9
created_at: 2026-12-16T07:01:30+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/929
session_transcript: claude-app:dbbdc478-f222-49ba-a42a-0b03587fdd69
---

# Summary

`/lrh-land` closeout note for PR #929, which settled
`PROP-LRH-PER-FILE-BACKLOG`'s `related:` rule and its five remaining Open
Questions. Merged as `bc3ea094` from head `5a75048b` after live user
authorization ("Yes, merge it"). The primary record
(`2026_12_14_20_46_37_PER_FILE_BACKLOG_RELATED_RULE`) is immutable; this
note carries the chain summary and the deferred findings.

# Result

CHAIN-NOTE: cycles=3; stops=2; gates=[chain-init(live), confirm-fixes-batch(auto, routine), fix-approval(live x2), merge+closeout(live)]; friction=self-review blocking findings twice; note="Skip consent was valid but the run did not start from a message naming the PR, so the chain gate ran live. Copilot's one thread was fixed and resolved; Codex found nothing. Hosted bots reviewed only the opening head, so three PR-mode substitute self-reviews ran: rounds 1 and 2 each found 2 blocking findings (whole-value path grammar and stub body test; YAML comment truncating unquoted PR #n and the stray check flagging docs outside the project directory), all re-verified and fixed on user approval; round 3 found none."

Records landed with `commit: bc3ea094`: the primary, `_REVIEW`, `_CONFIRM`,
and `_SELFREVIEW`. No work item resolved and no workstream closed: this is
a planning PR, and `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS` waits for the
proposal's adoption.

Round 3 NON-BLOCKING findings, deferred to the adoption PR:

1. A `null` value should count as absent for `closed`, `promoted_to`, and
   `(kind, subject)`; read literally, the proposal's example entry
   (`closed: null`) fails "parses as a date".
2. Migration should turn other repositories' file paths (for example
   `prosoc/packet/assemble.py`, `project/design/backlog.md:1342`) into URLs
   or move them to the body; stripped of backticks they read as LRH paths.
3. `./` is accepted only before a single segment, so `./src/lrh/cli/main.py`
   is unrecognized; accept it before any path or state the restriction.
4. The Decision 3/7 `id` check accepts digits-only and all-hex slugs that
   Decision 4 then cannot reference; require a letter, optionally warn on
   all-hex.
5. Decision 7 should name which checks are errors (notably `(kind,
   subject)` duplicates and a missing `revisit_when`).
6. `priority` is documented as P0-P3 but never validated, so `p2` falls out
   of `--priority P2`; warn, or call it free-form.
7. The stub test should say list items are matched after leading
   whitespace, and whether `+ ` counts.
8. Two work-item tests (digits-only commit, trailing full stop) should
   state their expected classification.
9. The primary record's Result still describes seven shapes and a
   frontmatter-only stub; it needs a "superseded by" pointer like the
   `_REVIEW` record's correction.
10. Workstream item 1 omits `--all` and the misplaced-file check.

# Validation

- `gh pr view 929`: `MERGED`, merge commit `bc3ea094`.
- CI on `5a75048b`: all 5 checks passed.
- Review threads: 1, resolved.
- `lrh validate` after closeout: 0 errors, 1 pre-existing unrelated warning.

# Follow-up

- Fold the 10 findings above into the PR that adopts
  `PROP-LRH-PER-FILE-BACKLOG`; adoption gates
  `WI-LRH-BACKLOG-SCHEMA-AND-VIEWS`.
- `WS-PER-FILE-BACKLOG` `related_design` points at `proposals/proposed/`
  and must move with adoption.

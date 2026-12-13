---
execution_id: 2026_12_12_19_49_09_WI_LRH_STEWARD_DASHBOARD_RENDER_SELFREVIEW
prompt_id: PROMPT(AD_HOC:WI_LRH_STEWARD_DASHBOARD_RENDER_SELFREVIEW)[2026-12-12T19:49:09+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_12_03_28_35_WI_LRH_STEWARD_DASHBOARD_RENDER
pr: https://github.com/xenotaur/logical_robotics_harness/pull/905
commit: 4687c766041e37573aee415c554785b6dd32100b
created_at: 2026-12-12T19:49:09+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/905
session_transcript: claude-app:a2497955-e635-4926-9b32-6ff49051f9c4
---

# Summary

PR-mode `/lrh-self-review` of PR #905 at head 4fc703226bc5012c7f760297b211c47df0960fbd,
run from `/lrh-land` Step 5 as the substitute review signal: Copilot and
Codex review only when a PR opens, not on later pushes. A cold-context
general-purpose subagent reviewed the whole PR and the fixes in 7a60da0.

# Result

Verdict: ready to merge, no blocking findings. It fuzzed 60k mutations of
`snapshot_valid.json`; 6,205 passed the validator, and all rendered without a
crash, injected markup, an off-policy link or a broken embedded JSON. It
confirmed the three round-1 fixes.

Findings (2 non-blocking, 3 nits):

1. Non-blocking, re-verified directly: on a case-insensitive filesystem
   (the macOS default), `render Snap.json --out snap.json` passed the
   `resolve()` guard and overwrote the snapshot, exit 0 (11250 -> 29369
   bytes). Fixed: `_same_file` compares with `os.path.samefile` (device and
   inode), falling back to resolved paths; a case variant and a symlink are
   now refused with exit 2.
2. Non-blocking: the unique temporary file made the page mode 0600. Fixed:
   the temporary file is set to `0o666 & ~umask` before the rename, as an
   ordinary write (and `lrh pr-brief`) gives.
3. Nit: U+2029 escaping was untested. Fixed: the hostile string carries
   both separators, and the JSON test asserts neither survives.
4. Nit: Ready to close showed broken text when `work_remains` had only one
   of its optional fields. Fixed: "not recorded" stands in for a missing
   verdict, and the "checked" clause is dropped without a time.
5. Nit, not fixed: `linkify` drops a closing parenthesis that ends a URL
   (`.../Foo_(bar)`). No safety impact; a follow-up.

The user chose "fix first" at the gate. No further review round follows,
because what remains is a nit.

# Validation

- 7 regression tests added; 58 dashboard tests pass, including the case
  test on this case-insensitive disk (not skipped).
- `scripts/lint`, `scripts/format --check` clean; full `scripts/test` and
  `lrh validate` re-run before pushing.

# Follow-up

- `linkify` and URLs that end in a closing parenthesis (nit 5).

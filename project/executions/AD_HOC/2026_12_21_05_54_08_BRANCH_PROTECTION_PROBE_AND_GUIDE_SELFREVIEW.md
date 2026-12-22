---
execution_id: 2026_12_21_05_54_08_BRANCH_PROTECTION_PROBE_AND_GUIDE_SELFREVIEW
prompt_id: PROMPT(AD_HOC:BRANCH_PROTECTION_PROBE_AND_GUIDE_SELFREVIEW)[2026-12-21T05:54:07+00:00]
work_item: AD_HOC
status: landed
rerun_of: 2026_12_21_05_54_49_BRANCH_PROTECTION_PROBE_AND_GUIDE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/989
commit: 0fcfe49ef8782fe0e3f79977a6e56fff15e6cc75
created_at: 2026-12-21T05:54:08+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE.md
session_transcript: claude-app:ea575c0f-4b51-4e2b-9216-499cfdb514bf
---

# Summary

Diff-mode `/lrh-self-review` of the branch-protection how-to before its first
push (`/lrh-implement` Step 7.5), for `WI-LRH-BRANCH-PROTECTION-PROBE-AND-GUIDE`.
Mode: diff, report-only (no `--apply`). A cold-context `general-purpose`
subagent reviewed `git diff origin/main` (new
`docs/how-to/project-setup/branch-protection.md`, one new line in
`docs/how-to/project-setup/README.md`; 193 diff lines).

# Result

The subagent found no factual error about LRH or this repository and reported
three issues and two minor points. I fixed three before the first push; I
rejected one claim after re-checking it.

1. **Plan-availability claims "not supported by the cited pages" — rejected.**
   The reviewer's fetcher returned no availability text for three pages. I had
   read the rendered pages in the built-in browser before writing the claims,
   and each carries its own sentence: About rulesets (public repositories with
   Free; public and private with Pro, Team and Enterprise Cloud), Troubleshooting
   required status checks (the same split for protected branches), and
   Automatically merging a pull request (the same split for auto-merge). The
   claims stay and the Sources list still attributes them.
2. **Auto-merge wording overstated the effect — fixed.** The repository setting
   only makes the option available; someone with write access enables it on
   each pull request, in the web page or with `gh pr merge --auto`. The section
   now says so, and says the skills enable neither.
3. **Rename gotcha is inference — softened.** GitHub's pages do not describe
   renames. The text now says it is the writer's inference, uses "can be left
   waiting" instead of a flat "nothing reports it", and tells the reader to
   confirm on a test PR. Acceptance criterion 3 is therefore only partly met for
   that one claim: it is disclosed on the page, not cited.
4. **Minor — direct-route summary omitted the ancestry check and the
   stop-on-conflict branch — fixed.**
5. **Minor — loose-mode wording not in Sources.** It is on the Available rules
   page already listed under "strict and loose"; no change.

Top-finding re-verification (Step 4): item 1 was re-checked against the rendered
pages by direct read, and did not hold. Items 2 and 3 were re-checked against
the same pages and held.

# Validation

After the fixes: `scripts/format --check --diff` exit 0; `scripts/lint` exit 0;
`lrh validate --project-dir project` 0 errors, 1 unrelated warning
(OWNER_NOT_IN_CONTRIBUTORS on `WI-LRH-DURABLE-MANUAL-RUN-STATE`). The full test
run (`scripts/test --log`, 3127 tests, OK) was done before the three wording
fixes; the fixes touch one Markdown file only.

# Follow-up

None for this review. `pr:` and `rerun_of:` are backfilled by `/lrh-implement`
Step 9 once the PR and the primary record exist.

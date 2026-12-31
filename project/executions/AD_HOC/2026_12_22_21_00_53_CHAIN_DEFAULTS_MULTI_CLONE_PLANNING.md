---
execution_id: 2026_12_22_21_00_53_CHAIN_DEFAULTS_MULTI_CLONE_PLANNING
prompt_id: PROMPT(AD_HOC:CHAIN_DEFAULTS_MULTI_CLONE_PLANNING)[2026-11-14T01:47:36+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1005
commit: 49d92218a3b75bb849e2c4ab4d0d51be4a77263d
created_at: 2026-12-22T21:00:53+00:00
agent: claude_app
instruction_source: project/design/proposals/proposed/chain-defaults-multi-clone/00_proposal.md
session_transcript: claude-app:708f8a5c-20da-4910-bafb-fdecde18e51e
---

# Summary

Filed `PROP-CHAIN-DEFAULTS-MULTI-CLONE` and its four work items in one planning
PR, from a `/lrh-design` pass on why `skip_if_opted_in` works in only one LCATS
clone at a time. The owner chose to fix the consent ping-pong, confirmed running
chains from Antigravity, and approved the drafts and the workstream placement.

# Result

- Added the proposal and `WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER`,
  `WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING`,
  `WI-CHAIN-DEFAULTS-MACHINE-SCOPED-STORE` and `WI-CHAIN-DEFAULTS-ADOPT`.
- Listed the four in `WS-INVOCATION-AND-GATE-RESET` ahead of
  `WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME`, which now depends on the
  watched-invoker item.
- Opened PR #1005.

The approved drafts were written on 2026-11-14 in a scratch folder that was
cleared before approval, so the files were rebuilt from the session and
re-checked against `main` at `dbc9892e`. Changes from the approved text:

- The watched-invoker check can compare the directory a skill was loaded from.
  Claude Code can also run the LRH plugin copy, which is not a watched target.
- In the harness repository that check reports null instead of true, because the
  agent runs an installed copy and not the watched sources.
- The proposal states a consequence of the consent change that the draft missed:
  a collaborator's re-stamp will no longer invalidate other people's consent. It
  is accepted for now and listed as an open question.
- Offering adopt at the chain gate and keeping 20 store entries are now decided,
  as the draft proposed.
- Citations, the state-directory helper and the relation to PR #978 are updated.

# Validation

- `lrh validate`: 0 errors, 1 warning already on `main`
  (`OWNER_NOT_IN_CONTRIBUTORS` for `WI-LRH-DURABLE-MANUAL-RUN-STATE`).
- `lrh work-items readiness`: `prompt_ready: yes` with no warnings for the four
  new items and the edited dogfood item.
- `lrh work-items check-id` and `lrh proposals check-id`: all five IDs free.
- Every cited line was opened on `dbc9892e` and matches.
- The test suite was not run: the PR changes only files under `project/`.

# Follow-up

- Land PR #1005, then implement the items in list order.

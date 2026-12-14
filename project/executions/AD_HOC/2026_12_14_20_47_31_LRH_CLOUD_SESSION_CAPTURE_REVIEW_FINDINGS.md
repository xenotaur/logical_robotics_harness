---
execution_id: 2026_12_14_20_47_31_LRH_CLOUD_SESSION_CAPTURE_REVIEW_FINDINGS
prompt_id: PROMPT(AD_HOC:LRH_CLOUD_SESSION_CAPTURE_REVIEW_FINDINGS)[2026-12-14T20:47:30+00:00]
work_item: AD_HOC
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/930
commit:
created_at: 2026-12-14T20:47:31+00:00
agent: claude-code
instruction_source: 'Ad-hoc user request: revise PROP-LRH-CLOUD-SESSION-CAPTURE planning docs for the seven non-blocking findings recorded in 2026_12_12_19_51_21_LRH_CLOUD_SESSION_CAPTURE_CLOSEOUT_NOTE'
session_transcript: claude-app:5494f138-7f7c-4f79-83e0-6d0b39616c7b
---

# Summary

Follow-up to PR #863 (`PROP-LRH-CLOUD-SESSION-CAPTURE`). Its final
substitute self-review found 0 blocking and 7 non-blocking findings, which
the `/lrh-land` closeout recorded instead of halting
(`2026_12_12_19_51_21_LRH_CLOUD_SESSION_CAPTURE_CLOSEOUT_NOTE`). The user
asked to fix them before any of the seven work items is implemented. This
change revises the audit, the proposal and five work items. No code,
skill, or documentation behavior changes.

# Result

Each finding was re-checked against the live docs on 2026-12-14 before
editing:

1. **Managed settings are a second cloud channel.**
   `cloud-environments.md` (What carries over) says server-managed
   settings carry over, and `server-managed-settings.md` shows them
   setting `permissions`. The audit (§1.2, §2), the proposal (Decision 3
   facts, docs limits, open question) and the two pre-approval work items
   now say the skill grant is the only channel on a personal account, and
   that organizations can add server-managed allow rules, which LRH can
   document but not configure.
2. **`--force` ask rule.** `WI-EXPORT-ALLOWLIST-READY` now publishes the
   ask rule with a leading wildcard so it matches both the
   `lrh conversation …` form and the launcher form;
   `permission-modes.md` drops wildcard-led allow rules only. The proposal
   and `WI-PLUGIN-BUNDLED-CLI` no longer claim a prefix-scoped ask rule
   catches launcher runs.
3. **Launcher rules in the project copy.** `skills.md` says
   `${CLAUDE_PLUGIN_ROOT}` is "Substituted only in plugin skills".
   `WI-PLUGIN-BUNDLED-CLI` now strips the launcher rules from the
   `.claude/skills` copy too, keeping the `lrh conversation …` rules, with
   a new acceptance line and a test.
4. **Pinned-ref drift.** The roughly two-day bound now applies only to an
   unpinned `@main` install; a pinned tag or SHA lags until the pin is
   bumped. Audit §2, proposal Decision 1 and
   `WI-LRH-CLI-RESOLUTION-REFERENCE`.
5. **SessionEnd budget.** `hooks.md` caps only the per-hook-timeout route
   at 60 seconds; `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` has no stated
   cap. The audit, Decision 6 and `WI-EXPORT-REFRESH-AND-STALENESS` now
   say so; the hook stays rejected for teardown and container reasons.
6. **Stale audit claims.** Loading an account plugin in cloud is now
   documented (`plugins/install.md`, Cloud session tab). The "commit to
   the repo" quote now matches `cloud-environments.md`.
7. **Small edits.** The proposal's `updated_on` and fetch dates are
   current; the repeated "roughly" is gone; `WI-CLOUD-SESSION-PROBE` says
   seven facts; the proposal's Non-Goals point to
   `WI-CLAUDE-PROJECTS-SESSION-EXPORT-DESIGN` for Project cloud threads.

# Validation

- `lrh validate`: 0 errors, 1 warning (pre-existing on `main`:
  `OWNER_NOT_IN_CONTRIBUTORS` on `WI-LRH-DURABLE-MANUAL-RUN-STATE.md`).
- `lrh work-items readiness`: ready for the five edited work items.

# Follow-up

- Implementation starts with `WI-CLOUD-SESSION-PROBE`, which needs a real
  claude.ai/code cloud session.

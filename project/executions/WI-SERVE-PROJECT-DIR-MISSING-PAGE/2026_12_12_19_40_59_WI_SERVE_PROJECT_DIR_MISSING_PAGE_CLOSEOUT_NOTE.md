---
execution_id: 2026_12_12_19_40_59_WI_SERVE_PROJECT_DIR_MISSING_PAGE_CLOSEOUT_NOTE
prompt_id: PROMPT(WI-SERVE-PROJECT-DIR-MISSING-PAGE:WI_SERVE_PROJECT_DIR_MISSING_PAGE_CLOSEOUT_NOTE)[2026-12-12T19:40:59+00:00]
work_item: WI-SERVE-PROJECT-DIR-MISSING-PAGE
status: landed
rerun_of: 2026_10_22_18_17_23_WI_SERVE_PROJECT_DIR_MISSING_PAGE
pr: https://github.com/xenotaur/logical_robotics_harness/pull/850
commit: 89abb409e1f4b2b99faaff4d7b0f41a948dc9cbf
created_at: 2026-12-12T19:40:59+00:00
agent: claude_app
instruction_source: https://github.com/xenotaur/logical_robotics_harness/pull/850
session_transcript: claude-app:c94e499e-da6e-4e3f-a979-5876278e9f67
---
# Summary

Closeout note for PR #850. It implemented `WI-SERVE-PROJECT-DIR-MISSING-PAGE`
through `/lrh-execute`, which inlines `/lrh-implement` and `/lrh-land`. The
work item is now resolved.

# Result

CHAIN-NOTE: cycles=5; stops=4; gates=[execute-chain-init-live-confirm, land-chain-init-reconfirm, review-response-round1-confirm, confirm-fixes-autopilot-routine, stop-work-wording, review-response-round2-fix-now, confirm-fixes-autopilot-empty-thread, stop-work-escaping-symlink, review-response-round3-fix-now, confirm-fixes-autopilot-empty-thread, stop-work-symlink-loop-defect, review-response-round4-fix-now, confirm-fixes-autopilot-empty-thread, stop-work-docs-overclaim, review-response-round5-narrow-docs, confirm-fixes-autopilot-empty-thread, merge-and-closeout-single-ask]; friction=hosted bots review only the first push, so rounds 2-5 relied on substitute PR-mode self-reviews, and each probed deeper into symlink edge cases; the owner set a rule after round 3 that only real defects block; a symlink loop labeled NOT-A-DEFECT from a code read was reproduced and fixed; several multi-week gaps; main moved more than 300 commits and the final merge conflicted only in project/sessions/index.jsonl, which was regenerated rather than hand-merged; self_review_rounds=5; note="PR merged as 89abb409 via lrh vcs merge --merge --match-head-commit c22a1677. Round 1 fixed both first-push bot threads (Codex P2 and Copilot): a file at <repo>/project blocks init. Rounds 2-5 covered the symlink wording, the escaping-symlink containment check, the symlink-loop crash (resolve() RuntimeError mapped to unresolvable), and narrower docs for the explicit-project_dir loop. Eighteen records landed, including this note."

# Validation

`lrh validate` after closeout: 0 errors and 1 warning. The warning is
`OWNER_NOT_IN_CONTRIBUTORS` on
`work_items/resolved/WI-LRH-DURABLE-MANUAL-RUN-STATE.md`. It already exists
on `origin/main` and does not come from this PR.

# Follow-up

1. **Candidate work item: two request crashes in the `lrh serve` project
   routes.** Both happen on `main` too, and neither returns a framed error;
   the server drops the connection instead.
   - A record whose explicit `project_dir` is a symlink loop. Meta's
     `_normalize_path` raises `RuntimeError`, and serve's `except` around
     `inspect_registered_project_in_workspace` does not catch it.
   - An unreadable checkout or link target. Python 3.11's `is_dir()`
     re-raises `EACCES`.
2. **Pre-existing, documented.** An explicit `project_dir` that resolves
   outside the checkout is reported as `no_local_checkout`, and that message
   is misleading. Meta path resolution was a Non-Goal of this work item.
3. **Pre-existing.** With `project_dir` unset, a `<repo>/project` symlink to
   an existing directory outside the checkout is still served.
4. **Wording nits.** Neither is a defect.
   - For an explicit dangling `project`, the message names the resolved
     target.
   - The docs phrase "when the project directory itself is that file" is
     slightly loose for an explicit broken-symlink `project`.

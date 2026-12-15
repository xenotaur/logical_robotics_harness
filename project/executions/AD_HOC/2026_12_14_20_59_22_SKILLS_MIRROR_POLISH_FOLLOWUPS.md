---
execution_id: 2026_12_14_20_59_22_SKILLS_MIRROR_POLISH_FOLLOWUPS
prompt_id: PROMPT(AD_HOC:SKILLS_MIRROR_POLISH_FOLLOWUPS)[2026-12-14T20:27:06+00:00]
work_item: AD_HOC
status: landed
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/931
commit: 9992240e186eddae2ea83385bd17f37f9ef842b0
created_at: 2026-12-14T20:59:22+00:00
agent: claude_app
instruction_source: ad-hoc — PR 854 closeout follow-ups (optional polish from its fifth self-review) to skill-regeneration guidance
session_transcript: claude-app:a5ff4b4b-5afd-495b-9eee-87ba975572ba
---

# Summary

This PR applies the three optional polish points recorded in PR #854's
closeout note (`2026_12_14_19_56_29_SKILLS_MIRROR_WORDING_POLISH_CLOSEOUT_NOTE`,
Follow-up). The user asked to "pick them up" and approved the plan through a
question box ("Go ahead").

# Result

Following the `wording-fix-rounds-prefer-subtractive` lesson from #854, the
edits move or remove text rather than adding clauses.

1. **`lrh-create-skill` Step 6.** The many-warnings note now sits before the
   "Your own skill" and "Anything else" bullets it qualifies.
2. **`pip show lrh` dropped from that note.** It can inspect a different
   interpreter than the `lrh` on `PATH`. The note keeps only the remedy:
   rerun with `PYTHONPATH=$PWD/src`, because an `lrh` installed from a
   different checkout may render differently, and then nothing is actually
   out of sync.
3. **`CONTRIBUTING.md`.** When the preview shows many unrelated skills as
   stale, rerun with `PYTHONPATH=$PWD/src` before falling back to the
   one-skill recipe.

**Diff-mode self-review.** It found two low findings, both verified and fixed
in the second commit:

- CONTRIBUTING's rerun covered only the preview, not the forced install. It
  now says `PYTHONPATH` must be set for every command in the section.
- `lrh-review-response` `canonical-validation.md` sent readers straight to
  the recipe, skipping the new first step. It now points at CONTRIBUTING's
  section instead.

See `_SELFREVIEW`.

**Regeneration.** `lrh-create-skill` and `lrh-review-response` were
regenerated into `.claude`, `.agents` and `.gemini` with the installer, each
from a one-skill scratch source. `plugins/lrh` was re-exported.

# Validation

All runs used conda env `LrhGeminiSkillsSync` with `PYTHONPATH=$PWD/src`
(ruff 0.15.12, black 26.3.1), on a branch cut from `origin/main` `90b5e94b`.

- `scripts/format --check --diff`: clean.
- `scripts/lint`: exit 0.
- `scripts/test`: 2888 tests, OK.
- `scripts/test tests/packaging_tests/`: 57 tests, OK.
- `lrh validate`: 0 errors. Its one warning, `OWNER_NOT_IN_CONTRIBUTORS`, is
  pre-existing on main.
- `lrh chain-defaults status`: not stale.

# Follow-up

Optional, from the self-review:

- "installed from a different checkout" could read "from elsewhere (another
  checkout or an older release)".

Left as is, per the subtractive preference.

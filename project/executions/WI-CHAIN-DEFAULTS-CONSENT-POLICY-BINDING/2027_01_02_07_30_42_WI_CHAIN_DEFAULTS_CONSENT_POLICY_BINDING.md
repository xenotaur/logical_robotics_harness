---
execution_id: 2027_01_02_07_30_42_WI_CHAIN_DEFAULTS_CONSENT_POLICY_BINDING
prompt_id: PROMPT(WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING:WI_CHAIN_DEFAULTS_CONSENT_POLICY_BINDING)[2027-01-01T22:57:26+00:00]
work_item: WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING
status: in_progress
rerun_of:
pr: https://github.com/xenotaur/logical_robotics_harness/pull/1047
commit:
created_at: 2027-01-02T07:30:42+00:00
agent: claude_app
instruction_source: project/work_items/proposed/WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING.md
session_transcript: claude-app:708f8a5c-20da-4910-bafb-fdecde18e51e
---

# Summary

Bind `skip_if_opted_in` consent to the chain-defaults policy values instead of
the profile's git blob hash, so a re-stamp no longer cancels it.

# Result

- Consent is the SHA-256 of the loaded profile without `confirmed_commit` and
  `confirmed_at`, stored as `lrh.chainDefaults.skipConsentPolicyHash`. The old
  key never counts; `status` reports it and says one regrant is needed.
- Added `lrh chain-defaults grant-consent`. The skills use it instead of hashing
  the file, and their CLI preflight requires it.
- Added `DEC-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING`, with the accepted
  consequence and the revisit condition. Corrected the blob clause in
  `DEC-GATE-POLICY-CASCADE` and the adopted `lrh-gate-policy` proposal.
- Updated the CLI reference and rendered the skills for every target.

# Validation

- `scripts/version tools`: run in the LRH environment.
- `scripts/format --check --diff`, `scripts/lint`: exit 0.
- `scripts/test`, in parallel shards: 3,474 run, 3,474 discovered, 0 failures.
- `lrh validate`: 0 errors, 1 unrelated warning.
- `lrh chain-defaults status`: shows `legacy_hash_present` and `valid: false` in
  this clone, as intended.
- `git grep` for `skipConsentHash` and `hash-object` in `src/lrh` and `docs`:
  only intentional references to the earlier key.
- `lrh skills check --target all --local`: no modified or missing copies.

# Follow-up

- Each clone that used skip consent needs one regrant.
- Gate regions changed, so this repository reads stale once after the merge.
- Planning files outside this change still describe the old regrant rule; see
  the self-review record.

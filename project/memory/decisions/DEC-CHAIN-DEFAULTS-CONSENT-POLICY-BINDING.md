---
id: DEC-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING
---

# Skip Consent Binds to the Chain-Defaults Policy Values, Not to the File

Status: accepted
Date: 2027-01-02

## Summary

Consent for `chain_init_confirmation: skip_if_opted_in` is bound to the policy
values in `project/config/chain-defaults.yaml`: every field except the
confirmation stamp (`confirmed_commit` and `confirmed_at`). It is no longer
bound to the file's git blob hash, so a re-stamp keeps consent valid.

## Context

- `DEC-CHAIN-INIT-SKIP-CONSENT` requires consent to be bound to the specific
  condition values it was granted against. The implementation stored the git
  blob hash of the whole profile, which also covers the stamp and comments.
- A re-stamp records that a human re-confirmed the gates. Under the blob
  binding it also cancelled consent in every clone, although no policy value had
  changed. With several clones, each re-stamp made every other clone ask again.
- `chain-defaults-multi-clone` Decision 1 chose the binding recorded here.

## Decision

1. **The consent record is a hash of the policy values.** It is the SHA-256 of
   the YAML-loaded profile without `confirmed_commit` and `confirmed_at`,
   serialized as JSON with sorted keys. Every other field counts, including one
   the CLI does not know about.
2. **It is stored under a new local git-config key,**
   `lrh.chainDefaults.skipConsentPolicyHash`. The earlier
   `lrh.chainDefaults.skipConsentHash` never makes consent valid and is not
   converted, so each clone that used it needs one regrant.
3. **The CLI grants and checks it:** `lrh chain-defaults grant-consent` and
   `lrh chain-defaults status`. Skills do not compute the hash themselves.

The other requirements of `DEC-CHAIN-INIT-SKIP-CONSENT` are unchanged: two
separate affirmative actions, user-local storage, and the special-conditions
check. So is `DEC-GATE-POLICY-CASCADE` Decision 4's evidence requirement, except
that its consent clause now names the policy values.

## Rationale

- Consent answers whether chains may skip asking about these policy values. A
  re-stamp does not change that answer.
- Changed gate text is a separate question with its own guard. The staleness
  check forces `always_confirm` until a live confirmation clears it.
- Hashing unknown fields fails safe: a policy field added later invalidates
  consent until the user grants it again.

## Alternatives considered

1. **Keep the blob binding.** Every re-stamp anywhere cancels consent in every
   clone.
2. **Bind only the two condition strings.** A change to `confirm_fixes_batch`
   would then leave consent valid.

## Accepted consequence

The staleness stamp is shared through git. When a collaborator re-confirms
changed git-tracked gate text, staleness clears for everyone who has that
commit. Before this decision, the same re-stamp also cancelled everyone's
consent. Now other people's consent stays valid, so their chains can skip the
question without their having seen the changed gate text.

This is accepted while only the repository owner runs chains. User-scope
installed skills are not affected, because their fingerprint baseline is never
shared through git.

## Revisit condition

Revisit when a second person starts running chains in a repository that uses
`skip_if_opted_in`. Options include adding the stamp's author, or a per-person
acknowledgement of each re-stamp, to the consent check.

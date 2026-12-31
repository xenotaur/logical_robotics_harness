---
id: PROP-CHAIN-DEFAULTS-MULTI-CLONE
type: design_proposal
title: "Chain-defaults skip mode across multiple clones and agents"
status: proposed
implementation_status: not_started
created_on: 2026-12-22
updated_on: 2026-12-22
related_design:
  - project/memory/decisions/DEC-CHAIN-INIT-SKIP-CONSENT.md
  - project/memory/decisions/DEC-GATE-POLICY-CASCADE.md
  - project/design/proposals/adopted/lrh-chain-defaults/00_proposal.md
  - project/design/proposals/adopted/lrh-gate-policy/00_proposal.md
  - project/work_items/resolved/WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS.md
  - src/lrh/skills/_shared/chain-defaults.md
implemented_by: []
evidence: []
supersedes: []
superseded_by: null
parent: null
---

# Chain-Defaults Skip Mode Across Multiple Clones and Agents

## Summary

`chain_init_confirmation: skip_if_opted_in` works for at most one clone of a
client repository at a time, and it can be taken by an agent whose installed
gate text nobody confirmed. This proposal makes four decisions:

1. Skip consent binds to the **policy values** in
   `project/config/chain-defaults.yaml`, not to the file's blob hash. This
   amends `DEC-GATE-POLICY-CASCADE` Decision 4.
2. User-scope installed-target fingerprints move to a **machine-scoped** store
   holding **one entry per stamp**.
3. A separately confirmed **adopt** step records the current machine's baseline
   against the existing committed stamp, without writing shared state.
4. Skip mode also requires the **invoking agent's skill installation to be
   watched**.

## Background / Motivation

`WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS` (PR #783) made `skip_if_opted_in`
reachable in client repositories. A `/lrh-config-gates` run in LCATS on
2026-10-27 then showed its limits.

**The stamp is shared; everything checked against it is per clone.** The
`confirmed_commit`/`confirmed_at` stamp is committed. The fingerprint store
lives in the clone's git common dir and holds a single stamp
(`fingerprint_store_path`, `src/lrh/gate_staleness.py:672`; `FingerprintStore`,
`:693`). Consent is per clone and bound to the profile's blob hash
(`DEC-GATE-POLICY-CASCADE.md:57`). So a re-stamp in one clone makes every other
clone's store mismatch and every other clone's consent invalid. Re-confirming in
a second clone breaks the first, and only the clone that re-confirmed last can
use skip mode.

**The baseline is stored per clone, but the files are not.** Clones on one
machine read the same `~/.claude/skills`, `~/.agents/skills`, and
`~/.gemini/config/plugins/lrh/skills`, so their fingerprints are identical.

**Consent is re-granted when nothing consented to has changed.**
`DEC-CHAIN-INIT-SKIP-CONSENT.md:89` bound consent to the condition *values*. The
whole-file binding came later, and its re-stamp side effect was never argued
for. The owner has decided not to accept this ping-pong.

**An unwatched agent can skip.** Only targets configured in
`project/agent_skills.yaml` are watched. `describe_watch_coverage`
(`src/lrh/gate_staleness.py:566`) reports installations that are present but
unwatched, and nothing acts on that. The owner runs chains from Antigravity,
which LCATS does not watch. A chain started there, in a clone with valid
consent, runs gate text that nobody confirmed.

The owner's LCATS clones are on one machine today. A cloud session is another
machine, and collaborators may start agentic work later.

## Prior Art Check

### Duplication search
- In-repo: No existing implementation found. Related:
  `describe_watch_coverage` reports the watch gap without closing it, and
  `xdg_state_path` (`src/lrh/meta/paths.py:44`) already resolves the LRH state
  directory, so reuse it.
- Sibling repos: None identified. LCATS is the affected client, not an
  implementation.
- External libraries: None identified.
- Recommendation: Proceed

### Demand search
- Work items: Found: `WI-CHAIN-DEFAULTS-RECORD-FINGERPRINTS` (resolved), which
  deferred the consent-binding change as a Non-Goal. Related, not a duplicate:
  `WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT` (PR #978, filed as
  blocked), which changes *what* is hashed. This proposal changes where hashes
  are stored and what they are compared with.
- Proposals: None found.
- Backlog: No matching entries.
- Recommendation: No action

## Design Decisions

### Decision 1: Skip consent binds to policy values, not the file blob

Options considered:
- Keep the blob binding: every re-stamp anywhere invalidates consent in every
  clone.
- Bind only the two condition strings, as
  `DEC-CHAIN-INIT-SKIP-CONSENT` first did: a change to
  `confirm_fixes_batch` would no longer invalidate consent.
- Bind every field of the profile except the stamp.

**Chosen: every field except the stamp.** The consent record is a SHA-256 of the
YAML-loaded profile with `confirmed_commit` and `confirmed_at` removed,
serialized with sorted keys. Re-stamps and comment edits leave consent valid;
any policy change invalidates it.

- It is stored under a new git-config key,
  `lrh.chainDefaults.skipConsentPolicyHash`. The old `skipConsentHash` is
  ignored, so each clone needs one regrant.
- It is granted and checked by the CLI (`lrh chain-defaults grant-consent` and
  `status`), which replaces the `git hash-object` snippets in the skills.

Gate-text drift stays guarded by the separate staleness check, which forces
`always_confirm` until a live confirmation clears it. Consent answers a
different question: may chains skip asking about *these policy values*?

**Accepted consequence.** Today a re-stamp by anyone also forces every clone to
re-grant. After this change, a collaborator who re-confirms changed git-tracked
gate text clears that staleness for everyone, and other people's consent stays
valid, so they can skip without having seen the change. Only the owner runs
chains today, so this is accepted now; see Open Questions for when to revisit
it. User-scope installs are unaffected: they still need a baseline on each
machine.

### Decision 2: Machine-scoped store with one entry per stamp

Options considered:
- Per-clone store (today): clones break each other.
- Committed store: the contents describe one machine, so it would be wrong
  everywhere else.
- Move the stamp itself into per-clone git config: loses the shared record of
  confirmation and makes git-tracked staleness per clone.
- Machine-scoped store keyed by stamp.

**Chosen: machine-scoped, keyed by stamp.** The store moves to
`$XDG_STATE_HOME/lrh/chain-defaults-fingerprints.json` (default
`~/.local/state/lrh/`), following the XDG Base Directory Specification's state
directory. Entries are keyed by `<full-commit>@<canonical-confirmed_at>` and
pruned to the 20 most recent.

A checkout accepts only the entry for its own profile's stamp, so an entry
written for a stamp that was never committed is still never matched. Once one
clone re-stamps, other clones on that machine read fresh as soon as they carry
the new profile, and branches with different stamps can be fresh side by side.

### Decision 3: Adopt records a machine baseline without a shared write

A different machine has no entry for the committed stamp, and a local reinstall
changes installed content. Options considered:
- Re-stamp in both cases (today): rewrites shared state for a local event and
  makes every other machine stale.
- Accept the baseline automatically on first use: nobody confirms it.
- A separately confirmed adopt.

**Chosen: adopt.** `lrh chain-defaults adopt [--dry-run | --expect-digest
<digest>]` records this machine's fingerprints against the **existing** stamp,
after a live confirmation that shows the same payload as a re-stamp. It never
writes the profile or consent.

It is allowed only when every stale entry is a user-scope target. If any
git-tracked target is stale it refuses, because a repository-wide change still
needs a shared re-stamp. Adopt becomes a third sanctioned clearing point, beside
the chain gate and `/lrh-config-gates` Step 3b. The rule is that shared state
changes only when shared content changed.

### Decision 4: Skip requires the invoking installation to be watched

Options considered:
- Report only (today): leaves the hole.
- Watch every detected installation: any leftover install would block skip, and
  `project/agent_skills.yaml` would no longer decide what is watched.
- Require the invoking installation to be watched.

**Chosen: require the invoking installation to be watched.**
`human_initiated_invocation_evidence` gains this condition. If it is not met,
the run uses `always_confirm` and names the unwatched installation. The CLI
computes it (`status --invoker`), and compares the directory the skill was
actually loaded from when the agent knows it. That matters because one agent can
have several copies: Claude Code can run LRH skills from `~/.claude/skills` or
from the LRH plugin (`plugins/lrh/`), and only the first is a watchable target.

In the harness repository the watched files are the sources, not an
installation, so the check reports null there and skip eligibility is unchanged.

`/lrh-config-gates` also offers, as its own confirm, to bring an unwatched
target under watch through `/lrh-config-skills`.

## Non-Goals

- Does not change what counts as stale, the GATE-DEFINITION marker model, or
  `closeout_with_merge`.
- Does not change what content is hashed; that is
  `WI-GATE-STALENESS-MARKER-SCOPED-FINGERPRINT` (PR #978).
- Does not record fingerprints outside a live confirmation that shows the
  payload.
- Does not share fingerprints between machines, or commit them.
- Does not auto-watch installations that `project/agent_skills.yaml` does not
  configure.
- Does not make the LRH Claude plugin a watchable install target.

## Implementation Plan

Four work items under `WS-INVOCATION-AND-GATE-RESET`, each its own PR, in this
order:

1. `WI-CHAIN-SKIP-REQUIRES-WATCHED-INVOKER`: Decision 4. First, because it is
   the only gap that can skip a confirmation that should have happened.
2. `WI-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING`: Decision 1, including the
   decision record.
3. `WI-CHAIN-DEFAULTS-MACHINE-SCOPED-STORE`: Decision 2.
4. `WI-CHAIN-DEFAULTS-ADOPT`: Decision 3. Depends on 2 and 3.

`WI-INVOCATION-GATE-RESET-DOGFOOD-RESUME` depends on item 1 only.

## Open Questions

- When a collaborator starts running chains, should their re-confirmation of
  git-tracked gate text still clear staleness for everyone (Decision 1)? One
  option is to add the stamp's author, or a per-person acknowledgement, to the
  consent check. Not needed while one person runs chains.

---
resolution: completed
blocked_reason: null
blocked: false
id: WI-LRH-CONSOLE-SESSION-LINK-RENDER
title: "Show execution-record session links on the work-item page and verify a real Console click"
type: deliverable
status: resolved
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams:
  - WS-LRH-SESSION-DEEP-LINKING
related_design:
  - docs/conversations/session_deep_links.md
  - docs/reference/desktop-server-protocol.md
depends_on:
  - WI-LRH-SESSION-DEEPLINK-HELPER
  - WI-LRH-CONSOLE-DEEPLINK-HANDOFF
blocked_by: []
expected_actions:
  - edit_file
  - create_file
  - run_tests
  - write_docs
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - add_tauri_capability
  - loosen_validate_url
  - export_transcript_content
  - print_transcript_text
acceptance:
  - "The project work-item page (/project/<project_id>/work-items/<WI-ID>) lists that work item's execution records read-only (execution id, status, PR link, short commit, session pointer), loaded with the existing prompt_workflow_records.load_execution_records, with no new write path; a record belongs to the item when (a) its work_item is the item's id, (b) the final path segment of its instruction_source is the item's file name (<WI-ID>.md, so a record that still says proposed/ matches after the item moves to resolved/), or (c) its rerun_of is the execution id of a record matched by (a) or (b) (one level, not transitive)"
  - "A session pointer renders as an <a href> only when lrh.conversations.deeplink.link_for returns a link; pending, none, antigravity-app:, unknown and malformed pointers render as escaped plain text with no link; the link is derived at display time and never stored"
  - "Serve's Content-Security-Policy, X-Frame-Options and escaping are unchanged; the PR value renders as a link only when it is a valid http or https URL with a host and no credentials (otherwise escaped plain text); and tests show hostile session_transcript and pr values (markup, quotes, javascript:, data:, embedded credentials) are escaped or shown as plain text, never emitted as markup or as a navigable non-http(s) link"
  - "A real click check is recorded as evidence: the branch's Console app is bundled and launched against a fixture project, the owner clicks the rendered link and the vendor app opens; a non-allowlisted pointer in the same fixture is checked to be plain text with no anchor (in the page and its HTML), because the shell's refusal of other schemes is covered by the Rust tests merged in PR #833 and plain text offers nothing to click"
  - "The docs record that Rust's Url::parse also strips surrounding whitespace and embedded tab, CR and LF (so a padded link validates in Rust while the Python helper rejects the raw text), and Server Details labels the last handoff as a link handoff rather than a browser handoff"
  - "lrh validate reports 0 errors and the Python and desktop test, lint and format checks pass"
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
artifacts_expected:
  - src/lrh/serve.py
  - src/lrh/prompt_workflow_sessions.py
  - tests/cli_tests/serve_test.py
  - apps/desktop/ui/settings.js
  - docs/conversations/session_deep_links.md
  - docs/reference/desktop-server-protocol.md
  - src/lrh/conversations/README.md
  - src/lrh/conversations/deeplink.py
  - project/evidence/
---

# WI-LRH-CONSOLE-SESSION-LINK-RENDER: Show session links on the work-item page and verify a real click

## Summary

Add a read-only "Execution records" section to the project work-item page that renders each
record's session pointer as a deep link, and use it to run the real click check that closes
`WS-LRH-SESSION-DEEP-LINKING`'s exit criterion 4.

## Problem / Context

The Console shell can open allowlisted `claude://` and `codex://` links (PR #833), but no page
renders one, so a real click has never happened. Serve does not show execution records at all:
the work-item detail page (`render_project_work_item_page`, `serve.py:2467`) shows readiness
data only, and nothing mentions `session_transcript`. This item adds the section, links pointers
with `link_for` (PR #822) at display time, and records the click. It follows from the closeout
note of PR #833.

### Duplication search
- In-repo: No existing implementation found (no Serve or UI code references session_transcript or session links). Related: src/lrh/serve.py (work-item page), src/lrh/conversations/deeplink.py
- Sibling repos: None identified
- External libraries: None identified
- Recommendation: Proceed

### Demand search
- Work items: Found: WI-LRH-CONSOLE-DEEPLINK-HANDOFF — "Add an allowlisted session deep-link handoff to the LRH Console shell" (its non-goals explicitly defer rendering to this item)
- Proposals: None found
- Backlog: No matching entries
- Recommendation: No action

## Scope

- A read-only execution-records section on the project work-item page.
- Display-time linking of session pointers, with plain text for everything without a link.
- A recorded real click check, with the two small related corrections below.

## Required Changes

1. In `src/lrh/serve.py`, add an "Execution records" section to `render_project_work_item_page`. Load records with `lrh.prompt_workflow_records.load_execution_records`, keep a record when (a) its `work_item` is this item's id, (b) the final path segment of its `instruction_source` equals this item's file name (`<WI-ID>.md`) -- compared by file name rather than full path because closeout moves a work item from `proposed/` to `resolved/` and never rewrites existing records, so the creation record keeps pointing at `proposed/...` -- or (c) its `rerun_of` is the `execution_id` of a record matched by (a) or (b), one level only and not transitive (the review, confirm, self-review and closeout-note records, which point at the implementation's primary record in (a) or, for a planning PR such as the one that created this item, at the creation record in (b)), ordered by `created_at`. Show execution id, status, PR, short commit and session pointer. The PR renders as an `<a href>` only when the value parses as an `http` or `https` URL with a host and no credentials, and otherwise as escaped plain text, because escaping alone does not make an untrusted `pr:` value safe to use as an `href`. Everything is `html.escape`d; no new route, write path or cache beyond what the page already uses.
2. Resolve each record's pointers through a small public helper in `src/lrh/prompt_workflow_sessions.py` (expose the existing sequence-aware parsing rather than importing its private `_session_transcript_values`), then call `link_for`; emit an `<a href>` only when it returns a link, otherwise escaped plain text.
3. Tests in `tests/cli_tests/serve_test.py`: a record with a Claude pointer and one with a Codex pointer render links; `pending`, `none`, `antigravity-app:`, an unknown scheme and a malformed value render as plain text with no link; records are selected by each of the three membership rules, including a review record whose `rerun_of` points at the creation record (set (b)) and one whose `rerun_of` points at a primary record (set (a)); a resolved item (file under `resolved/`) still matches a creation record whose `instruction_source` says `proposed/`; a record two `rerun_of` hops away (it points at a record that is itself matched only by (c)) is not shown; and an unrelated record is not shown; a hostile `session_transcript` value (quotes, angle brackets, `javascript:`) is escaped; a hostile `pr:` value (`javascript:`, `data:`, `http://user:pw@host/`, markup) renders as plain text with no anchor while a normal https PR URL renders as a link; the CSP and `X-Frame-Options` headers are unchanged.
4. Real click check: bundle the branch's Console (`apps/desktop/scripts/run bundle`), launch it against a fixture project containing a work item and an execution record whose pointer is a real, openable `claude-app:` pointer (`launch --workspace <fixture>`), have the owner click the link and confirm the app opens. In the same fixture include a record with a non-allowlisted pointer (for example `antigravity-app:<uuid>`) and confirm, in the page and its HTML, that it is plain text with no anchor; do not try to click a refused link, because nothing is rendered to click and the shell's refusal of other schemes is covered by the Rust tests from PR #833. Record the result in a new note under `project/evidence/`.
5. Documentation: add to `docs/reference/desktop-server-protocol.md`, `docs/conversations/session_deep_links.md`, `src/lrh/conversations/README.md` and the `deeplink.py` docstring that `Url::parse` also strips leading and trailing whitespace and embedded tab, CR and LF.
6. In `apps/desktop/ui/settings.js`, relabel "Last browser handoff" (a session link now reports `vendor_app`) as a link handoff, without changing the `Opened` enum, and check no test pins the old label.

## Non-Goals

- No new Tauri capability, and no change to `validate_url`, `is_external_link` or the routes in `session_links.json`.
- No thread abstraction, and no change to `/lrh-implement` to register links early.
- No Claude CLI or cloud-session links.
- Do not store links in records; derive them at display time.

## Acceptance Criteria

- The work-item page lists the item's execution records read-only, loaded with the existing loader, selected by the three membership rules in Required Changes.
- A pointer is a link only when `link_for` returns one; every other value is escaped plain text.
- Serve's CSP, `X-Frame-Options` and escaping are unchanged, the PR link is emitted only for a valid http or https URL, and there are hostile-value tests for both the session pointer and the PR value.
- The real click check is recorded: the owner clicks and the app opens, and a non-allowlisted pointer is shown to be plain text with no anchor.
- The whitespace/control-character difference is documented and the handoff label is corrected.
- `lrh validate` reports 0 errors, and Python and desktop checks pass.

## Validation

- `scripts/version tools` (run first; continue only if the Black and Ruff versions match the repository's)
- `lrh validate`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `apps/desktop/scripts/run fmt --check`
- `apps/desktop/scripts/run lint`
- `apps/desktop/scripts/run test`

## Risk Notes

- Record membership is decided: the three rules in Required Changes ((a) work_item equals the id, (b) the instruction_source file name equals the item's file name, (c) rerun_of points at a record matched by (a) or (b), one level only). The implementation run's primary record sets work_item to this item's id (`/lrh-implement` records it with `--work-item <WI-ID>`), so it matches (a), and its review, confirm and self-review records point at it through rerun_of and match (c); an AD_HOC record with no link to the item is deliberately not shown. If another record kind ever needs to appear, extend the rule and its test together.
- The refusal path is deliberately not click-tested here: a non-allowlisted pointer renders as plain text, so there is nothing to click. Its safety rests on the Rust tests from PR #833 and on the page test that no anchor is emitted.
- The click check needs a branch build of the app. The owner cannot build PR branches, so the assistant bundles and launches it and asks the owner to click.
- This planning PR takes the base-slug branch, so the implementation run needs a `-impl` suffix; set `rerun_of` on its review and confirm records directly.

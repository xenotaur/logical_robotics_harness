---
resolution: null
blocked_reason: "Open decision: whether the GitHub Release carries release notes (generated or hand-written) or only the assets"
blocked: true
id: WI-SKILLS-CHATGPT-RELEASE-BUNDLES
title: 'Publish ChatGPT skill bundles as GitHub Release assets on each LRH release'
type: deliverable
status: proposed
owner: anthony
contributors:
  - anthony
assigned_agents: []
related_focus: []
related_roadmap: []
related_workstreams: []
related_design:
  - project/design/proposals/adopted/tag-push-pypi-publishing/00_proposal.md
  - project/design/proposals/adopted/lrh-skills-target-aware-install/00_proposal.md
depends_on: []
blocked_by: []
expected_actions:
  - create_file
  - edit_file
  - modify_ci_pipeline
  - run_tests
  - write_docs
  - create_pr
forbidden_actions:
  - force_push
  - delete_branch
  - merge_pr
  - publish_package
  - push_release_tag
  - commit_chatgpt_bundles_to_repo
  - implement_openai_api_skill_sync
acceptance:
  - 'On a vX.Y.Z tag push, the release workflow exports ChatGPT bundles from the tagged source in the build job, before any PyPI publish, and fails the release if the export fails'
  - 'After a successful PyPI publish, the workflow creates a GitHub Release for the tag with the per-skill ZIPs, one combined lrh-chatgpt-skills-vX.Y.Z.zip, and a SHA256SUMS file attached'
  - 'Release assets contain the default export set only; manual-only skills are not attached'
  - 'testpypi-rehearsal.yml rehearses the release step on the same tag: it creates a draft GitHub Release through the same script as the real job, checks the uploaded assets against SHA256SUMS, and deletes only the draft that run created, never the tag, a published release, or a draft it did not create'
  - 'The combined archive and checksum file are built by a script that is covered by tests and can be run locally'
  - 'docs/how-to/run-a-release.md describes and verifies the new step, and docs/how-to/use-lrh-with-agent-assistants.md §4 offers downloading bundles from the release, says which releases have them, and keeps lrh skills export for custom or manual-only sets'
  - 'The first real release after merge is rehearsed before its PyPI approval, then checked and recorded: the rehearsal passed and left no draft, the GitHub Release exists, its assets match the checksums, and one downloaded bundle uploads to ChatGPT. The work item stays open until this is recorded'
  - 'scripts/format --check --diff, scripts/lint, scripts/test, scripts/check-workflows, and lrh validate complete successfully'
required_evidence:
  - manual_review
  - lrh_validate
  - test_output
  - validation_output
artifacts_expected:
  - .github/workflows/release.yml
  - .github/workflows/testpypi-rehearsal.yml
  - 'scripts/<chatgpt-release-bundle script>'
  - 'scripts/<github-release script>'
  - 'tests/<tests for those scripts>'
  - docs/how-to/run-a-release.md
  - docs/how-to/use-lrh-with-agent-assistants.md
  - 'project/executions/WI-SKILLS-CHATGPT-RELEASE-BUNDLES/<implementation-execution-record>.md'
  - 'project/executions/WI-SKILLS-CHATGPT-RELEASE-BUNDLES/<first-release-check-record>.md'
---

# Publish ChatGPT skill bundles as GitHub Release assets on each LRH release

## Summary

Make every LRH release publish ready-to-upload ChatGPT skill bundles as GitHub
Release assets, so a ChatGPT user can download them without installing LRH
or running `lrh skills export` themselves.

## Problem / Context

`lrh skills export --target chatgpt` (`WI-SKILLS-CHATGPT-EXPORT`, PR #747)
produces one deterministic ZIP per skill. Today nothing saves them: no bundle
is committed, `dist/` is gitignored, and the end user has to install LRH, run
the export, and upload each ZIP (`docs/how-to/use-lrh-with-agent-assistants.md`
§4).

The release workflow (`.github/workflows/release.yml`) runs on a `vX.Y.Z` tag
push. It builds and smoke-tests the wheel, keeps `dist/*` as a 30-day workflow
artifact, and publishes to PyPI, with `contents: read` permission. The
repository has tags `v0.2.2`–`v0.2.4` but no GitHub Releases.
`PROP-TAG-PUSH-PYPI-PUBLISHING` lists "whether release artifacts attach to
GitHub Releases" as an open choice (§12), and this item settles it for the
ChatGPT bundles.

`WI-SKILLS-CHATGPT-EXPORT` deliberately forbade
`implement_openai_plugin_distribution`. Publishing bundles as release assets
is a new, explicit decision to distribute them through GitHub, not OpenAI.

Committing the ZIPs to the repository, the way the Claude plugin tree is
committed (`WI-SKILLS-CLAUDE-PLUGIN-EXPORT`), was considered and rejected for
two reasons. The ZIPs are binary, so every skill change would churn git
history. And the export promises identical bytes only on the same machine
and toolchain, so a committed-tree drift test could fail across machines.

### Duplication search
- In-repo: No existing implementation found. `src/lrh/skills/exporter.py`
  produces the bundles; nothing publishes them. No workflow or script uses
  `gh release`.
- Sibling repos: None identified
- External libraries: None needed; GitHub's own release tooling (`gh release`
  or an equivalent action) covers publishing
- Recommendation: Proceed

### Demand search
- Work items: None found
- Proposals: Found: `PROP-TAG-PUSH-PYPI-PUBLISHING` §12, "whether release
  artifacts attach to GitHub Releases" (open choice; this item resolves it
  for ChatGPT bundles only)
- Backlog: No matching entries
- Recommendation: No action; reference the proposal's open choice in the
  implementation record

## Scope

- Export ChatGPT bundles from the tagged source during the release, and fail
  the release before PyPI if the export fails.
- Create a GitHub Release per tag, after PyPI succeeds, with the bundles,
  a combined archive, and checksums attached.
- Rehearse that step with a draft GitHub Release in the TestPyPI rehearsal
  workflow, before the PyPI deployment is approved.
- Document the step for maintainers and the download path for users.

## Required Changes

1. In `.github/workflows/release.yml`'s `build-check-smoke` job, run
   `lrh skills export --target chatgpt --out <dir>` from the tagged source.
   Then build the combined archive and checksums, and upload them as their own
   workflow artifact, with a different name from the `dist/*` one. Keep
   `<dir>` and everything built from it outside the checkout, for example
   under `$RUNNER_TEMP`: `publish-pypi` uploads everything in the `dist/*`
   artifact, and `scripts/version verify` fails if the checkout is not clean.
2. Add a script under `scripts/` that, given an export directory and a tag,
   writes `lrh-chatgpt-skills-<tag>.zip` (the per-skill ZIPs) and a
   `SHA256SUMS` covering every asset. Add tests for it under `tests/`.
3. Add a job after `publish-pypi` with `contents: write` only. It creates the
   GitHub Release for the tag and attaches the per-skill ZIPs, the combined
   archive, and `SHA256SUMS`. It must not run if PyPI publishing failed, and
   must fail clearly if a release for the tag already exists, including a
   draft. Put the release creation in a script under `scripts/` with a draft
   mode, so the rehearsal in step 4 runs the same code. Test its argument
   handling and failure paths without contacting GitHub.
4. In `.github/workflows/testpypi-rehearsal.yml`, build the same assets in
   `build-check-smoke`, and add a job with `contents: write` only that:
   - creates a draft GitHub Release for the tag through the script from step 3;
   - downloads the draft's assets and checks them against `SHA256SUMS`;
   - deletes the draft that this run created, even if an earlier step failed.

   Delete by the release ID recorded when this run created the draft, and only
   while it is still a draft. Never look the release up by tag for deletion:
   `gh release delete <tag>` also deletes a published release. If creation was
   refused because a release or draft already exists, delete nothing, fail, and
   leave it for the maintainer. Never delete the tag. Put the cleanup in the
   tested script, and cover the refused, already-published and
   failed-partway cases.

   The job needs `build-check-smoke` but not `publish-testpypi`. TestPyPI
   refuses a version it already has, and that must not stop a repeat
   rehearsal of the release step.
5. Update `docs/how-to/run-a-release.md`: what the new jobs do, the
   permissions they need, and how to verify the release and its checksums
   after a tag push. Add the draft rehearsal to "Rehearse-then-approve
   sequencing", including a check that no draft is left before approving the
   `pypi` deployment.
6. Update `docs/how-to/use-lrh-with-agent-assistants.md` §4. Add "download
   the bundles from the latest GitHub Release" as the default path, keep
   `lrh skills export` for custom or manual-only sets, and note that release
   bundles match the PyPI version. Say which release is the first to have
   bundles ("releases after `vX.Y.Z`", the latest tag when the PR is written),
   and give `lrh skills export` as the route until then.
7. For the first real release that includes this change, run the rehearsal
   before approving the `pypi` deployment. Afterwards, record in a new
   execution record for this work item that the rehearsal passed and left no
   draft, the release exists, its assets match `SHA256SUMS`, and one
   downloaded bundle uploads to ChatGPT. A maintainer cuts that release, after
   the implementation PR merges. Do not resolve this work item when that PR
   merges; it stays open until this check is recorded.

## Non-Goals

- Do not commit ChatGPT bundles to the repository.
- Do not attach manual-only skills to the release; users who want them can
  still run `lrh skills export --skill`.
- Do not publish to OpenAI or sync skills through any OpenAI API.
- Do not attach wheels, sdists, or the Claude plugin tree to the GitHub
  Release in this item.
- Do not change the release trigger, tag format, or PyPI publishing steps
  beyond adding the export and the release job.
- Do not change how `testpypi-rehearsal.yml` is triggered or publishes to
  TestPyPI.
- Do not cut a release as part of implementing this item.

## Acceptance Criteria

- On a `vX.Y.Z` tag push, the release workflow exports ChatGPT bundles from
  the tagged source in the build job, before any PyPI publish. A failed
  export fails the release.
- After a successful PyPI publish, the workflow creates a GitHub Release for
  the tag. It attaches the per-skill ZIPs, one combined
  `lrh-chatgpt-skills-vX.Y.Z.zip`, and a `SHA256SUMS` file.
- Release assets contain the default export set only. Manual-only skills are
  not attached.
- `testpypi-rehearsal.yml` rehearses the release step on the same tag. It
  creates a draft GitHub Release through the same script as the real job,
  checks the uploaded assets against `SHA256SUMS`, and deletes only the draft
  that run created. It never deletes the tag, a published release, or a draft
  it did not create.
- A script builds the combined archive and checksum file. It is covered by
  tests and can be run locally.
- `docs/how-to/run-a-release.md` describes and verifies the new step.
  `docs/how-to/use-lrh-with-agent-assistants.md` §4 offers downloading
  bundles from the release, says which releases have them, and keeps
  `lrh skills export` for custom or manual-only sets.
- The first real release after merge is rehearsed before its PyPI approval,
  then checked and recorded: the rehearsal passed and left no draft, the
  GitHub Release exists, its assets match the checksums, and one downloaded
  bundle uploads to ChatGPT. The work item stays open until this is recorded.
- `scripts/format --check --diff`, `scripts/lint`, `scripts/test`,
  `scripts/check-workflows`, and `lrh validate` complete successfully.

## Validation

- `scripts/version tools`
- `scripts/format --check --diff`
- `scripts/lint`
- `scripts/test`
- `scripts/check-workflows`
- `lrh validate`
- `lrh skills export --target chatgpt --source current-repo --out <tmpdir>`, then run the new script on `<tmpdir>` and check the combined archive and `SHA256SUMS`

## Open Questions

- Should the GitHub Release carry release notes, generated or hand-written,
  or only the assets?

## Risk Notes

- The release job and its rehearsal are the first workflow jobs with
  `contents: write`. Scope the permission to those two jobs.
- Publishing happens after PyPI succeeds. If the release job then fails,
  PyPI has the version but GitHub has no release. `run-a-release.md` should
  say how to re-run or create the release by hand.
- `scripts/check-workflows` checks YAML syntax only, and no pull request check
  runs the new jobs. The rehearsal can only be dispatched on a tag that
  already contains it, and pushing that tag also starts the real release. So
  the earliest test is while `publish-pypi` waits for approval. A maintainer
  who skips the rehearsal would first see a mistake after PyPI has published.
- The rehearsal draft uses the same tag as the real release. A leftover draft
  would make the release job fail after PyPI has published, so the rehearsal
  must always clean up its own draft and the maintainer must check before
  approving. A cancelled run can still leave one, which the maintainer
  removes by hand.
- The rehearsal accepts any release tag that contains it, including one that
  is already released. Cleanup that finds the release by tag would delete the
  published release and its assets.
- Bundles are built on the CI runner. Users who re-export locally may get
  different ZIP bytes for the same skill, because determinism holds only on
  the same toolchain. The checksums cover the release assets only.

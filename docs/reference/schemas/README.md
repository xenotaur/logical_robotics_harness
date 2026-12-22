# Schema Reference

Schema reference documents LRH file formats, frontmatter fields, control-plane structure, and validation rules.

## What belongs here

- Stable Markdown/frontmatter field definitions.
- Control-plane directory and file-format rules for reusable LRH projects.
- Validation semantics that users need to satisfy intentionally.
- Compatibility notes for format evolution.

## What does not belong here

- Active project plans, status, evidence, or decisions copied from [`../../../project/`](../../../project/).
- Tutorials that teach schemas through a complete example project.
- How-to recipes for repairing a specific repository.
- Design discussions that do not define current accepted behavior.

## How to decide whether to add content here

Add content here when the content defines a stable contract that LRH code, users, and project control files must agree on. If a schema rule is still an active design proposal or project decision, link to the authoritative artifact under [`../../../project/`](../../../project/) instead of treating it as settled reference.

## Currently relevant docs

- [Backlog Entry](backlog-entry.md): per-file backlog entries in `project/backlog/{open,closed}/`: frontmatter fields, statuses and buckets, the `related:` reference rule, legacy pointer stubs and the `backlog_exempt` marker, and the checks `lrh validate` runs.
- [Agent Skills Config](agent-skills-config.md): `project/agent_skills.yaml`, the repository defaults for `lrh skills install`.
- [Gate Question Record](gate-question-record.md): the record a gate publishes before a signed answer can cover it: the full presented plan, its canonical hash, the valid replies, a nonce and an expiry; written by `lrh approval publish`.
- [Steward Snapshot](steward-snapshot.md): steward snapshot schema v1, the JSON the work dashboard is rendered from, and the `threads.yaml` thread map, and the session-facts input and thread-resolution rules; checked by `lrh steward snapshot validate` and `lrh steward threads validate`, applied by `lrh steward threads resolve`, and assembled from the session list, evidence, scan, inbox and judgments by `lrh steward snapshot build`.

Future PRs should add pages only as the corresponding behavior is stable enough to maintain as reference.

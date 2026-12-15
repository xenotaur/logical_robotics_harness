"""Collision checking for candidate planning-artifact identifiers.

Backs ``lrh work-items check-id``, ``lrh workstreams check-id`` and
``lrh proposals check-id``: before a planning skill writes a new artifact
under a ``WI-*`` ID, ``WS-*`` ID or proposal slug, confirm that neither the
local checkout nor any open pull request already uses it.

This answers a different question from
:mod:`lrh.prompt_workflow_slug`, which asks whether a prompt slug has
already produced an execution record. The open-PR enumeration, git plumbing
and fail-loud error contract are the same, so they are reused from that
module rather than re-implemented.

Besides the local checkout and open PRs, the default branch of ``origin`` is
searched, so that a stale checkout does not report as free an identifier that
was merged after it was last updated.
"""

from __future__ import annotations

import dataclasses
import os
import pathlib
import re

from lrh import prompt_workflow_records, prompt_workflow_slug

IdCheckError = prompt_workflow_slug.SlugCheckError


@dataclasses.dataclass(frozen=True)
class ArtifactKind:
    """One kind of planning artifact and how its identifier maps to paths."""

    name: str
    root: str
    id_pattern: re.Pattern[str]
    id_hint: str

    def matches_path(self, rel_path: str, artifact_id: str) -> bool:
        """Whether ``rel_path`` is the artifact identified by ``artifact_id``.

        ``rel_path`` is a project-root-relative POSIX path. Comparison is
        case-insensitive because two IDs differing only in case cannot
        coexist on a case-insensitive filesystem.
        """

        path = pathlib.PurePosixPath(rel_path)
        if not path.is_relative_to(self.root):
            return False
        wanted_file = f"{artifact_id}.md".casefold()
        if self.name != "proposal":
            return path.name.casefold() == wanted_file
        if not self.is_proposal_document(rel_path):
            return False
        if path.name.casefold() == "00_proposal.md":
            return path.parent.name.casefold() == artifact_id.casefold()
        return path.name.casefold() == wanted_file

    def is_proposal_document(self, rel_path: str) -> bool:
        """Whether ``rel_path`` is a proposal's main document.

        Proposals are ``<bucket>/<slug>/00_proposal.md``, or for some older
        entries a flat ``<bucket>/<slug>.md``.
        """

        path = pathlib.PurePosixPath(rel_path)
        if self.name != "proposal" or not path.is_relative_to(self.root):
            return False
        name = path.name.casefold()
        if name == "00_proposal.md":
            return True
        return (
            len(path.relative_to(self.root).parts) == 2
            and name.endswith(".md")
            and name != "readme.md"
        )


WORK_ITEM = ArtifactKind(
    name="work-item",
    root="project/work_items",
    # The prefix is case-sensitive: work-item discovery globs `WI-*.md`.
    id_pattern=re.compile(r"WI(-[A-Za-z0-9]+)+"),
    id_hint="WI-<NAME>: uppercase WI, then single-hyphen-separated letters and digits",
)
WORKSTREAM = ArtifactKind(
    name="workstream",
    root="project/workstreams",
    id_pattern=re.compile(r"WS(-[A-Za-z0-9]+)+"),
    id_hint="WS-<NAME>: uppercase WS, then single-hyphen-separated letters and digits",
)
PROPOSAL = ArtifactKind(
    name="proposal",
    root="project/design/proposals",
    id_pattern=re.compile(r"[A-Za-z0-9]+(-[A-Za-z0-9]+)*"),
    id_hint="a slug of single-hyphen-separated letters and digits",
)


@dataclasses.dataclass(frozen=True)
class IdMatch:
    """One existing artifact that already uses the identifier."""

    path: str
    source: str


@dataclasses.dataclass(frozen=True)
class IdCheckResult:
    """Outcome of a collision check."""

    kind: ArtifactKind
    artifact_id: str
    matches: list[IdMatch]
    searched_remote: bool

    @property
    def exit_code(self) -> int:
        return 1 if self.matches else 0


def validate_id(kind: ArtifactKind, artifact_id: str) -> None:
    """Reject identifiers that could not name an artifact of ``kind``.

    Raises:
        ValueError: ``artifact_id`` does not have the expected shape.
    """

    if not kind.id_pattern.fullmatch(artifact_id):
        raise ValueError(
            f"invalid {kind.name} id {artifact_id!r}: expected {kind.id_hint}"
        )


def _declares_proposal_id(path: pathlib.Path, artifact_id: str) -> bool:
    """Whether the proposal at ``path`` declares ``id: PROP-<artifact_id>``."""

    fields = prompt_workflow_records.parse_front_matter_fields_from_text(
        path.read_text(encoding="utf-8", errors="replace")
    )
    return fields.get("id", "").casefold() == f"prop-{artifact_id}".casefold()


def find_local_matches(
    project_root: str | pathlib.Path,
    kind: ArtifactKind,
    artifact_id: str,
) -> list[IdMatch]:
    """Search every status bucket of the local checkout.

    A proposal also matches when another slug's document declares
    ``id: PROP-<artifact_id>``. The open-PR search matches paths only.

    Raises:
        IdCheckError: ``project_root`` has no ``project/`` directory, so an
            empty result would not mean the identifier is free.
    """

    root = pathlib.Path(project_root)
    if not (root / "project").is_dir():
        raise IdCheckError(f"no project/ directory under {str(project_root)!r}")
    matches: list[IdMatch] = []
    for path in sorted((root / kind.root).rglob("*")):
        rel_path = path.relative_to(root).as_posix()
        if not path.is_file():
            continue
        if kind.matches_path(rel_path, artifact_id) or (
            kind.is_proposal_document(rel_path)
            and _declares_proposal_id(path, artifact_id)
        ):
            matches.append(IdMatch(path=rel_path, source="local"))
    return matches


def find_remote_matches(
    project_root: str | pathlib.Path,
    kind: ArtifactKind,
    artifact_id: str,
    *,
    local_paths: frozenset[str] = frozenset(),
    gh_runner: prompt_workflow_slug.GhRunner | None = None,
    git_runner: prompt_workflow_slug.GitRunner | None = None,
) -> list[IdMatch]:
    """Search ``origin``'s default branch and every open PR, including forks.

    A file that already exists at a PR's merge-base with its base branch is
    inherited rather than introduced by that PR, and is not attributed to it.
    Paths in ``local_paths`` are already known and are not reported again.

    Raises:
        IdCheckError: a ``gh`` or ``git`` call failed.
    """

    if git_runner is None:
        git_runner = prompt_workflow_slug._make_default_git_runner(project_root)
    if gh_runner is None:
        gh_runner = prompt_workflow_slug._make_default_gh_runner(project_root)

    def run_git(args: list[str], context: str) -> str:
        return prompt_workflow_slug._run_git_or_raise(git_runner, args, context=context)

    def list_candidates(ref: str, context: str) -> list[str]:
        listing = run_git(
            ["ls-tree", "-r", ref, "--name-only", "--", kind.root], context
        )
        return [
            line
            for line in (raw.strip() for raw in listing.splitlines())
            if line and line not in known_paths and kind.matches_path(line, artifact_id)
        ]

    # Refs are separate from the slug check's `refs/lrh/pulls/*`, and per
    # process: worktrees share refs, so a concurrent run must not be able to
    # delete the ref this one is reading.
    run_namespace = f"refs/lrh/id-check/{os.getpid()}"
    known_paths = set(local_paths)
    matches: list[IdMatch] = []

    default_ref = f"{run_namespace}/default"
    try:
        run_git(
            ["fetch", "origin", f"+HEAD:{default_ref}", "--quiet"],
            "fetching the default branch of origin",
        )
        for rel_path in list_candidates(
            default_ref, f"listing {kind.root} on the default branch"
        ):
            matches.append(IdMatch(path=rel_path, source="origin"))
            known_paths.add(rel_path)
    finally:
        prompt_workflow_slug._delete_ref_best_effort(git_runner, default_ref)

    for pr in prompt_workflow_slug._list_open_prs(gh_runner):
        namespace = f"{run_namespace}/{pr.number}"
        pr_ref = f"{namespace}/head"
        base_ref = f"{namespace}/base"
        try:
            run_git(
                [
                    "fetch",
                    "origin",
                    f"+refs/pull/{pr.number}/head:{pr_ref}",
                    "--quiet",
                ],
                f"fetching PR #{pr.number}",
            )
            candidates = list_candidates(
                pr_ref, f"listing {kind.root} for PR #{pr.number}"
            )
            if not candidates:
                # Skip the base fetch, so that one PR with an unfetchable
                # base cannot fail every unrelated check.
                continue
            run_git(
                ["fetch", "origin", f"+refs/heads/{pr.base_ref}:{base_ref}", "--quiet"],
                f"fetching base ref '{pr.base_ref}' for PR #{pr.number}",
            )
            merge_base = run_git(
                ["merge-base", pr_ref, base_ref],
                f"computing merge-base for PR #{pr.number}",
            ).strip()
            for rel_path in candidates:
                inherited = run_git(
                    ["ls-tree", "--name-only", merge_base, "--", rel_path],
                    f"checking {rel_path} at the merge-base of PR #{pr.number}",
                )
                if not inherited.strip():
                    matches.append(IdMatch(path=rel_path, source=f"PR#{pr.number}"))
        finally:
            prompt_workflow_slug._delete_ref_best_effort(git_runner, pr_ref)
            prompt_workflow_slug._delete_ref_best_effort(git_runner, base_ref)
    return matches


def check_id(
    project_root: str | pathlib.Path,
    kind: ArtifactKind,
    artifact_id: str,
    *,
    include_remote: bool = True,
    gh_runner: prompt_workflow_slug.GhRunner | None = None,
    git_runner: prompt_workflow_slug.GitRunner | None = None,
) -> IdCheckResult:
    """Combined local, ``origin`` and open-PR collision check.

    Raises:
        ValueError: ``artifact_id`` is not a valid identifier for ``kind``.
        IdCheckError: the search could not be completed.
    """

    validate_id(kind, artifact_id)
    matches = find_local_matches(project_root, kind, artifact_id)
    if include_remote:
        matches += find_remote_matches(
            project_root,
            kind,
            artifact_id,
            local_paths=frozenset(match.path for match in matches),
            gh_runner=gh_runner,
            git_runner=git_runner,
        )
    return IdCheckResult(
        kind=kind,
        artifact_id=artifact_id,
        matches=matches,
        searched_remote=include_remote,
    )


def format_text_result(result: IdCheckResult) -> str:
    """Render a human-readable collision check result."""

    scope = "local, origin and open PRs" if result.searched_remote else "local only"
    lines = [
        f"kind: {result.kind.name}",
        f"id: {result.artifact_id}",
        f"searched: {scope}",
    ]
    if not result.matches:
        lines.append(f"FREE: no existing {result.kind.name} uses this id.")
    else:
        lines.extend(f"{match.path}\tsource={match.source}" for match in result.matches)
        lines.append(f"TAKEN: an existing {result.kind.name} already uses this id.")
    return "\n".join(lines) + "\n"

"""Minimal runtime models for LRH control-plane loading."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from lrh.control import execution_readiness


def is_active_focus_status(status: object) -> bool:
    """Return whether a focus with this status counts as the active focus.

    Any other status (for example ``paused``) means there is no active focus,
    for every consumer; see ``precedence_semantics.md``.
    """

    return status == "active"


@dataclass(frozen=True)
class Focus:
    """Current focus artifact loaded from project/focus/current_focus.md."""

    path: Path
    id: str
    title: str
    status: str
    priority: str | None
    owner: str | None
    related_principles: tuple[str, ...] = ()
    body: str = ""
    frontmatter: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkItem:
    """Work-item artifact loaded from project/work_items/*.md."""

    path: Path
    id: str
    title: str
    type: str
    status: str
    priority: str | None
    owner: str | None
    parent_id: str | None = None
    contributors: tuple[str, ...] = ()
    assigned_agents: tuple[str, ...] = ()
    related_focus: tuple[str, ...] = ()
    related_roadmap: tuple[str, ...] = ()
    related_workstreams: tuple[str, ...] = ()
    related_design: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    blocked_by: tuple[str, ...] = ()
    blocked: bool = False
    blocked_reason: str | None = None
    expected_actions: tuple[str, ...] = ()
    forbidden_actions: tuple[str, ...] = ()
    acceptance: tuple[str, ...] = ()
    required_evidence: tuple[str, ...] = ()
    artifacts_expected: tuple[str, ...] = ()
    execution_readiness: execution_readiness.ExecutionReadiness | None = None
    body: str = ""
    frontmatter: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Workstream:
    """Workstream artifact loaded from project/workstreams/<bucket>/WS-*.md."""

    path: Path
    id: str
    kind: str
    title: str
    status: str
    stage: str
    bucket: str | None = None
    origin: str | None = None
    parent_id: str | None = None
    children: tuple[str, ...] = ()
    summary: str | None = None
    rationale: str | None = None
    related_focus: tuple[str, ...] = ()
    related_roadmap: tuple[str, ...] = ()
    related_design: tuple[str, ...] = ()
    work_items: tuple[str, ...] = ()
    execution_records: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    exit_criteria: tuple[str, ...] = ()
    closeout: str | None = None
    body: str = ""
    frontmatter: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class DesignProposal:
    """Design-proposal artifact loaded from project/design/proposals/**/*.md."""

    path: Path
    id: str
    title: str | None
    status: str
    implementation_status: str | None = None
    implemented_by: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    supersedes: tuple[str, ...] = ()
    superseded_by: str | None = None
    body: str = ""
    frontmatter: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Contributor:
    """Contributor artifact loaded from project/contributors/**/*.md."""

    path: Path
    id: str
    type: str
    roles: tuple[str, ...]
    display_name: str
    status: str
    email: str | None = None
    github: str | None = None
    execution_mode: str | None = None
    description: str | None = None
    body: str = ""
    frontmatter: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ProjectState:
    """Loaded, indexed control-plane subset for focus/work-items/contributors."""

    project_dir: Path
    current_focus: Focus
    work_items: tuple[WorkItem, ...]
    work_items_by_id: dict[str, WorkItem]
    workstreams: tuple[Workstream, ...]
    workstreams_by_id: dict[str, Workstream]
    design_proposals: tuple[DesignProposal, ...]
    design_proposals_by_id: dict[str, DesignProposal]
    contributors: tuple[Contributor, ...]
    contributors_by_id: dict[str, Contributor]

    def work_items_for_focus(self, focus_id: str) -> tuple[WorkItem, ...]:
        return tuple(item for item in self.work_items if focus_id in item.related_focus)

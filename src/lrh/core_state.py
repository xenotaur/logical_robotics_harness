"""Read-only shared project-state interpretation APIs.

The core-state API composes the existing control-plane loader, validator, and
planning-tree index into deterministic typed summaries. It is intentionally
read-only: callers can inspect project state, validation diagnostics, planning
relationships, and prompt-rendering inputs without gaining any repository
mutation or runtime execution authority.
"""

from __future__ import annotations

import collections
import hashlib
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, TypeVar

from lrh.control import execution_readiness
from lrh.control import loader as control_loader
from lrh.control import models as control_models
from lrh.control import planning_tree as control_planning_tree
from lrh.control import validator as control_validator


@dataclass(frozen=True)
class ProjectIdentity:
    """Stable identity for a loaded project control directory."""

    project_root: Path
    project_dir: Path
    project_name: str


@dataclass(frozen=True)
class DiagnosticSummary:
    """Deterministic diagnostic summary from validation or planning checks."""

    source: str
    file: str
    severity: str
    code: str
    message: str


@dataclass(frozen=True)
class ValidationSummary:
    """Validation state suitable for status and readiness consumers."""

    is_valid: bool
    error_count: int
    warning_count: int
    diagnostics: tuple[DiagnosticSummary, ...]


@dataclass(frozen=True)
class FocusState:
    """Typed current-focus summary with source-document references."""

    id: str
    title: str
    status: str
    priority: str | None
    owner: str | None
    path: Path
    related_principles: tuple[str, ...]
    frontmatter_keys: tuple[str, ...]


@dataclass(frozen=True)
class ExecutionReadinessState:
    """Read-only executable-leaf readiness summary."""

    execution_ready: bool
    autonomy_level: str | None
    operation_risk: str | None
    allowed_paths: tuple[str, ...]
    forbidden_paths: tuple[str, ...]
    validation_commands: tuple[str, ...]
    required_evidence: tuple[str, ...]
    expected_artifacts: tuple[str, ...]
    max_review_rounds: int | None
    max_ci_rounds: int | None
    requires_human_approval: bool
    requires_human_merge: bool
    requires_human_closeout: bool
    policy_gates: tuple[str, ...]
    agent_constraints: tuple[str, ...]


@dataclass(frozen=True)
class WorkItemState:
    """Read-only work-item state enriched with planning relationships."""

    id: str
    title: str
    type: str
    status: str
    priority: str | None
    owner: str | None
    path: Path
    parent_ids: tuple[str, ...]
    child_ids: tuple[str, ...]
    related_focus: tuple[str, ...]
    related_roadmap: tuple[str, ...]
    related_workstreams: tuple[str, ...]
    related_design: tuple[str, ...]
    depends_on: tuple[str, ...]
    blocked_by: tuple[str, ...]
    blocked: bool
    blocked_reason: str | None
    required_evidence: tuple[str, ...]
    artifacts_expected: tuple[str, ...]
    execution_readiness: ExecutionReadinessState | None
    is_current_focus_related: bool
    is_active_leaf: bool
    frontmatter_keys: tuple[str, ...]


@dataclass(frozen=True)
class WorkstreamState:
    """Read-only workstream planning-node state."""

    id: str
    title: str
    status: str
    stage: str
    bucket: str | None
    path: Path
    parent_ids: tuple[str, ...]
    child_ids: tuple[str, ...]
    related_focus: tuple[str, ...]
    related_roadmap: tuple[str, ...]
    related_design: tuple[str, ...]
    work_items: tuple[str, ...]
    evidence: tuple[str, ...]
    frontmatter_keys: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceLink:
    """Evidence/status reference declared by a typed control-plane artifact."""

    source_id: str
    source_kind: str
    field: str
    target: str


@dataclass(frozen=True)
class PlanningRelationshipState:
    """Read-only parent/child planning relationship summary."""

    parent_id: str
    child_id: str
    source_id: str
    source_field: str


@dataclass(frozen=True)
class PlanningState:
    """Read-only planning-tree summary without mutable backing indexes."""

    relationships: tuple[PlanningRelationshipState, ...]
    diagnostics: tuple[DiagnosticSummary, ...]
    cycles: tuple[tuple[str, ...], ...]
    active_leaf_ids: tuple[str, ...]
    status_counts_by_kind: Mapping[str, Mapping[str, int]]


@dataclass(frozen=True)
class PromptRenderingInputs:
    """Small deterministic input set for request/snapshot prompt renderers."""

    project_name: str
    current_focus_id: str | None
    current_focus_title: str | None
    active_leaf_work_item_ids: tuple[str, ...]
    active_workstream_ids: tuple[str, ...]
    validation_is_valid: bool


@dataclass(frozen=True)
class CoreProjectState:
    """Shared read-only project-state summary for CLI and assist consumers."""

    identity: ProjectIdentity
    validation: ValidationSummary
    planning: PlanningState
    current_focus: FocusState | None
    workstreams: tuple[WorkstreamState, ...]
    work_items: tuple[WorkItemState, ...]
    active_leaf_work_items: tuple[WorkItemState, ...]
    evidence_links: tuple[EvidenceLink, ...]
    prompt_inputs: PromptRenderingInputs
    work_items_by_id: Mapping[str, WorkItemState]
    workstreams_by_id: Mapping[str, WorkstreamState]


_T = TypeVar("_T")


def control_fingerprint(project_dir: Path) -> str:
    """A cheap fingerprint of every file under a ``project/`` control directory.

    It covers each file's relative path, size, modification time (in
    nanoseconds), and inode, so an added, deleted, renamed, edited, or
    atomically replaced file changes it. Only metadata is read, never
    contents: an edit that keeps the size and lands within the same
    filesystem timestamp tick is not detected.
    """

    digest = hashlib.sha256()
    root = str(project_dir)
    entries: list[tuple[str, int, int, int]] = []
    # The loader and validator read through symlinked directories, so the
    # fingerprint follows them too, visiting each real directory once.
    seen: set[tuple[int, int]] = set()
    for directory, dirnames, filenames in os.walk(root, followlinks=True):
        try:
            info = os.stat(directory)
        except OSError:
            dirnames[:] = []
            continue
        if (info.st_dev, info.st_ino) in seen:
            dirnames[:] = []
            continue
        seen.add((info.st_dev, info.st_ino))
        dirnames.sort()
        for name in filenames:
            path = os.path.join(directory, name)
            try:
                stat = os.stat(path)
            except OSError:
                continue
            relative = os.path.relpath(path, root)
            entries.append((relative, stat.st_size, stat.st_mtime_ns, stat.st_ino))
    for entry in sorted(entries):
        digest.update(repr(entry).encode("utf-8"))
    return digest.hexdigest()


# How long a caller waits on another thread's build before building for
# itself, so one stalled build (a hung filesystem) never blocks every request.
_FLIGHT_WAIT_SECONDS = 60.0


class _Flight:
    """One in-progress computation that concurrent callers can wait for."""

    def __init__(self, fingerprint: str) -> None:
        self.fingerprint = fingerprint
        self.done = threading.Event()
        self.value: object = None
        self.failed = False
        self.waiters = 0


class ProjectStateCache:
    """A small, thread-safe cache of values computed from a project's control files.

    Each entry is keyed by a name and a ``project/`` directory, and is reused
    only while that directory's :func:`control_fingerprint` is unchanged, so
    any change to a control file is seen on the next request. Long-running
    readers (``lrh serve``) use it; one-shot commands do not need it.

    Computation is single-flight: callers that miss on the same key and
    fingerprint while a value is being built wait for that build instead of
    starting their own, so a request arriving during the startup warm-up
    shares its work.
    """

    def __init__(self, max_entries: int = 64) -> None:
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._entries: collections.OrderedDict[tuple[str, str], tuple[str, object]] = (
            collections.OrderedDict()
        )
        self._flights: dict[tuple[str, str], _Flight] = {}

    def get(self, name: str, project_dir: Path, compute: Callable[[], _T]) -> _T:
        """Return the cached value, or compute and store it.

        The fingerprint is taken before computing, so a file that changes
        while the value is being built makes the stored entry stale at once.
        Exceptions propagate and are never cached; a caller that waited on a
        build that failed, or that is still running after
        ``_FLIGHT_WAIT_SECONDS``, computes for itself.
        """

        key = (name, str(Path(project_dir).resolve()))
        fingerprint = control_fingerprint(Path(key[1]))
        with self._lock:
            hit = self._entries.get(key)
            if hit is not None and hit[0] == fingerprint:
                self._entries.move_to_end(key)
                return hit[1]  # type: ignore[return-value]
            flight = self._flights.get(key)
            if flight is not None and flight.fingerprint == fingerprint:
                owner = False
                flight.waiters += 1
            else:
                flight = _Flight(fingerprint)
                self._flights[key] = flight
                owner = True
        if not owner:
            finished = flight.done.wait(_FLIGHT_WAIT_SECONDS)
            if finished and not flight.failed:
                return flight.value  # type: ignore[return-value]
            value = compute()
            # Publish the fallback build, unless the owner (or another
            # fallback) already stored a value for this fingerprint.
            self._store(key, fingerprint, value, replace=False)
            return value
        try:
            value = compute()
        except BaseException:
            flight.failed = True
            with self._lock:
                if self._flights.get(key) is flight:
                    del self._flights[key]
            flight.done.set()
            raise
        flight.value = value
        self._store(key, fingerprint, value, replace=True, flight=flight)
        flight.done.set()
        return value

    def _store(
        self,
        key: tuple[str, str],
        fingerprint: str,
        value: object,
        *,
        replace: bool,
        flight: _Flight | None = None,
    ) -> None:
        with self._lock:
            current = self._entries.get(key)
            if replace or current is None or current[0] != fingerprint:
                self._entries[key] = (fingerprint, value)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            if flight is not None and self._flights.get(key) is flight:
                del self._flights[key]

    def reserve(self, entries: int) -> None:
        """Grow the capacity to at least ``entries``; it never shrinks."""

        with self._lock:
            self._max_entries = max(self._max_entries, entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


def load_core_project_state(
    root: Path,
    *,
    validation_report: control_validator.ValidationReport | None = None,
    validate: bool = True,
    cache: ProjectStateCache | None = None,
) -> CoreProjectState:
    """Load deterministic shared project state from a repository or project root.

    Validation runs before strict typed loading by default so validation-reportable
    structural errors return diagnostics instead of raising from loader indexing.
    Callers that already validated may pass ``validation_report`` to avoid
    re-running validation, or set ``validate=False`` when they intentionally want
    loader-only interpretation. A ``cache`` reuses the result while the
    project's control files are unchanged; the result is immutable, so sharing
    it is safe.
    """

    if cache is not None and validation_report is None:
        project_dir = control_loader.find_project_dir(root)
        return cache.get(
            f"core-state:validate={validate}",
            project_dir,
            lambda: load_core_project_state(root, validate=validate),
        )

    project_dir = control_loader.find_project_dir(root)
    project_root = _infer_project_root(project_dir)
    identity = ProjectIdentity(
        project_root=project_root,
        project_dir=project_dir,
        project_name=project_root.name,
    )
    report = _resolve_validation_report(
        project_dir,
        validation_report=validation_report,
        validate=validate,
    )
    validation = _validation_summary(report)
    if _has_state_blocking_errors(report):
        return _empty_core_project_state(identity, validation)

    loaded_project = control_loader.load_project(project_dir)
    planning_index = control_planning_tree.build_planning_tree(loaded_project)

    current_focus = _focus_state(loaded_project.current_focus)
    workstreams = _workstream_states(loaded_project.workstreams, planning_index)
    work_items = _work_item_states(loaded_project, planning_index)
    active_leaf_work_items = tuple(item for item in work_items if item.is_active_leaf)
    evidence_links = _evidence_links(loaded_project)
    prompt_inputs = _prompt_inputs(
        identity=identity,
        current_focus=current_focus,
        workstreams=workstreams,
        active_leaf_work_items=active_leaf_work_items,
        validation=validation,
    )

    return CoreProjectState(
        identity=identity,
        validation=validation,
        planning=_planning_state(project_dir, planning_index),
        current_focus=current_focus,
        workstreams=workstreams,
        work_items=work_items,
        active_leaf_work_items=active_leaf_work_items,
        evidence_links=evidence_links,
        prompt_inputs=prompt_inputs,
        work_items_by_id=_read_only_index(work_items),
        workstreams_by_id=_read_only_index(workstreams),
    )


def _resolve_validation_report(
    project_dir: Path,
    *,
    validation_report: control_validator.ValidationReport | None,
    validate: bool,
) -> control_validator.ValidationReport:
    if validation_report is not None:
        return validation_report
    if validate:
        return control_validator.validate_project(project_dir)
    return control_validator.ValidationReport(issues=[])


def _has_state_blocking_errors(report: control_validator.ValidationReport) -> bool:
    """Whether ``report`` has errors that make the planning state unsafe to load.

    Dependency-map view errors still count toward ``ValidationSummary`` (and
    fail ``lrh validate``), but views are read only by the dependency-map
    pages, which report them on their own. Letting them blank the whole state
    would hide every work item from unrelated pages.
    """

    return any(
        issue.severity == "error"
        and issue.code not in control_validator.DEPENDENCY_MAP_VIEW_ISSUE_CODES
        for issue in report.issues
    )


def _empty_core_project_state(
    identity: ProjectIdentity,
    validation: ValidationSummary,
) -> CoreProjectState:
    return CoreProjectState(
        identity=identity,
        validation=validation,
        planning=PlanningState(
            relationships=(),
            diagnostics=(),
            cycles=(),
            active_leaf_ids=(),
            status_counts_by_kind=MappingProxyType({}),
        ),
        current_focus=None,
        workstreams=(),
        work_items=(),
        active_leaf_work_items=(),
        evidence_links=(),
        prompt_inputs=PromptRenderingInputs(
            project_name=identity.project_name,
            current_focus_id=None,
            current_focus_title=None,
            active_leaf_work_item_ids=(),
            active_workstream_ids=(),
            validation_is_valid=validation.is_valid,
        ),
        work_items_by_id=MappingProxyType({}),
        workstreams_by_id=MappingProxyType({}),
    )


def _infer_project_root(project_dir: Path) -> Path:
    if project_dir.name == "project":
        return project_dir.parent
    return project_dir


def _validation_summary(
    report: control_validator.ValidationReport,
) -> ValidationSummary:
    diagnostics = [
        DiagnosticSummary(
            source="validate",
            file=issue.file,
            severity=issue.severity,
            code=issue.code,
            message=issue.message,
        )
        for issue in report.issues
    ]
    sorted_diagnostics = tuple(
        sorted(
            diagnostics,
            key=lambda diagnostic: (
                diagnostic.severity,
                diagnostic.file,
                diagnostic.code,
                diagnostic.message,
                diagnostic.source,
            ),
        )
    )
    return ValidationSummary(
        is_valid=not any(
            diagnostic.severity == "error" for diagnostic in sorted_diagnostics
        ),
        error_count=sum(
            1 for diagnostic in sorted_diagnostics if diagnostic.severity == "error"
        ),
        warning_count=sum(
            1 for diagnostic in sorted_diagnostics if diagnostic.severity == "warning"
        ),
        diagnostics=sorted_diagnostics,
    )


def _planning_state(
    project_dir: Path,
    index: control_planning_tree.PlanningTreeIndex,
) -> PlanningState:
    relationships = tuple(
        sorted(
            (
                PlanningRelationshipState(
                    parent_id=relationship.parent_id,
                    child_id=relationship.child_id,
                    source_id=relationship.source_id,
                    source_field=relationship.source_field,
                )
                for relationship in index.relationships
            ),
            key=lambda relationship: (
                relationship.parent_id,
                relationship.child_id,
                relationship.source_id,
                relationship.source_field,
            ),
        )
    )
    diagnostics = tuple(
        sorted(
            (
                DiagnosticSummary(
                    source="planning",
                    file=_relative_path(project_dir, diagnostic.path),
                    severity=diagnostic.severity,
                    code=diagnostic.code,
                    message=diagnostic.message,
                )
                for diagnostic in index.diagnostics
            ),
            key=lambda diagnostic: (
                diagnostic.severity,
                diagnostic.file,
                diagnostic.code,
                diagnostic.message,
                diagnostic.source,
            ),
        )
    )
    return PlanningState(
        relationships=relationships,
        diagnostics=diagnostics,
        cycles=tuple(sorted(index.cycles)),
        active_leaf_ids=index.active_leaf_ids(),
        status_counts_by_kind=MappingProxyType(
            {
                kind: MappingProxyType(counts)
                for kind, counts in index.status_counts_by_kind().items()
            }
        ),
    )


def _focus_state(focus: control_models.Focus) -> FocusState:
    return FocusState(
        id=focus.id,
        title=focus.title,
        status=focus.status,
        priority=focus.priority,
        owner=focus.owner,
        path=focus.path,
        related_principles=tuple(sorted(focus.related_principles)),
        frontmatter_keys=tuple(sorted(focus.frontmatter)),
    )


def _workstream_states(
    workstreams: tuple[control_models.Workstream, ...],
    planning: control_planning_tree.PlanningTreeIndex,
) -> tuple[WorkstreamState, ...]:
    states = [
        WorkstreamState(
            id=workstream.id,
            title=workstream.title,
            status=workstream.status,
            stage=workstream.stage,
            bucket=workstream.bucket,
            path=workstream.path,
            parent_ids=tuple(sorted(planning.parents_of(workstream.id))),
            child_ids=tuple(sorted(planning.children_of(workstream.id))),
            related_focus=tuple(sorted(workstream.related_focus)),
            related_roadmap=tuple(sorted(workstream.related_roadmap)),
            related_design=tuple(sorted(workstream.related_design)),
            work_items=tuple(sorted(workstream.work_items)),
            evidence=tuple(sorted(workstream.evidence)),
            frontmatter_keys=tuple(sorted(workstream.frontmatter)),
        )
        for workstream in workstreams
    ]
    return tuple(sorted(states, key=lambda workstream: workstream.id))


def _work_item_states(
    loaded_project: control_models.ProjectState,
    planning: control_planning_tree.PlanningTreeIndex,
) -> tuple[WorkItemState, ...]:
    focus = loaded_project.current_focus
    current_focus_id = (
        focus.id if control_models.is_active_focus_status(focus.status) else None
    )
    states = []
    for item in loaded_project.work_items:
        child_ids = tuple(sorted(planning.children_of(item.id)))
        parent_ids = tuple(sorted(planning.parents_of(item.id)))
        is_current_focus_related = current_focus_id in item.related_focus
        states.append(
            WorkItemState(
                id=item.id,
                title=item.title,
                type=item.type,
                status=item.status,
                priority=item.priority,
                owner=item.owner,
                path=item.path,
                parent_ids=parent_ids,
                child_ids=child_ids,
                related_focus=tuple(sorted(item.related_focus)),
                related_roadmap=tuple(sorted(item.related_roadmap)),
                related_workstreams=tuple(sorted(item.related_workstreams)),
                related_design=tuple(sorted(item.related_design)),
                depends_on=tuple(sorted(item.depends_on)),
                blocked_by=tuple(sorted(item.blocked_by)),
                blocked=item.blocked,
                blocked_reason=item.blocked_reason,
                required_evidence=tuple(sorted(item.required_evidence)),
                artifacts_expected=tuple(sorted(item.artifacts_expected)),
                execution_readiness=_execution_readiness_state(
                    item.execution_readiness
                ),
                is_current_focus_related=is_current_focus_related,
                # Focus is informational only: gating on it hid active work
                # that was not linked to the current focus.
                is_active_leaf=item.status == "active" and not child_ids,
                frontmatter_keys=tuple(sorted(item.frontmatter)),
            )
        )
    return tuple(sorted(states, key=lambda item: item.id))


def _execution_readiness_state(
    readiness: execution_readiness.ExecutionReadiness | None,
) -> ExecutionReadinessState | None:
    if readiness is None:
        return None
    return ExecutionReadinessState(
        execution_ready=readiness.execution_ready,
        autonomy_level=readiness.autonomy_level,
        operation_risk=readiness.operation_risk,
        allowed_paths=tuple(sorted(readiness.allowed_paths)),
        forbidden_paths=tuple(sorted(readiness.forbidden_paths)),
        validation_commands=readiness.validation_commands,
        required_evidence=tuple(sorted(readiness.required_evidence)),
        expected_artifacts=tuple(sorted(readiness.expected_artifacts)),
        max_review_rounds=readiness.max_review_rounds,
        max_ci_rounds=readiness.max_ci_rounds,
        requires_human_approval=readiness.requires_human_approval,
        requires_human_merge=readiness.requires_human_merge,
        requires_human_closeout=readiness.requires_human_closeout,
        policy_gates=tuple(sorted(readiness.policy_gates)),
        agent_constraints=tuple(sorted(readiness.agent_constraints)),
    )


def _evidence_links(
    loaded_project: control_models.ProjectState,
) -> tuple[EvidenceLink, ...]:
    links: list[EvidenceLink] = []
    for work_item in loaded_project.work_items:
        links.extend(
            EvidenceLink(
                source_id=work_item.id,
                source_kind="work_item",
                field="required_evidence",
                target=evidence,
            )
            for evidence in work_item.required_evidence
        )
    for workstream in loaded_project.workstreams:
        links.extend(
            EvidenceLink(
                source_id=workstream.id,
                source_kind="workstream",
                field="evidence",
                target=evidence,
            )
            for evidence in workstream.evidence
        )
    for proposal in loaded_project.design_proposals:
        links.extend(
            EvidenceLink(
                source_id=proposal.id,
                source_kind="design_proposal",
                field="evidence",
                target=evidence,
            )
            for evidence in proposal.evidence
        )
    return tuple(
        sorted(
            links,
            key=lambda link: (
                link.source_kind,
                link.source_id,
                link.field,
                link.target,
            ),
        )
    )


def _prompt_inputs(
    *,
    identity: ProjectIdentity,
    current_focus: FocusState,
    workstreams: tuple[WorkstreamState, ...],
    active_leaf_work_items: tuple[WorkItemState, ...],
    validation: ValidationSummary,
) -> PromptRenderingInputs:
    return PromptRenderingInputs(
        project_name=identity.project_name,
        current_focus_id=current_focus.id,
        current_focus_title=current_focus.title,
        active_leaf_work_item_ids=tuple(item.id for item in active_leaf_work_items),
        active_workstream_ids=tuple(
            workstream.id for workstream in workstreams if workstream.status == "active"
        ),
        validation_is_valid=validation.is_valid,
    )


def _read_only_index(
    items: tuple[WorkItemState, ...] | tuple[WorkstreamState, ...],
) -> Mapping[str, WorkItemState] | Mapping[str, WorkstreamState]:
    return MappingProxyType({item.id: item for item in items})


def _relative_path(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)

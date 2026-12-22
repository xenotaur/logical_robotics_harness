"""Validation for LRH control-plane bootstrap artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lrh.control import (
    backlog,
    execution_readiness,
    frontmatter_lint,
    models,
    planning_tree,
    work_item_policy,
)
from lrh.control.parser import parse_frontmatter_mapping, split_frontmatter_and_body
from lrh.dependency_maps import view as dependency_map_view

CONTRIBUTOR_REQUIRED_FIELDS = {"id", "type", "roles", "display_name", "status"}
CONTRIBUTOR_TYPES = {"human", "agent"}
CONTRIBUTOR_ROLES = {"admin", "editor", "reviewer", "viewer"}
CONTRIBUTOR_STATUS = {"active", "inactive", "archived"}
AGENT_EXECUTION_MODES = {"human_orchestrated", "autonomous", "disabled"}

FOCUS_REQUIRED_FIELDS = {"id", "title", "status"}
FOCUS_STATUS = {"proposed", "active", "paused", "blocked", "completed", "abandoned"}

WORK_ITEM_REQUIRED_FIELDS = {"id", "title", "type", "status"}
WORK_ITEM_TYPES = {"deliverable", "investigation", "evaluation", "operation"}
WORK_ITEM_STATUS = {
    "proposed",
    "active",
    "resolved",
    "abandoned",
}
WORK_ITEM_POLICY_REQUIRED_FIELDS = {
    "id",
    "status",
    "blocked",
    "blocked_reason",
    "resolution",
}

WORK_ITEM_LIST_FIELDS = {
    "contributors",
    "assigned_agents",
    "related_focus",
    "related_roadmap",
    "related_workstreams",
    "related_design",
    "depends_on",
    "blocked_by",
    "expected_actions",
    "forbidden_actions",
    "acceptance",
    "required_evidence",
    "artifacts_expected",
    "allowed_paths",
    "forbidden_paths",
    "validation_commands",
    "expected_artifacts",
    "policy_gates",
    "agent_constraints",
}

WORKSTREAM_REQUIRED_FIELDS = {"id", "kind", "title", "status", "stage"}
WORKSTREAM_KINDS = {"planning_node"}
WORKSTREAM_STATUS = {"proposed", "active", "resolved", "abandoned"}
WORKSTREAM_STAGE = {
    "conceived",
    "assessed",
    "designed",
    "planned",
    "executing",
    "reviewing",
    "closed",
    "abandoned",
}
WORKSTREAM_BUCKETS = ("proposed", "active", "resolved", "abandoned")
WORKSTREAM_LIST_FIELDS = {
    "children",
    "related_focus",
    "related_roadmap",
    "related_design",
    "work_items",
    "execution_records",
    "evidence",
    "exit_criteria",
}

DESIGN_PROPOSAL_STATUS = {"proposed", "adopted", "accepted", "rejected", "superseded"}
DESIGN_PROPOSAL_CANONICAL_STATUS = {
    "proposed",
    "adopted",
    "rejected",
    "superseded",
}
DESIGN_PROPOSAL_IMPLEMENTATION_STATUS = {
    "not_started",
    "partial",
    "implemented",
    "deferred",
    "obsolete",
}
DESIGN_PROPOSAL_LIST_FIELDS = {"implemented_by", "evidence", "supersedes"}
DESIGN_PROPOSAL_BUCKETS = ("proposed", "adopted", "rejected", "superseded")

# Execution-record optional fields (PROP-LRH-EXECUTION-SESSIONS). The
# session_transcript grammar is the scheme-prefixed scalar <backend>:<id>
# plus these two sentinels; see the 2026-07-23 "Backend-Agnostic Session
# Pointer Grammar" decision-log entry and project/executions/README.md.
EXECUTION_TRANSCRIPT_SENTINELS = {"pending", "none"}

# Issue codes scoped to ``views/dependency_maps/*.md``. They are errors for
# ``lrh validate``, but no planning artifact depends on a view declaration, so
# consumers that load planning state need not refuse to load over them.
DEPENDENCY_MAP_VIEW_INVALID = "DEPENDENCY_MAP_VIEW_INVALID"
DEPENDENCY_MAP_VIEW_UNKNOWN_REFERENCE = "DEPENDENCY_MAP_VIEW_UNKNOWN_REFERENCE"
DEPENDENCY_MAP_VIEW_ISSUE_CODES = frozenset(
    {DEPENDENCY_MAP_VIEW_INVALID, DEPENDENCY_MAP_VIEW_UNKNOWN_REFERENCE}
)


@dataclass(frozen=True)
class ValidationIssue:
    file: str
    severity: str
    code: str
    message: str


@dataclass
class ValidationReport:
    issues: list[ValidationIssue]

    @property
    def errors(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return not self.errors


@dataclass
class _ParsedArtifact:
    path: Path
    data: dict[str, Any] | None


def _is_absolute_pathish(value: str) -> bool:
    """True for values that leak local workspace layout: POSIX absolute or
    home-relative paths, or Windows drive-letter paths (``C:\\`` / ``C:/``).

    A single-letter drive prefix is distinguished from a real ``<scheme>:``
    prefix by requiring a path separator after the colon, so scheme-prefixed
    values like ``claude-app:...`` are never treated as absolute paths.
    """
    if value.startswith("/") or value.startswith("~"):
        return True
    if (
        len(value) >= 2
        and value[0].isalpha()
        and value[1] == ":"
        and (len(value) == 2 or value[2] in "\\/")
    ):
        return True
    return False


def _is_scheme_prefixed(value: str) -> bool:
    """True for a genuine ``<scheme>:<id>`` pointer: a non-empty scheme with no
    path separators or whitespace, a colon, and a non-empty identifier.

    Rejects near-misses that merely contain a colon (``:id``, ``backend:``,
    ``some/path:foo``, ``not a scheme: text``).
    """
    scheme, sep, identifier = value.partition(":")
    if not sep or not scheme or not identifier:
        return False
    return not any(ch in scheme for ch in "/\\ \t")


def _validate_execution_record(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    """Advisory checks for the optional execution-session fields.

    Warnings only (never errors): the fields are optional and
    backward-compatible. ``agent`` is intentionally not enum-validated because
    the schema is open-ended (``claude_app | codex_cloud | manual | <other>``).
    """
    data = artifact.data or {}

    transcript = data.get("session_transcript")
    if transcript is not None:
        elements = transcript if isinstance(transcript, list) else [transcript]
        for element in elements:
            # Non-string values (e.g. an unquoted YAML bool/number) match
            # neither the grammar nor a sentinel.
            if not isinstance(element, str):
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "EXECUTION_SESSION_TRANSCRIPT_MALFORMED",
                        f"session_transcript value '{element!r}' is not a "
                        "string; use the '<backend>:<id>' short form or a "
                        "'pending'/'none' sentinel",
                    )
                )
                continue
            # List elements keep any surrounding YAML quotes (the frontmatter
            # parser only strips quotes from scalars); normalize before checks.
            value = element.strip("'\"")
            if value in EXECUTION_TRANSCRIPT_SENTINELS:
                continue
            if _is_absolute_pathish(value):
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "EXECUTION_SESSION_TRANSCRIPT_ABSOLUTE_PATH",
                        f"session_transcript value '{value}' is an absolute "
                        "path (leaks local workspace layout); use the "
                        "'<backend>:<id>' short form (e.g. "
                        "claude-app:<host-uuid-stem>)",
                    )
                )
            elif not _is_scheme_prefixed(value):
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "EXECUTION_SESSION_TRANSCRIPT_MALFORMED",
                        f"session_transcript value '{value}' is not a valid "
                        "'<scheme>:<id>' pointer; use the '<backend>:<id>' "
                        "short form or a 'pending'/'none' sentinel",
                    )
                )

    instruction_source = data.get("instruction_source")
    if isinstance(instruction_source, str) and _is_absolute_pathish(
        instruction_source.strip("'\"")
    ):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "EXECUTION_INSTRUCTION_SOURCE_ABSOLUTE_PATH",
                "instruction_source value "
                f"'{instruction_source}' is an absolute path (leaks local "
                "workspace layout); use a repo-relative path or a "
                "scheme-prefixed reference (e.g. promptspace:<relative-path>)",
            )
        )


def validate_project(
    project_root: Path,
    work_items_only: bool = False,
) -> ValidationReport:
    project_root = project_root.resolve()
    issues: list[ValidationIssue] = []

    work_item_files = sorted((project_root / "work_items").glob("**/WI-*.md"))
    work_items = _parse_many(project_root, work_item_files, issues)
    work_item_map: dict[str, _ParsedArtifact] = {}
    work_item_policy_items: list[tuple[Path, dict[str, Any]]] = []
    for artifact in work_items:
        if artifact.data is None:
            continue
        _validate_work_item_schema(project_root, artifact, issues)
        _validate_work_item_policy_required_fields(project_root, artifact, issues)
        work_item_id = artifact.data.get("id")
        if isinstance(work_item_id, str):
            work_item_map[work_item_id] = artifact
        work_item_policy_items.append((artifact.path, artifact.data))

    for policy_issue in work_item_policy.validate_work_item_collection(
        project_root, work_item_policy_items
    ).issues:
        issues.append(
            ValidationIssue(
                file=_issue_file(project_root, Path(policy_issue.file)),
                severity=policy_issue.severity,
                code=policy_issue.code,
                message=policy_issue.message,
            )
        )

    if work_items_only:
        _validate_frontmatter_lint(project_root, work_item_files, issues)
        return ValidationReport(issues=issues)

    workstream_files = _discover_workstream_files(project_root / "workstreams")
    workstreams = _parse_many(project_root, workstream_files, issues)
    workstream_map: dict[str, _ParsedArtifact] = {}
    for artifact in workstreams:
        if artifact.data is None:
            continue
        _validate_workstream_schema(project_root, artifact, issues)
        workstream_id = artifact.data.get("id")
        if isinstance(workstream_id, str):
            if workstream_id in workstream_map:
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "error",
                        "DUPLICATE_WORKSTREAM_ID",
                        f"duplicate workstream id '{workstream_id}'",
                    )
                )
            else:
                workstream_map[workstream_id] = artifact

    design_proposal_files = _discover_design_proposal_files(
        project_root / "design" / "proposals"
    )
    design_proposal_documents = _parse_many(project_root, design_proposal_files, issues)
    design_proposals = [
        artifact
        for artifact in design_proposal_documents
        if _is_design_proposal_artifact(artifact)
    ]
    design_proposal_map: dict[str, _ParsedArtifact] = {}
    for artifact in design_proposals:
        if artifact.data is None:
            continue
        _validate_design_proposal_schema(project_root, artifact, issues)
        proposal_id = artifact.data.get("id")
        if isinstance(proposal_id, str):
            if proposal_id in design_proposal_map:
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "error",
                        "DUPLICATE_DESIGN_PROPOSAL_ID",
                        f"duplicate design proposal id '{proposal_id}'",
                    )
                )
            else:
                design_proposal_map[proposal_id] = artifact

    contributor_files = sorted((project_root / "contributors").glob("**/*.md"))
    contributors = _parse_many(project_root, contributor_files, issues)
    contributor_map: dict[str, _ParsedArtifact] = {}

    for artifact in contributors:
        if artifact.data is None:
            continue
        _validate_contributor_schema(project_root, artifact, issues)
        contributor_id = artifact.data.get("id")
        if isinstance(contributor_id, str):
            if contributor_id in contributor_map:
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "error",
                        "DUPLICATE_CONTRIBUTOR_ID",
                        f"duplicate contributor id '{contributor_id}'",
                    )
                )
            else:
                contributor_map[contributor_id] = artifact

    focus_file = project_root / "focus" / "current_focus.md"
    archived_focus_files = sorted((project_root / "focus" / "archive").glob("**/*.md"))
    focus_artifacts = _parse_many(
        project_root,
        [focus_file, *archived_focus_files],
        issues,
    )
    focus_ids: set[str] = set()
    for artifact in focus_artifacts:
        if artifact.data is None:
            continue
        _validate_focus_schema(project_root, artifact, issues)
        focus_id = artifact.data.get("id")
        if isinstance(focus_id, str):
            focus_ids.add(focus_id)
        active_contributors = artifact.data.get("active_contributors")
        if active_contributors is not None:
            if not isinstance(active_contributors, list):
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "error",
                        "FOCUS_ACTIVE_CONTRIBUTORS_NOT_LIST",
                        "active_contributors must be a list",
                    )
                )
            else:
                for contributor_id in active_contributors:
                    if not isinstance(contributor_id, str):
                        continue
                    if contributor_id not in contributor_map:
                        issues.append(
                            _issue(
                                project_root,
                                artifact.path,
                                "warning",
                                "FOCUS_UNKNOWN_ACTIVE_CONTRIBUTOR",
                                "active_contributors references unknown contributor "
                                f"'{contributor_id}'",
                            )
                        )

    evidence_ids = _collect_evidence_ids(project_root, issues)

    for artifact in work_items:
        if artifact.data is None:
            continue
        _validate_work_item_references(
            project_root,
            artifact,
            contributor_map,
            work_item_map,
            set(workstream_map),
            focus_ids,
            issues,
        )

    for artifact in design_proposals:
        if artifact.data is None:
            continue
        _validate_design_proposal_references(
            project_root,
            artifact,
            set(work_item_map),
            evidence_ids,
            set(design_proposal_map),
            issues,
        )

    _validate_planning_tree_relationships(
        project_root,
        workstreams,
        work_items,
        issues,
    )

    _validate_dependency_map_views(
        project_root, set(work_item_map), set(workstream_map), issues
    )

    execution_files = [
        path
        for path in sorted((project_root / "executions").glob("**/*.md"))
        if path.name != "README.md"
    ]
    execution_records = _parse_many(project_root, execution_files, issues)
    for artifact in execution_records:
        if artifact.data is None:
            continue
        _validate_execution_record(project_root, artifact, issues)

    _validate_backlog(project_root, issues)

    backlog_root = backlog.backlog_dir(project_root)
    lint_files = [
        path
        for path in sorted(project_root.glob("**/*.md"))
        # Symlinks under backlog/ are ignored by every backlog check.
        if not (path.is_symlink() and path.is_relative_to(backlog_root))
    ]
    _validate_frontmatter_lint(project_root, lint_files, issues)

    return ValidationReport(issues=issues)


def _validate_backlog(project_root: Path, issues: list[ValidationIssue]) -> None:
    """PROP-LRH-PER-FILE-BACKLOG Decision 7 checks, run only when
    ``backlog/`` exists in the project directory."""

    if not backlog.backlog_dir(project_root).is_dir():
        return
    layout = backlog.scan_layout(project_root)
    records = []
    for entry in layout.entries:
        data = _parse_backlog_entry(project_root, entry.path, issues)
        if data is not None:
            records.append((entry, data))
    findings = [
        *backlog.check_entries(records),
        *backlog.check_misplaced(layout.misplaced),
        *backlog.check_stray_legacy(project_root),
    ]
    for finding in findings:
        issues.append(
            _issue(
                project_root,
                finding.path,
                finding.severity,
                finding.code,
                finding.message,
            )
        )


def _parse_backlog_entry(
    project_root: Path, path: Path, issues: list[ValidationIssue]
) -> dict[str, Any] | None:
    """Parse an entry with the same splitter ``lrh backlog`` uses, so a
    frontmatter-only entry whose closing ``---`` ends the file is accepted by
    both; errors keep the standard parse-error codes."""

    def fail(code: str, message: str) -> None:
        issues.append(_issue(project_root, path, "error", code, message))

    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        fail("MALFORMED_FRONTMATTER", f"could not read file as UTF-8: {exc}")
        return None
    if not raw.startswith("---\n"):
        fail("MISSING_FRONTMATTER", "markdown file must begin with YAML frontmatter")
        return None
    try:
        frontmatter_text, _ = split_frontmatter_and_body(raw)
    except ValueError:
        fail(
            "MALFORMED_FRONTMATTER",
            "could not find closing frontmatter delimiter '---'",
        )
        return None
    try:
        return parse_frontmatter_mapping(frontmatter_text)
    except ValueError as exc:
        fail("YAML_PARSE_ERROR", str(exc))
        return None


def _validate_frontmatter_lint(
    project_root: Path,
    paths: list[Path],
    issues: list[ValidationIssue],
) -> None:
    """Report-only frontmatter lint pass, independent of typed-artifact
    parsing above.

    Runs the shared ``frontmatter_lint`` detector (the same one
    ``lrh project doctor --fix-frontmatter`` uses) across the given
    Markdown files with a frontmatter block, regardless of whether each
    one parsed successfully elsewhere in this function -- the whole point
    of this category is to catch content that *does* parse (so nothing
    else here flags it) but changes meaning silently under real YAML.
    Warnings only: this is advisory, never a reason to fail validation on
    its own, per ``WI-FRONTMATTER-MIGRATION-LINT-GUARD``'s Required
    Change 2.

    Callers pass the specific file set for their scope (e.g. just
    ``work_item_files`` for ``--work-items``) rather than this function
    globbing the whole tree itself, so a scoped validation mode still
    gets lint coverage for the files it actually validates.
    """

    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if not text.startswith("---\n"):
            continue
        try:
            frontmatter_text, _ = split_frontmatter_and_body(text)
        except ValueError:
            continue

        for finding in frontmatter_lint.iter_unsafe_scalars(frontmatter_text):
            issues.append(
                _issue(
                    project_root,
                    path,
                    "warning",
                    "FRONTMATTER_LINT_UNSAFE_SCALAR",
                    f"line {finding.line}, field '{finding.field}': "
                    f"{finding.detail}",
                )
            )


def _validate_dependency_map_views(
    project_root: Path,
    work_item_ids: set[str],
    workstream_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    """Check each ``views/dependency_maps/*.md`` declaration's shape and IDs."""

    directory = project_root / "views" / "dependency_maps"
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("*.md")):
        try:
            view = dependency_map_view.parse_view(path, project_root.parent)
        except OSError as err:
            issues.append(
                _issue(
                    project_root, path, "error", DEPENDENCY_MAP_VIEW_INVALID, str(err)
                )
            )
            continue
        except dependency_map_view.ViewDeclarationError as err:
            for problem in err.problems:
                issues.append(
                    _issue(
                        project_root,
                        path,
                        "error",
                        DEPENDENCY_MAP_VIEW_INVALID,
                        problem,
                    )
                )
            continue
        for problem in dependency_map_view.reference_problems(
            view, work_item_ids, workstream_ids
        ):
            issues.append(
                _issue(
                    project_root,
                    path,
                    "error",
                    DEPENDENCY_MAP_VIEW_UNKNOWN_REFERENCE,
                    problem,
                )
            )


def _discover_workstream_files(workstreams_dir: Path) -> list[Path]:
    files: list[Path] = []
    for bucket in WORKSTREAM_BUCKETS:
        bucket_dir = workstreams_dir / bucket
        if not bucket_dir.exists():
            continue
        files.extend(sorted(bucket_dir.glob("WS-*.md")))
    return files


def _discover_design_proposal_files(proposals_dir: Path) -> list[Path]:
    if not proposals_dir.exists():
        return []

    return [
        path
        for path in sorted(proposals_dir.glob("**/*.md"))
        if path.name not in {"README.md", "index.md"}
    ]


def _is_design_proposal_artifact(artifact: _ParsedArtifact) -> bool:
    data = artifact.data
    if data is None:
        return False
    return (
        data.get("type") == "design_proposal" or data.get("kind") == "design_proposal"
    )


def _parse_many(
    project_root: Path,
    files: list[Path],
    issues: list[ValidationIssue],
) -> list[_ParsedArtifact]:
    artifacts: list[_ParsedArtifact] = []
    for path in files:
        data = _parse_markdown_frontmatter(project_root, path, issues)
        artifacts.append(_ParsedArtifact(path=path, data=data))
    return artifacts


def _parse_markdown_frontmatter(
    project_root: Path,
    path: Path,
    issues: list[ValidationIssue],
) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                "FILE_NOT_FOUND",
                f"required file not found: {path.name}",
            )
        )
        return None

    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                "MISSING_FRONTMATTER",
                "markdown file must begin with YAML frontmatter",
            )
        )
        return None

    closing_index = raw.find("\n---\n", 4)
    if closing_index == -1:
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                "MALFORMED_FRONTMATTER",
                "could not find closing frontmatter delimiter '---'",
            )
        )
        return None

    frontmatter_text = raw[4:closing_index]
    try:
        data = parse_frontmatter_mapping(frontmatter_text)
    except ValueError as exc:
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                "YAML_PARSE_ERROR",
                str(exc),
            )
        )
        return None

    return data


def _validate_contributor_schema(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _require_fields(
        project_root, artifact.path, data, CONTRIBUTOR_REQUIRED_FIELDS, issues
    )

    _validate_enum(
        project_root,
        artifact.path,
        data,
        "type",
        CONTRIBUTOR_TYPES,
        "CONTRIBUTOR_TYPE_INVALID",
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "status",
        CONTRIBUTOR_STATUS,
        "CONTRIBUTOR_STATUS_INVALID",
        issues,
    )

    roles = data.get("roles")
    if (
        not isinstance(roles, list)
        or not roles
        or not all(isinstance(role, str) for role in roles)
    ):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "CONTRIBUTOR_ROLES_INVALID",
                "roles must be a non-empty list of strings",
            )
        )
    else:
        invalid_roles = sorted(set(roles) - CONTRIBUTOR_ROLES)
        if invalid_roles:
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "CONTRIBUTOR_ROLE_INVALID",
                    f"invalid role(s): {', '.join(invalid_roles)}",
                )
            )

    if data.get("type") == "agent":
        execution_mode = data.get("execution_mode")
        if execution_mode is None:
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "warning",
                    "AGENT_EXECUTION_MODE_MISSING",
                    "agent contributor is missing execution_mode",
                )
            )
        elif execution_mode not in AGENT_EXECUTION_MODES:
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "AGENT_EXECUTION_MODE_INVALID",
                    f"invalid execution_mode '{execution_mode}'",
                )
            )


def _validate_focus_schema(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _require_fields(project_root, artifact.path, data, FOCUS_REQUIRED_FIELDS, issues)
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "status",
        FOCUS_STATUS,
        "FOCUS_STATUS_INVALID",
        issues,
    )


def _validate_workstream_schema(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    if artifact.data is None:
        return

    _require_fields(
        project_root,
        artifact.path,
        artifact.data,
        WORKSTREAM_REQUIRED_FIELDS,
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        artifact.data,
        "kind",
        WORKSTREAM_KINDS,
        "WORKSTREAM_KIND_INVALID",
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        artifact.data,
        "status",
        WORKSTREAM_STATUS,
        "WORKSTREAM_STATUS_INVALID",
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        artifact.data,
        "stage",
        WORKSTREAM_STAGE,
        "WORKSTREAM_STAGE_INVALID",
        issues,
    )
    for field in sorted(WORKSTREAM_LIST_FIELDS):
        if field in artifact.data and not isinstance(artifact.data[field], list):
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "WORKSTREAM_LIST_FIELD_INVALID",
                    f"{field} must be a list",
                )
            )
    _check_list_field_items_are_strings(
        project_root,
        artifact.path,
        artifact.data,
        WORKSTREAM_LIST_FIELDS,
        "WORKSTREAM_LIST_FIELD_ITEM_INVALID",
        issues,
    )
    _validate_optional_string_field(
        project_root,
        artifact.path,
        artifact.data,
        "parent_id",
        "WORKSTREAM_PARENT_ID_INVALID",
        issues,
    )

    _validate_workstream_id_convention(project_root, artifact, issues)
    _validate_workstream_bucket_status(project_root, artifact, issues)


def _validate_planning_tree_relationships(
    project_root: Path,
    workstreams: list[_ParsedArtifact],
    work_items: list[_ParsedArtifact],
    issues: list[ValidationIssue],
) -> None:
    typed_workstreams = tuple(
        _workstream_model_from_artifact(artifact)
        for artifact in workstreams
        if artifact.data is not None and isinstance(artifact.data.get("id"), str)
    )
    typed_work_items = tuple(
        _work_item_model_from_artifact(artifact)
        for artifact in work_items
        if artifact.data is not None and isinstance(artifact.data.get("id"), str)
    )

    index = planning_tree.build_planning_tree_from_artifacts(
        workstreams=typed_workstreams,
        work_items=typed_work_items,
    )
    for diagnostic in index.diagnostics:
        issues.append(
            _issue(
                project_root,
                diagnostic.path,
                diagnostic.severity,
                diagnostic.code,
                diagnostic.message,
            )
        )


def _workstream_model_from_artifact(artifact: _ParsedArtifact) -> models.Workstream:
    data = artifact.data or {}
    return models.Workstream(
        path=artifact.path,
        id=_string_value(data, "id"),
        kind=_string_value(data, "kind"),
        title=_string_value(data, "title"),
        status=_string_value(data, "status"),
        stage=_string_value(data, "stage"),
        bucket=None,
        origin=_optional_string_value(data, "origin"),
        parent_id=_optional_string_value(data, "parent_id"),
        children=_string_tuple_value(data, "children"),
        summary=_optional_string_value(data, "summary"),
        rationale=_optional_string_value(data, "rationale"),
        related_focus=_string_tuple_value(data, "related_focus"),
        related_roadmap=_string_tuple_value(data, "related_roadmap"),
        related_design=_string_tuple_value(data, "related_design"),
        work_items=_string_tuple_value(data, "work_items"),
        execution_records=_string_tuple_value(data, "execution_records"),
        evidence=_string_tuple_value(data, "evidence"),
        exit_criteria=_string_tuple_value(data, "exit_criteria"),
        closeout=_optional_string_value(data, "closeout"),
        frontmatter=data,
    )


def _work_item_model_from_artifact(artifact: _ParsedArtifact) -> models.WorkItem:
    data = artifact.data or {}
    return models.WorkItem(
        path=artifact.path,
        id=_string_value(data, "id"),
        title=_string_value(data, "title"),
        type=_string_value(data, "type"),
        status=_string_value(data, "status"),
        priority=_optional_string_value(data, "priority"),
        owner=_optional_string_value(data, "owner"),
        parent_id=_optional_string_value(data, "parent_id"),
        contributors=_string_tuple_value(data, "contributors"),
        assigned_agents=_string_tuple_value(data, "assigned_agents"),
        related_focus=_string_tuple_value(data, "related_focus"),
        related_roadmap=_string_tuple_value(data, "related_roadmap"),
        related_workstreams=_string_tuple_value(data, "related_workstreams"),
        related_design=_string_tuple_value(data, "related_design"),
        depends_on=_string_tuple_value(data, "depends_on"),
        blocked_by=_string_tuple_value(data, "blocked_by"),
        expected_actions=_string_tuple_value(data, "expected_actions"),
        forbidden_actions=_string_tuple_value(data, "forbidden_actions"),
        acceptance=_string_tuple_value(data, "acceptance"),
        required_evidence=_string_tuple_value(data, "required_evidence"),
        artifacts_expected=_string_tuple_value(data, "artifacts_expected"),
        execution_readiness=execution_readiness.from_frontmatter(data),
        frontmatter=data,
    )


def _string_value(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if isinstance(value, str):
        return value
    return ""


def _optional_string_value(data: dict[str, Any], field: str) -> str | None:
    value = data.get(field)
    if isinstance(value, str):
        return value
    return None


def _string_tuple_value(data: dict[str, Any], field: str) -> tuple[str, ...]:
    value = data.get(field)
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _validate_workstream_id_convention(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    if artifact.data is None:
        return
    workstream_id = artifact.data.get("id")
    if not isinstance(workstream_id, str):
        return
    if not workstream_id.startswith("WS-"):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "WORKSTREAM_ID_CONVENTION",
                f"workstream id '{workstream_id}' should use the documented WS- prefix",
            )
        )


def _validate_workstream_bucket_status(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    if artifact.data is None:
        return
    status = artifact.data.get("status")
    if not isinstance(status, str) or status not in WORKSTREAM_STATUS:
        return
    bucket = _workstream_bucket(project_root, artifact.path)
    if bucket is None or bucket == status:
        return
    issues.append(
        _issue(
            project_root,
            artifact.path,
            "warning",
            "WORKSTREAM_BUCKET_STATUS_MISMATCH",
            f"workstream status '{status}' does not match bucket '{bucket}'",
        )
    )


def _workstream_bucket(project_root: Path, path: Path) -> str | None:
    try:
        relative_parts = path.relative_to(project_root / "workstreams").parts
    except ValueError:
        return None
    if not relative_parts:
        return None
    bucket = relative_parts[0]
    if bucket not in WORKSTREAM_BUCKETS:
        return None
    return bucket


def _validate_design_proposal_schema(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _require_fields(project_root, artifact.path, data, {"id", "status"}, issues)
    _validate_design_proposal_type(project_root, artifact, issues)
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "status",
        DESIGN_PROPOSAL_STATUS,
        "DESIGN_PROPOSAL_STATUS_INVALID",
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "implementation_status",
        DESIGN_PROPOSAL_IMPLEMENTATION_STATUS,
        "DESIGN_PROPOSAL_IMPLEMENTATION_STATUS_INVALID",
        issues,
    )

    for field in sorted(DESIGN_PROPOSAL_LIST_FIELDS):
        if field in data and not isinstance(data[field], list):
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "DESIGN_PROPOSAL_LIST_FIELD_INVALID",
                    f"{field} must be a list",
                )
            )
    _check_list_field_items_are_strings(
        project_root,
        artifact.path,
        data,
        DESIGN_PROPOSAL_LIST_FIELDS,
        "DESIGN_PROPOSAL_LIST_FIELD_ITEM_INVALID",
        issues,
    )

    superseded_by = data.get("superseded_by")
    if superseded_by is not None and not isinstance(superseded_by, str):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "DESIGN_PROPOSAL_SUPERSEDED_BY_INVALID",
                "superseded_by must be a string or null",
            )
        )

    if data.get("status") == "accepted":
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "DESIGN_PROPOSAL_LEGACY_ACCEPTED_STATUS",
                "accepted is a legacy spelling; prefer status 'adopted'",
            )
        )

    status = _canonical_design_proposal_status(data.get("status"))
    if status == "adopted" and "implementation_status" not in data:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "DESIGN_PROPOSAL_IMPLEMENTATION_STATUS_MISSING",
                "adopted design proposal is missing implementation_status",
            )
        )
    if data.get("implementation_status") == "implemented":
        implemented_by = data.get("implemented_by")
        evidence = data.get("evidence")
        if not implemented_by and not evidence:
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "warning",
                    "DESIGN_PROPOSAL_IMPLEMENTED_TRACEABILITY_MISSING",
                    (
                        "implemented design proposal has no implemented_by "
                        "or evidence links"
                    ),
                )
            )
    if status == "superseded" and not data.get("superseded_by"):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "DESIGN_PROPOSAL_SUPERSEDED_BY_MISSING",
                "superseded design proposal is missing superseded_by",
            )
        )

    _validate_design_proposal_bucket_status(project_root, artifact, issues)


def _validate_design_proposal_type(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    artifact_type = data.get("type")
    kind = data.get("kind")

    if artifact_type is None and kind is None:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "DESIGN_PROPOSAL_TYPE_MISSING",
                (
                    "design proposal must declare type: design_proposal "
                    "or kind: design_proposal"
                ),
            )
        )
        return

    if artifact_type is not None and artifact_type != "design_proposal":
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "DESIGN_PROPOSAL_TYPE_INVALID",
                "type must be design_proposal when present",
            )
        )
    if kind is not None and kind != "design_proposal":
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "DESIGN_PROPOSAL_KIND_INVALID",
                "kind must be design_proposal when present",
            )
        )
    if artifact_type is not None and kind is not None and artifact_type != kind:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "DESIGN_PROPOSAL_TYPE_KIND_CONFLICT",
                "type and kind must agree when both are present",
            )
        )


def _validate_design_proposal_bucket_status(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    status = _canonical_design_proposal_status(data.get("status"))
    if status not in DESIGN_PROPOSAL_CANONICAL_STATUS:
        return

    bucket = _design_proposal_bucket(project_root, artifact.path)
    if bucket is None:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "DESIGN_PROPOSAL_UNBUCKETED",
                (
                    "design proposal is not under a lifecycle bucket "
                    f"for status '{status}'"
                ),
            )
        )
        return
    if bucket != status:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "DESIGN_PROPOSAL_BUCKET_STATUS_MISMATCH",
                f"design proposal status '{status}' does not match bucket '{bucket}'",
            )
        )


def _design_proposal_bucket(project_root: Path, path: Path) -> str | None:
    try:
        relative_parts = path.relative_to(project_root / "design" / "proposals").parts
    except ValueError:
        return None
    if not relative_parts:
        return None
    bucket = relative_parts[0]
    if bucket not in DESIGN_PROPOSAL_BUCKETS:
        return None
    return bucket


def _canonical_design_proposal_status(value: Any) -> str | None:
    if value == "accepted":
        return "adopted"
    if isinstance(value, str):
        return value
    return None


def _validate_design_proposal_references(
    project_root: Path,
    artifact: _ParsedArtifact,
    work_item_ids: set[str],
    evidence_ids: set[str],
    design_proposal_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "implemented_by",
        work_item_ids,
        "UNKNOWN_DESIGN_PROPOSAL_WORK_ITEM",
        issues,
    )
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "evidence",
        evidence_ids,
        "UNKNOWN_DESIGN_PROPOSAL_EVIDENCE",
        issues,
    )
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "supersedes",
        design_proposal_ids,
        "UNKNOWN_DESIGN_PROPOSAL_SUPERSEDES",
        issues,
    )

    superseded_by = data.get("superseded_by")
    if isinstance(superseded_by, str) and superseded_by not in design_proposal_ids:
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "error",
                "UNKNOWN_DESIGN_PROPOSAL_SUPERSEDED_BY",
                f"superseded_by references unknown id '{superseded_by}'",
            )
        )


def _collect_evidence_ids(
    project_root: Path,
    issues: list[ValidationIssue],
) -> set[str]:
    evidence_ids: set[str] = set()
    evidence_dir = project_root / "evidence"
    if not evidence_dir.exists():
        return evidence_ids

    for path in sorted(evidence_dir.glob("**/*.md")):
        data = _parse_markdown_frontmatter(project_root, path, issues)
        if data is None:
            continue
        evidence_id = data.get("id")
        if isinstance(evidence_id, str):
            evidence_ids.add(evidence_id)
    return evidence_ids


def _validate_work_item_schema(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _require_fields(
        project_root, artifact.path, data, WORK_ITEM_REQUIRED_FIELDS, issues
    )
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "type",
        WORK_ITEM_TYPES,
        "WORK_ITEM_TYPE_INVALID",
        issues,
    )
    _validate_enum(
        project_root,
        artifact.path,
        data,
        "status",
        WORK_ITEM_STATUS,
        "WORK_ITEM_STATUS_INVALID",
        issues,
    )

    for field in sorted(WORK_ITEM_LIST_FIELDS):
        if field in data and not isinstance(data[field], list):
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "WORK_ITEM_LIST_FIELD_INVALID",
                    f"{field} must be a list",
                )
            )
    _check_list_field_items_are_strings(
        project_root,
        artifact.path,
        data,
        WORK_ITEM_LIST_FIELDS,
        "WORK_ITEM_LIST_FIELD_ITEM_INVALID",
        issues,
    )
    _validate_optional_string_field(
        project_root,
        artifact.path,
        data,
        "parent_id",
        "WORK_ITEM_PARENT_ID_INVALID",
        issues,
    )
    for readiness_issue in execution_readiness.validate_frontmatter(
        artifact.path, data
    ):
        issues.append(
            _issue(
                project_root,
                readiness_issue.path,
                readiness_issue.severity,
                readiness_issue.code,
                readiness_issue.message,
            )
        )


def _validate_optional_string_field(
    project_root: Path,
    path: Path,
    data: dict[str, Any],
    field: str,
    issue_code: str,
    issues: list[ValidationIssue],
) -> None:
    value = data.get(field)
    if value is None or isinstance(value, str):
        return
    issues.append(
        _issue(
            project_root,
            path,
            "error",
            issue_code,
            f"{field} must be a string or null",
        )
    )


def _check_list_field_items_are_strings(
    project_root: Path,
    path: Path,
    data: dict[str, Any],
    fields: set[str],
    issue_code: str,
    issues: list[ValidationIssue],
) -> None:
    """Flag list-valued fields whose items aren't strings.

    A common cause: a prose bullet with an unquoted ``key: value`` shape
    (e.g. ``- Some sentence: with a colon``) parses as valid YAML, but as a
    one-entry mapping rather than the plain string the field expects.
    """

    for field in sorted(fields):
        value = data.get(field)
        if not isinstance(value, list):
            continue
        if any(not isinstance(item, str) for item in value):
            issues.append(
                _issue(
                    project_root,
                    path,
                    "error",
                    issue_code,
                    f"{field} must be a list of strings; found a non-string "
                    "item (a bullet with an unquoted 'key: value' shape "
                    "parses as a YAML mapping, not text -- quote it)",
                )
            )


def _validate_work_item_policy_required_fields(
    project_root: Path,
    artifact: _ParsedArtifact,
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}
    _require_fields(
        project_root,
        artifact.path,
        data,
        WORK_ITEM_POLICY_REQUIRED_FIELDS,
        issues,
    )


def _validate_work_item_references(
    project_root: Path,
    artifact: _ParsedArtifact,
    contributor_map: dict[str, _ParsedArtifact],
    work_item_map: dict[str, _ParsedArtifact],
    workstream_ids: set[str],
    focus_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    data = artifact.data or {}

    owner = data.get("owner")
    owner_data = None
    if owner is not None:
        owner_data = _contributor_data(
            project_root,
            artifact.path,
            contributor_map,
            owner,
            "owner",
            issues,
        )
        if owner_data and owner_data.get("type") != "human":
            issues.append(
                _issue(
                    project_root,
                    artifact.path,
                    "error",
                    "OWNER_NOT_HUMAN",
                    f"owner '{owner}' refers to a non-human contributor",
                )
            )
        if owner_data:
            owner_roles = owner_data.get("roles")
            if isinstance(owner_roles, list) and not (
                {"admin", "editor"} & set(owner_roles)
            ):
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "OWNER_ROLE_INSUFFICIENT",
                        f"owner '{owner}' lacks a typical ownership role "
                        "(admin/editor)",
                    )
                )

    contributors = data.get("contributors")
    if contributors is not None and isinstance(contributors, list):
        for contributor_id in contributors:
            _contributor_data(
                project_root,
                artifact.path,
                contributor_map,
                contributor_id,
                "contributors",
                issues,
            )

    assigned_agents = data.get("assigned_agents")
    if assigned_agents is not None and isinstance(assigned_agents, list):
        for contributor_id in assigned_agents:
            contributor_data = _contributor_data(
                project_root,
                artifact.path,
                contributor_map,
                contributor_id,
                "assigned_agents",
                issues,
            )
            if not contributor_data:
                continue
            if contributor_data.get("type") != "agent":
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "error",
                        "ASSIGNED_AGENT_NOT_AGENT",
                        "assigned_agents references non-agent contributor "
                        f"'{contributor_id}'",
                    )
                )
                continue
            roles = contributor_data.get("roles")
            if isinstance(roles, list) and "editor" not in roles:
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "ASSIGNED_AGENT_ROLE_INSUFFICIENT",
                        f"assigned agent '{contributor_id}' lacks a typical "
                        "execution role (editor)",
                    )
                )
            if contributor_data.get("execution_mode") == "human_orchestrated":
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "ASSIGNED_AGENT_HUMAN_ORCHESTRATED",
                        f"assigned agent '{contributor_id}' is human_orchestrated",
                    )
                )
            if contributor_data.get("status") == "inactive":
                issues.append(
                    _issue(
                        project_root,
                        artifact.path,
                        "warning",
                        "ASSIGNED_AGENT_INACTIVE",
                        f"assigned agent '{contributor_id}' is inactive",
                    )
                )

    if (
        owner is not None
        and isinstance(contributors, list)
        and owner not in contributors
    ):
        issues.append(
            _issue(
                project_root,
                artifact.path,
                "warning",
                "OWNER_NOT_IN_CONTRIBUTORS",
                f"owner '{owner}' is not listed in contributors",
            )
        )

    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "depends_on",
        set(work_item_map),
        "UNKNOWN_DEPENDENCY",
        issues,
    )
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "blocked_by",
        set(work_item_map),
        "UNKNOWN_BLOCKER",
        issues,
    )
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "related_focus",
        focus_ids,
        "UNKNOWN_RELATED_FOCUS",
        issues,
    )
    _validate_relation_field(
        project_root,
        artifact.path,
        data,
        "related_workstreams",
        workstream_ids,
        "UNKNOWN_RELATED_WORKSTREAM",
        issues,
    )


def _validate_relation_field(
    project_root: Path,
    path: Path,
    data: dict[str, Any],
    field: str,
    known_values: set[str],
    issue_code: str,
    issues: list[ValidationIssue],
) -> None:
    values = data.get(field)
    if not isinstance(values, list):
        return
    for value in values:
        if isinstance(value, str) and value not in known_values:
            issues.append(
                _issue(
                    project_root,
                    path,
                    "error",
                    issue_code,
                    f"{field} references unknown id '{value}'",
                )
            )


def _contributor_data(
    project_root: Path,
    path: Path,
    contributor_map: dict[str, _ParsedArtifact],
    contributor_id: Any,
    field_name: str,
    issues: list[ValidationIssue],
) -> dict[str, Any] | None:
    if not isinstance(contributor_id, str):
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                "CONTRIBUTOR_REFERENCE_INVALID",
                f"{field_name} contains a non-string contributor reference",
            )
        )
        return None

    contributor = contributor_map.get(contributor_id)
    if contributor is None:
        code = {
            "owner": "UNKNOWN_OWNER",
            "contributors": "UNKNOWN_CONTRIBUTOR",
            "assigned_agents": "UNKNOWN_ASSIGNED_AGENT",
        }.get(field_name, "UNKNOWN_CONTRIBUTOR_REFERENCE")
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                code,
                f"{field_name} references unknown contributor '{contributor_id}'",
            )
        )
        return None
    return contributor.data


def _require_fields(
    project_root: Path,
    path: Path,
    data: dict[str, Any],
    required_fields: set[str],
    issues: list[ValidationIssue],
) -> None:
    for field in sorted(required_fields):
        if field not in data:
            issues.append(
                _issue(
                    project_root,
                    path,
                    "error",
                    "MISSING_REQUIRED_FIELD",
                    f"missing required field '{field}'",
                )
            )


def _validate_enum(
    project_root: Path,
    path: Path,
    data: dict[str, Any],
    field: str,
    valid_values: set[str],
    issue_code: str,
    issues: list[ValidationIssue],
) -> None:
    if field not in data:
        return

    value = data.get(field)
    if value is None:
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                issue_code,
                f"invalid value 'null' for {field}",
            )
        )
        return
    if not isinstance(value, str):
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                issue_code,
                f"invalid non-string value for {field}: {type(value).__name__}",
            )
        )
        return
    if value not in valid_values:
        issues.append(
            _issue(
                project_root,
                path,
                "error",
                issue_code,
                f"invalid value '{value}' for {field}",
            )
        )


def _issue(
    project_root: Path,
    path: Path,
    severity: str,
    code: str,
    message: str,
) -> ValidationIssue:
    return ValidationIssue(
        file=_issue_file(project_root, path),
        severity=severity,
        code=code,
        message=message,
    )


def _issue_file(project_root: Path, path: Path) -> str:
    """``path`` relative to the project. A symlink that leads out of the
    project, or loops, is named by its own location instead of its target's."""

    root = project_root.resolve()
    try:
        return str(path.resolve().relative_to(root))
    except (OSError, RuntimeError, ValueError):
        pass
    try:
        return str(path.absolute().relative_to(root))
    except ValueError:
        return str(path)


def format_report(report: ValidationReport) -> str:
    lines = [
        "Validation completed: "
        f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)"
    ]

    if report.errors:
        lines.append("\nErrors:")
        for issue in report.errors:
            lines.append(f"- [{issue.code}] {issue.file}: {issue.message}")

    if report.warnings:
        lines.append("\nWarnings:")
        for issue in report.warnings:
            lines.append(f"- [{issue.code}] {issue.file}: {issue.message}")

    return "\n".join(lines)

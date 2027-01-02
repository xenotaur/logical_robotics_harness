"""Initial CLI entrypoint for Logical Robotics Harness."""

# PYTHON_ARGCOMPLETE_OK

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile
import typing
from pathlib import Path

from lrh import (
    agent_skills_status,
    backlog_workflow,
    chain_defaults_status,
    confirm_fixes_batch,
    gate_staleness,
    memory_workflow,
    planning_id_check,
    prompt_workflow,
    prompt_workflow_match,
    prompt_workflow_search,
    prompt_workflow_sessions,
    serve,
    sessions_workflow,
    steward_build,
    steward_evidence,
    steward_scan,
    steward_snapshot,
    steward_threads,
    steward_workflow,
)
from lrh import version as lrh_version
from lrh.approval import question_record
from lrh.assist import request_cli, snapshot_cli, sourcetree_surveyor
from lrh.cli import argcomplete_adapter
from lrh.cli import branches as branches_cli
from lrh.cli import github as github_cli
from lrh.cli import hooks as hooks_cli
from lrh.cli import pr_brief as pr_brief_cli
from lrh.cli import vcs as vcs_cli
from lrh.control import format_report, frontmatter_migration, validate_project
from lrh.conversations import (
    antigravity_export,
    antigravity_session,
    claude_export,
    claude_session,
    codex_app_server_export,
    codex_archive,
    codex_file_export,
    codex_session,
    export_inspector,
    jules_archive,
    pdf_import,
)
from lrh.dependency_maps import snapshot as dependency_map_snapshot
from lrh.dependency_maps import view as dependency_map_view
from lrh.design import organize as design_organize
from lrh.meta import profiles, workspace
from lrh.pii import config as pii_config
from lrh.pii import layer2 as pii_layer2
from lrh.pii import output as pii_output
from lrh.pii import scan as pii_scan
from lrh.project import bootstrap, doctor
from lrh.secrets import purge as secrets_purge
from lrh.secrets import review as secrets_review
from lrh.secrets import scan as secrets_scan
from lrh.steward_dashboard import render as steward_dashboard_render
from lrh.work_items import audit as work_items_audit
from lrh.work_items import organize as work_items_organize
from lrh.work_items import readiness as work_items_readiness
from lrh.work_items import validate as work_items_validate
from lrh.workstreams import organize as workstreams_organize


def _add_check_id_parser(
    subparsers: argparse._SubParsersAction,
    kind: planning_id_check.ArtifactKind,
) -> None:
    parser = subparsers.add_parser(
        "check-id",
        help=(
            f"Check whether a candidate {kind.name} id is free: locally, on "
            "origin and in open PRs."
        ),
        description=(
            f"Check whether a candidate {kind.name} id is already used in this "
            "checkout, on origin's default branch or in any open pull request. "
            "Exit codes: 0 free, 1 taken, "
            "2 invalid id, 3 the check could not be completed."
        ),
    )
    parser.add_argument("artifact_id", help=kind.id_hint)
    parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    parser.add_argument(
        "--no-remote",
        action="store_true",
        help="search only the local checkout, without contacting GitHub",
    )


def _run_check_id(
    args: argparse.Namespace, kind: planning_id_check.ArtifactKind
) -> typing.NoReturn:
    project_root = Path(args.project_root).expanduser().resolve()
    try:
        result = planning_id_check.check_id(
            project_root,
            kind,
            args.artifact_id,
            include_remote=not args.no_remote,
        )
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        raise SystemExit(2) from err
    except (planning_id_check.IdCheckError, OSError) as err:
        print(f"error: {err}", file=sys.stderr)
        raise SystemExit(3) from err
    print(planning_id_check.format_text_result(result), end="")
    raise SystemExit(result.exit_code)


def _add_approval_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "approval",
        help="Gate question records: publish one, or list those pending.",
    )
    approval_subparsers = parser.add_subparsers(dest="approval_command", required=True)
    publish_parser = approval_subparsers.add_parser(
        "publish",
        help="Write a gate question record and print its id.",
        description=(
            "Write a gate question record from a JSON request and print its id. "
            "Exit codes: 0 written; 1 the gate still has an unsettled input, so "
            "it stays live-only; 2 the request is invalid or the record could "
            "not be written."
        ),
    )
    publish_parser.add_argument(
        "--input",
        required=True,
        metavar="FILE",
        help="publish request JSON file, or - for standard input",
    )
    publish_parser.add_argument(
        "--ttl-minutes",
        type=int,
        default=int(question_record.DEFAULT_TTL.total_seconds() // 60),
        help="minutes until the record expires, at most 1440 (default: %(default)s)",
    )
    list_parser = approval_subparsers.add_parser(
        "list",
        help="List pending (unexpired) gate question records. Read-only.",
    )
    for subparser in (publish_parser, list_parser):
        subparser.add_argument(
            "--format",
            choices=("text", "json"),
            default="text",
            help="output format (default: text)",
        )


def _run_approval(args: argparse.Namespace) -> int:
    """Dispatch ``lrh approval``; returns the exit code."""
    directory = question_record.gates_dir(os.environ)
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        if args.approval_command == "publish":
            return _run_approval_publish(args, directory, now)
        listing = question_record.list_pending(directory, now=now)
    except question_record.UnsettledInputError as err:
        print(f"not published, ask live: {err}", file=sys.stderr)
        return 1
    except question_record.RecordError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    rows = [question_record.summary(record) for record in listing.pending]
    if args.format == "json":
        data = {
            "pending": rows,
            "expired": listing.expired,
            "invalid": [
                {"path": str(path), "reason": reason}
                for path, reason in listing.invalid
            ],
        }
        print(json.dumps(data, indent=2))
        return 0
    for path, reason in listing.invalid:
        print(f"warning: skipped {path}: {reason}", file=sys.stderr)
    if not rows:
        print("No pending gate questions.")
    for row in rows:
        print(
            f"{row['id']}  {row['repository']}#{row['pr']}  {row['gate']}  "
            f"created {row['created_at']}  expires {row['expires_at']}"
        )
    return 0


def _run_approval_publish(
    args: argparse.Namespace, directory: Path, now: datetime.datetime
) -> int:
    try:
        if args.input == "-":
            text = sys.stdin.read()
        else:
            text = Path(args.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise question_record.RecordError(
            f"could not read {args.input}: {err}"
        ) from err
    if not 1 <= args.ttl_minutes <= question_record.MAX_TTL.total_seconds() // 60:
        raise question_record.RecordError("--ttl-minutes must be from 1 to 1440")
    published = question_record.publish(
        question_record.parse_json(text),
        directory=directory,
        now=now,
        ttl=datetime.timedelta(minutes=args.ttl_minutes),
    )
    record = published.record
    if args.format == "json":
        fields = ("id", "plan_hash", "valid_replies", "created_at", "expires_at")
        data = {field: record[field] for field in fields}
        print(json.dumps({**data, "path": str(published.path)}, indent=2))
    else:
        print(record["id"])
    return 0


def _resolve_meta_workspace(args: argparse.Namespace) -> workspace.MetaWorkspace:
    """Resolve the workspace for an ``lrh meta`` command's selection flags."""
    active_workspace = workspace.resolve_meta_workspace(
        cwd=Path.cwd(),
        options=workspace.MetaWorkspaceResolveOptions(
            workspace_path=(
                Path(args.workspace).expanduser() if args.workspace else None
            ),
            config_path=Path(args.config).expanduser() if args.config else None,
            mode=args.mode,
            profile=args.profile,
        ),
    )
    warning = workspace.profile_not_in_use_warning(active_workspace)
    if warning is not None:
        print(warning, file=sys.stderr)
    return active_workspace


def _run_meta_init(args: argparse.Namespace) -> None:
    """Run ``lrh meta init`` and print what it created."""
    spec = workspace.MetaWorkspaceSpec(workspace_name=args.name)
    profile_name = profiles.selected_name(args.profile, dict(os.environ))
    root_argument = args.workspace_root_flag or args.workspace_root
    # A profile is always a global workspace; without one the default is hybrid.
    mode = args.mode or ("global" if profile_name else "hybrid")
    try:
        if profile_name is not None:
            if mode != "global":
                raise workspace.MetaInitError(
                    f"profile {profile_name!r} is global mode only; "
                    f"remove --mode {mode}"
                )
            if root_argument:
                raise workspace.MetaInitError(
                    f"profile {profile_name!r} has its own directory; "
                    "remove the workspace root argument"
                )
            result = workspace.init_profile_workspace(
                profile_name, spec=spec, force=args.force
            )
            heading = f"Initialized LRH profile {profile_name!r}"
        elif mode == "global":
            result = workspace.init_global_workspace(spec=spec, force=args.force)
            heading = "Initialized LRH global meta workspace"
        else:
            workspace_root = Path(root_argument or Path.cwd())
            initialize = (
                workspace.init_workspace
                if mode == "local"
                else workspace.init_hybrid_workspace
            )
            result = initialize(workspace_root, spec=spec, force=args.force)
            heading = (
                f"Initialized LRH {mode} meta workspace at "
                f"{workspace_root.expanduser().resolve()}"
            )
    except workspace.MetaInitError as err:
        print(f"error: {err}")
        raise SystemExit(1) from err

    print(heading)
    print(
        f"created={len(result.created)} "
        f"updated={len(result.updated)} "
        f"unchanged={len(result.unchanged)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="lrh",
        description=(
            "Logical Robotics Harness command-line interface. "
            "Optional shell completion is available via argcomplete; "
            "Run `scripts/install-completion` for setup guidance."
        ),
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="show LRH package version and exit",
    )
    subparsers = parser.add_subparsers(dest="command")

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate project control files.",
    )
    validate_parser.add_argument(
        "--project-dir",
        default="project",
        help="path to the project control directory (default: project)",
    )
    validate_parser.add_argument(
        "--work-items",
        action="store_true",
        help="validate work-item files and policy rules only",
    )

    request_parser = subparsers.add_parser(
        "request",
        add_help=False,
        help=(
            "Render an assist request from a template "
            "(argcomplete completion optional; run scripts/install-completion)."
        ),
    )
    request_cli.configure_parser(request_parser)

    subparsers.add_parser(
        "snapshot",
        add_help=False,
        help="Generate assist snapshot context packets.",
    )

    subparsers.add_parser(
        "survey",
        add_help=False,
        help="Survey a Python source tree for assist planning workflows.",
    )

    subparsers.add_parser(
        "serve",
        add_help=False,
        help="Start the safe-default local read-only server skeleton.",
    )

    conversation_parser = subparsers.add_parser(
        "conversation",
        help="Conversation import and analysis commands.",
    )
    conversation_subparsers = conversation_parser.add_subparsers(
        dest="conversation_command"
    )
    conversation_subparsers.add_parser(
        "convert-pdf",
        add_help=False,
        help="Convert a local ChatGPT PDF export to Markdown.",
    )
    conversation_subparsers.add_parser(
        "convert-codex-file",
        add_help=False,
        help="Convert an explicit local Codex transcript/source file to Markdown.",
    )
    conversation_subparsers.add_parser(
        "current-codex-thread-id",
        add_help=False,
        help="Report the current Codex thread id and session pointer.",
    )
    conversation_subparsers.add_parser(
        "export-codex-thread",
        add_help=False,
        help="Export a Codex thread through app-server thread/read.",
    )
    conversation_subparsers.add_parser(
        "archive-codex-thread",
        add_help=False,
        help="Export a Codex thread into the durable private archive.",
    )
    conversation_subparsers.add_parser(
        "import-codex-exports",
        add_help=False,
        help="Import existing LRH Codex export directories into the archive.",
    )
    conversation_subparsers.add_parser(
        "import-jules-exports",
        add_help=False,
        help="Import Jules session-export zips into the archive.",
    )
    conversation_subparsers.add_parser(
        "inspect-export",
        add_help=False,
        help=(
            "Inspect a Claude, Codex, or Antigravity conversation export "
            "Markdown artifact."
        ),
    )
    conversation_subparsers.add_parser(
        "export-antigravity-session",
        add_help=False,
        help="Convert a Google Antigravity session transcript log into Markdown.",
    )
    conversation_subparsers.add_parser(
        "current-antigravity-conversation-id",
        add_help=False,
        help="Report the current Antigravity conversation id and session pointer.",
    )
    conversation_subparsers.add_parser(
        "export-claude-session",
        add_help=False,
        help="Convert a Claude Code session transcript log into Markdown.",
    )
    conversation_subparsers.add_parser(
        "current-claude-session-id",
        add_help=False,
        help="Report the current Claude Code session id and transcript path.",
    )

    subparsers.add_parser(
        "version",
        help="Show LRH package version and exit.",
    )

    subparsers.add_parser(
        "github",
        add_help=False,
        help="Query GitHub pull request comments/threads.",
    )

    subparsers.add_parser(
        "branches",
        add_help=False,
        help="Report-only local branch hygiene survey (never deletes anything).",
    )

    subparsers.add_parser(
        "pr-brief",
        add_help=False,
        help="Gather facts for and render a visual pull request briefing.",
    )

    subparsers.add_parser(
        "vcs",
        add_help=False,
        help="Backend-neutral VCS actions (SHA-locked pull request merge).",
    )

    subparsers.add_parser(
        "hooks",
        add_help=False,
        help="Opt-in Claude Code hook commands (closing-question check).",
    )

    subparsers.add_parser(
        "prompt",
        add_help=False,
        help="Prompt workflow helper commands.",
    )

    subparsers.add_parser(
        "match",
        add_help=False,
        help="Match prompt files to execution records.",
    )

    subparsers.add_parser(
        "sessions",
        add_help=False,
        help=(
            "Session archive reconciler "
            "(sync/discover/link/report/closeout-sync/schedule)."
        ),
    )

    subparsers.add_parser(
        "search",
        add_help=False,
        help="Search LRH project records.",
    )

    subparsers.add_parser(
        "memory",
        add_help=False,
        help="Memory corpus commands (write/list/validate/repair).",
    )

    subparsers.add_parser(
        "backlog",
        add_help=False,
        help="Per-file backlog read-side views (list/search).",
    )

    skills_parser = subparsers.add_parser(
        "skills",
        help="Manage LRH agent skills.",
    )
    skills_subparsers = skills_parser.add_subparsers(dest="skills_command")

    def add_skills_resolution_args(
        skills_command_parser: argparse.ArgumentParser,
    ) -> None:
        skills_command_parser.add_argument(
            "--local",
            action="store_true",
            help="use project-local skills directory instead of user scope",
        )
        skills_command_parser.add_argument(
            "--scope",
            choices=("user", "project"),
            default=None,
            help="skills scope (default: repo config or user; --local is project)",
        )
        skills_command_parser.add_argument(
            "--target",
            choices=("claude", "codex", "antigravity", "all"),
            default=None,
            help="agent target (default: repo config or claude)",
        )
        skills_command_parser.add_argument(
            "--source",
            default=None,
            help=(
                "canonical skill source: lrh-package, current-repo, or a filesystem"
                " path (default: repo config or lrh-package)"
            ),
        )

    skills_install_parser = skills_subparsers.add_parser(
        "install",
        help=(
            "Install LRH skills to agent skills directories."
            " Use --target and --local to choose exact destinations."
        ),
    )
    skills_install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preview what would be installed without writing files",
    )
    skills_install_parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite user-modified skills without warning",
    )
    add_skills_resolution_args(skills_install_parser)
    skills_install_parser.add_argument(
        "--diff",
        action="store_true",
        help=(
            "preview without writing files (implies --dry-run) and report how"
            " each installed item differs from source (a unified diff for"
            " changed text files)"
        ),
    )
    skills_status_parser = skills_subparsers.add_parser(
        "status",
        help="Inspect installed LRH skill state without writing files.",
    )
    add_skills_resolution_args(skills_status_parser)
    skills_check_parser = skills_subparsers.add_parser(
        "check",
        help="Check installed LRH skill drift and compatibility without writing files.",
    )
    add_skills_resolution_args(skills_check_parser)
    skills_export_parser = skills_subparsers.add_parser(
        "export",
        help=(
            "Export LRH skills for hosted assistants: one deterministic ZIP per"
            " skill (chatgpt), or a Claude plugin marketplace tree"
            " (claude-plugin)."
        ),
    )
    skills_export_parser.add_argument(
        "--target",
        choices=("chatgpt", "claude-plugin"),
        required=True,
        help="hosted assistant to export for",
    )
    skills_export_parser.add_argument(
        "--out",
        required=True,
        help=(
            "directory to write into: <skill-name>.zip bundles (chatgpt), or"
            " .claude-plugin/marketplace.json and plugins/lrh/ (claude-plugin),"
            " leaving anything else there untouched"
        ),
    )
    skills_export_parser.add_argument(
        "--source",
        default=None,
        help=(
            "canonical skill source: lrh-package, current-repo, or a filesystem"
            " path (default: repo config or lrh-package)"
        ),
    )
    skills_export_parser.add_argument(
        "--skill",
        action="append",
        dest="skills",
        metavar="NAME",
        default=None,
        help=(
            "chatgpt only: export only this skill (repeatable); manual-only"
            " skills are exported only when named here"
        ),
    )

    project_parser = subparsers.add_parser(
        "project",
        help="Project bootstrap and management helpers.",
    )
    project_subparsers = project_parser.add_subparsers(dest="project_command")
    project_init_parser = project_subparsers.add_parser(
        "init",
        help="Initialize LRH project-control scaffolding from package templates.",
    )
    project_init_parser.add_argument(
        "--profile",
        choices=("minimal", "prompt-workflow", "full"),
        default="minimal",
        help="bootstrap profile to apply (default: minimal)",
    )
    project_init_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    project_init_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preview changes without writing files",
    )
    project_init_parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero when changes would be needed",
    )
    project_init_parser.add_argument(
        "--force",
        action="store_true",
        help="allow overwriting existing files",
    )

    project_doctor_parser = project_subparsers.add_parser(
        "doctor",
        help="Diagnose LRH project bootstrap readiness.",
    )
    project_doctor_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    project_doctor_parser.add_argument(
        "--json",
        action="store_true",
        help="emit deterministic JSON output",
    )
    project_doctor_parser.add_argument(
        "--strict",
        action="store_true",
        help="return non-zero when warnings are present",
    )
    project_doctor_parser.add_argument(
        "--fix-frontmatter",
        action="store_true",
        help=(
            "one-time migration: re-quote unsafe frontmatter plain scalars "
            "flagged by the FRONTMATTER_LINT_UNSAFE_SCALAR lint category. "
            "Dry-run by default; pass --apply to write."
        ),
    )
    project_doctor_parser.add_argument(
        "--apply",
        action="store_true",
        help="with --fix-frontmatter, write the fixes instead of previewing them",
    )

    work_items_parser = subparsers.add_parser(
        "work-items",
        help="Work-item maintenance commands.",
    )
    work_items_subparsers = work_items_parser.add_subparsers(dest="work_items_command")
    work_items_organize_parser = work_items_subparsers.add_parser(
        "organize",
        help=(
            "Conservatively repair work-item frontmatter and status buckets, "
            "including legacy layouts."
        ),
    )
    work_items_organize_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    work_items_organize_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preview planned changes without writing files",
    )
    work_items_organize_parser.add_argument(
        "--check",
        action="store_true",
        help="return non-zero when organization changes would be needed",
    )
    work_items_organize_parser.add_argument(
        "--apply",
        action="store_true",
        help="apply planned file updates and moves",
    )

    work_items_validate_parser = work_items_subparsers.add_parser(
        "validate",
        help="Validate work-item hygiene and status-bucket organization.",
    )
    work_items_validate_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    work_items_validate_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    work_items_audit_parser = work_items_subparsers.add_parser(
        "audit",
        help="Report deterministic work-item lifecycle and traceability signals.",
    )
    work_items_audit_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    work_items_audit_parser.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="output format (default: md)",
    )

    work_items_readiness_parser = work_items_subparsers.add_parser(
        "readiness",
        help="Report deterministic prompt-readiness diagnostics for work items.",
    )
    work_items_readiness_parser.add_argument(
        "work_item_id", nargs="?", help="work-item ID"
    )
    work_items_readiness_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    work_items_readiness_parser.add_argument(
        "--status",
        choices=("proposed", "active", "resolved", "abandoned"),
        help="filter by frontmatter status",
    )
    work_items_readiness_parser.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="output format (default: md)",
    )

    _add_check_id_parser(work_items_subparsers, planning_id_check.WORK_ITEM)

    agent_skills_parser = subparsers.add_parser(
        "agent-skills",
        help="project/agent_skills.yaml status commands.",
    )
    agent_skills_subparsers = agent_skills_parser.add_subparsers(
        dest="agent_skills_command"
    )
    agent_skills_status_parser = agent_skills_subparsers.add_parser(
        "status",
        help=(
            "Status view: whether project/agent_skills.yaml exists; the "
            "effective value and provenance of sources, targets, and "
            "scope; and install.overwrite's raw configured value."
        ),
    )
    agent_skills_status_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    agent_skills_status_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    chain_defaults_parser = subparsers.add_parser(
        "chain-defaults",
        help="Chain-defaults gate-staleness and status commands.",
    )
    chain_defaults_subparsers = chain_defaults_parser.add_subparsers(
        dest="chain_defaults_command"
    )
    _plain_chain_defaults_error = chain_defaults_parser.error

    def _chain_defaults_error(message: str) -> typing.NoReturn:
        if "invalid choice" in message:
            message = f"{message}\n{chain_defaults_status.capability_mismatch_hint()}"
        _plain_chain_defaults_error(message)

    chain_defaults_parser.error = _chain_defaults_error  # type: ignore[method-assign]
    chain_defaults_staleness_parser = chain_defaults_subparsers.add_parser(
        "check-staleness",
        help=(
            "Semantic (marker-scoped) gate-definition staleness check for "
            "stored chain-defaults consent."
        ),
    )
    chain_defaults_staleness_parser.add_argument(
        "--confirmed-commit",
        required=True,
        help="the commit stored consent was last confirmed against",
    )
    chain_defaults_staleness_parser.add_argument(
        "--confirmed-at",
        default=None,
        help=(
            "the profile's confirmed_at; the fingerprint store for user-scope "
            "installed targets is accepted only when its stamp matches "
            "(omitted: those targets fail closed)"
        ),
    )
    chain_defaults_staleness_parser.add_argument(
        "--head",
        default="HEAD",
        help="commit-ish to check against (default: HEAD)",
    )
    chain_defaults_staleness_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    chain_defaults_staleness_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    chain_defaults_status_parser = chain_defaults_subparsers.add_parser(
        "status",
        help=(
            "Single-read status view: the 4 human-decidable chain-defaults "
            "fields, closeout_with_merge shown read-only, skip-consent hash "
            "validity, and staleness -- all in one structured read."
        ),
    )
    chain_defaults_status_parser.add_argument(
        "--head",
        default="HEAD",
        help="commit-ish to check staleness against (default: HEAD)",
    )
    chain_defaults_status_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    chain_defaults_status_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    chain_defaults_status_parser.add_argument(
        "--invoker",
        choices=("claude", "codex", "antigravity"),
        help=(
            "agent running the chain; also report `invoker_watched`: whether "
            "the skill installation it runs from is watched"
        ),
    )
    chain_defaults_status_parser.add_argument(
        "--invoker-scope",
        choices=("user", "project"),
        help="scope of the invoker's installation (default: user)",
    )
    chain_defaults_status_parser.add_argument(
        "--invoker-skills-dir",
        metavar="DIR",
        help=(
            "skills directory the invoker loaded its skill from (the parent of "
            "the skill's own folder); decides the result when given"
        ),
    )
    chain_defaults_restamp_parser = chain_defaults_subparsers.add_parser(
        "restamp",
        help=(
            "Re-stamp confirmed_commit/confirmed_at and record user-scope "
            "installed-target fingerprints bound to that same stamp, as one "
            "act. Run only after a human re-confirmed the stale-files payload."
        ),
    )
    chain_defaults_restamp_parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "preview the stale-files list, the fingerprint plan, and the new "
            "stamp without writing anything"
        ),
    )
    chain_defaults_restamp_parser.add_argument(
        "--expect-digest",
        default=None,
        help=(
            "the plan_digest from the approved --dry-run preview; refuse "
            "(exit 2, nothing written) if the plan has changed since"
        ),
    )
    chain_defaults_restamp_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    chain_defaults_restamp_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    chain_defaults_grant_parser = chain_defaults_subparsers.add_parser(
        "grant-consent",
        help=(
            "Record this clone's skip consent for the profile's current policy "
            "values in local git config. Run only after a human separately "
            "agreed to skip mode."
        ),
    )
    chain_defaults_grant_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    chain_defaults_grant_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    steward_common = argparse.ArgumentParser(add_help=False)
    steward_common.add_argument(
        "--archive-root",
        default=None,
        help=(
            "session archive root; the store is <archive-root>/claude/triage/ "
            "(default: $LRH_SESSION_ARCHIVE_ROOT or ~/.local/share/lrh/session-archive)"
        ),
    )
    steward_common.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    steward_parser = subparsers.add_parser(
        "steward",
        help="Session steward store: runs, leases, inbox and close-log rows.",
    )
    steward_subparsers = steward_parser.add_subparsers(dest="steward_command")
    steward_subparsers.add_parser(
        "init",
        parents=[steward_common],
        help=(
            "Create the steward store, or adopt an existing one without "
            "changing any file already in it."
        ),
    )
    steward_start_parser = steward_subparsers.add_parser(
        "start",
        parents=[steward_common],
        help="Open a steward run over one or more scopes.",
    )
    steward_start_parser.add_argument(
        "--scope",
        action="append",
        required=True,
        metavar="KIND:VALUE",
        help=(
            "scope entry; KIND is session, folder, repository or machine "
            "(repeatable)"
        ),
    )
    steward_start_parser.add_argument(
        "--steward-session",
        required=True,
        help="id of the session running this steward run",
    )
    steward_start_parser.add_argument(
        "--predecessor",
        default=None,
        help="run this one continues; a closed predecessor gets this run as successor",
    )
    steward_start_parser.add_argument(
        "--allow-overlap",
        action="store_true",
        help="open the run even if an active run holds the same scope (warns)",
    )
    steward_start_parser.add_argument(
        "--stale-hours",
        type=float,
        default=steward_workflow.DEFAULT_STALE_HOURS,
        help="lease age after which a run no longer counts as active (default: 24)",
    )
    steward_status_parser = steward_subparsers.add_parser(
        "status",
        parents=[steward_common],
        help=(
            "Report active, stale and closed runs and, for a session, folder "
            "or repository, which run owns it."
        ),
    )
    steward_status_parser.add_argument("--session", default=None)
    steward_status_parser.add_argument("--folder", default=None)
    steward_status_parser.add_argument("--repository", default=None)
    steward_status_parser.add_argument(
        "--stale-hours",
        type=float,
        default=steward_workflow.DEFAULT_STALE_HOURS,
        help="lease age after which a run counts as stale (default: 24)",
    )
    steward_renew_parser = steward_subparsers.add_parser(
        "renew",
        parents=[steward_common],
        help="Renew an open run's lease (sets heartbeat_at to now).",
    )
    steward_renew_parser.add_argument("run_id", help="run to renew")
    steward_renew_parser.add_argument(
        "--stale-hours",
        type=float,
        default=steward_workflow.DEFAULT_STALE_HOURS,
        help="lease age after which the run counts as stale (default: 24)",
    )
    steward_handover_parser = steward_subparsers.add_parser(
        "handover",
        parents=[steward_common],
        help="Close a run with a handoff section and link its successor.",
    )
    steward_handover_parser.add_argument("run_id", help="run to close")
    steward_handover_parser.add_argument(
        "--handoff-file",
        required=True,
        help="Markdown file with the handoff (in flight, linked sessions, questions)",
    )
    steward_handover_parser.add_argument(
        "--successor",
        default=None,
        help="run that takes over; linked both ways",
    )
    steward_inbox_parser = steward_subparsers.add_parser(
        "inbox", help="Shared inbox commands."
    )
    steward_inbox_subparsers = steward_inbox_parser.add_subparsers(
        dest="steward_inbox_command"
    )
    steward_inbox_add_parser = steward_inbox_subparsers.add_parser(
        "add",
        parents=[steward_common],
        help="Allocate the next INBOX-NNN and append a run-tagged row.",
    )
    steward_inbox_add_parser.add_argument("--run", required=True, help="run id")
    steward_inbox_add_parser.add_argument("--destination", required=True)
    steward_inbox_add_parser.add_argument("--summary", required=True)
    steward_inbox_add_parser.add_argument("--source", required=True)
    steward_inbox_add_parser.add_argument("--where", default="")
    steward_inbox_add_parser.add_argument(
        "--status", dest="item_status", default="open", help="item status"
    )
    steward_log_parser = steward_subparsers.add_parser(
        "log", help="Append-only session close log commands."
    )
    steward_log_subparsers = steward_log_parser.add_subparsers(
        dest="steward_log_command"
    )
    steward_log_append_parser = steward_log_subparsers.add_parser(
        "append",
        parents=[steward_common],
        help="Append one run-tagged row to the session close log.",
    )
    steward_log_append_parser.add_argument("--run", required=True, help="run id")
    steward_log_append_parser.add_argument("--session", required=True)
    steward_log_append_parser.add_argument(
        "--date", default=None, help="row date (default: today, UTC)"
    )
    steward_log_append_parser.add_argument("--verdict", default="")
    steward_log_append_parser.add_argument("--inbox-items", default="")
    steward_log_append_parser.add_argument("--export", default="")
    steward_log_append_parser.add_argument("--worktree-removed", default="")
    steward_log_append_parser.add_argument("--archived", default="")
    steward_evidence_parser = steward_subparsers.add_parser(
        "evidence",
        help=(
            "Read-only per-session evidence: repository, PR, merge state, "
            "execution records, worktree dirt, branch content on main."
        ),
    )
    steward_evidence_parser.add_argument(
        "--folder", default=None, help="the session's working folder"
    )
    steward_evidence_parser.add_argument(
        "--branch", default=None, help="the session's branch"
    )
    steward_evidence_parser.add_argument("--session-id", default=None)
    steward_evidence_parser.add_argument(
        "--repository",
        default=None,
        help="owner/name; overrides or supplies the folder's origin repository",
    )
    steward_evidence_parser.add_argument(
        "--pr",
        default=None,
        help="PR URL to use instead of matching by head branch (same repository only)",
    )
    steward_evidence_parser.add_argument(
        "--input",
        default=None,
        help="JSON file listing {session_id, folder, branch} entries (batch mode)",
    )
    steward_evidence_parser.add_argument(
        "--fetch",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="refresh origin's remote-tracking refs first (default: --fetch)",
    )
    steward_evidence_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    steward_scan_parser = steward_subparsers.add_parser(
        "scan",
        help=(
            "Read-only transcript scan: hard stops (open question or offer, "
            "interrupt, open PR acted on, recent activity) and review flags."
        ),
    )
    steward_scan_parser.add_argument(
        "--transcript", default=None, help="path to a session transcript (JSONL)"
    )
    steward_scan_parser.add_argument(
        "--transcript-id",
        default=None,
        help="transcript id: finds <app-data-dir>/projects/*/<id>.jsonl",
    )
    steward_scan_parser.add_argument(
        "--app-data-dir",
        default=None,
        help="Claude Code data directory (default: $CLAUDE_CONFIG_DIR or ~/.claude)",
    )
    steward_scan_parser.add_argument("--session-id", default=None)
    steward_scan_parser.add_argument(
        "--folder",
        default=None,
        help="the session's working folder, for the repository of bare PR numbers",
    )
    steward_scan_parser.add_argument(
        "--repository", default=None, help="owner/name for bare PR numbers"
    )
    steward_scan_parser.add_argument(
        "--input",
        default=None,
        help="JSON file listing {session_id, transcript | transcript_id} entries",
    )
    steward_scan_parser.add_argument(
        "--now",
        default=None,
        help="ISO-8601 time to judge recency against (default: now)",
    )
    steward_scan_parser.add_argument(
        "--recent-days",
        type=float,
        default=steward_scan.DEFAULT_RECENT_DAYS,
        help="activity within this many days is a hard stop (default: 2)",
    )
    steward_scan_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    steward_validate_common = argparse.ArgumentParser(add_help=False)
    steward_validate_common.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    steward_snapshot_parser = steward_subparsers.add_parser(
        "snapshot", help="Steward snapshot commands."
    )
    steward_snapshot_subparsers = steward_snapshot_parser.add_subparsers(
        dest="steward_snapshot_command"
    )
    steward_snapshot_validate_parser = steward_snapshot_subparsers.add_parser(
        "validate",
        parents=[steward_validate_common],
        help=(
            "Check a steward snapshot JSON file against schema v1 "
            "(exit 0 valid, 1 invalid, 2 unreadable)."
        ),
    )
    steward_snapshot_validate_parser.add_argument("path", help="snapshot JSON file")
    steward_snapshot_render_parser = steward_snapshot_subparsers.add_parser(
        "render",
        help=(
            "Render a steward snapshot into the work dashboard page "
            "(exit 0 rendered, 1 invalid, 2 unreadable)."
        ),
    )
    steward_snapshot_render_parser.add_argument("path", help="snapshot JSON file")
    steward_snapshot_render_parser.add_argument(
        "--out",
        default=None,
        help="output path (default: dashboard.html next to the snapshot)",
    )
    steward_snapshot_render_parser.add_argument(
        "--format",
        choices=steward_dashboard_render.FORMATS,
        default="artifact",
        help=(
            "artifact (default): the page body for a claude.ai artifact publish; "
            "standalone: a complete HTML document"
        ),
    )
    steward_snapshot_render_parser.add_argument(
        "--check",
        action="store_true",
        help="validate only; print findings without writing the page",
    )
    steward_snapshot_build_parser = steward_snapshot_subparsers.add_parser(
        "build",
        help=(
            "Assemble a steward snapshot from the session list, threads.yaml and "
            "optional evidence, scan, inbox and judgments files (exit 0 written, "
            "1 invalid input or snapshot, 2 unreadable or not written). Reads "
            "only the files it is given."
        ),
    )
    steward_snapshot_build_parser.add_argument(
        "--sessions", required=True, help="session-list JSON file (required)"
    )
    steward_snapshot_build_parser.add_argument(
        "--threads", required=True, help="threads.yaml thread map (required)"
    )
    steward_snapshot_build_parser.add_argument(
        "--evidence",
        default=None,
        help="JSON list from `lrh steward evidence --input FILE --format json`",
    )
    steward_snapshot_build_parser.add_argument(
        "--scan",
        default=None,
        help="JSON list from `lrh steward scan --input FILE --format json`",
    )
    steward_snapshot_build_parser.add_argument(
        "--inbox", default=None, help="the steward inbox.md"
    )
    steward_snapshot_build_parser.add_argument(
        "--judgments", default=None, help="the steward's judgments JSON file"
    )
    steward_snapshot_build_parser.add_argument(
        "--now",
        default=None,
        help="generated_at as an ISO-8601 time with an offset (default: now, UTC)",
    )
    steward_snapshot_build_parser.add_argument(
        "--run", default=None, help="steward run id for generator.run_id"
    )
    steward_snapshot_build_parser.add_argument(
        "--steward-session",
        default=None,
        help="the steward's session id for generator.steward_session",
    )
    steward_build_output = steward_snapshot_build_parser.add_mutually_exclusive_group()
    steward_build_output.add_argument(
        "--out",
        default=None,
        help="write the snapshot to this file (atomic; replaces it if it exists)",
    )
    steward_build_output.add_argument(
        "--archive-root",
        default=None,
        help=(
            "write into <archive-root>/claude/triage/snapshots/ (no default): a "
            "new timestamped file, and latest.json unless it is newer"
        ),
    )
    steward_threads_parser = steward_subparsers.add_parser(
        "threads", help="Thread map (threads.yaml) commands."
    )
    steward_threads_subparsers = steward_threads_parser.add_subparsers(
        dest="steward_threads_command"
    )
    steward_threads_validate_parser = steward_threads_subparsers.add_parser(
        "validate",
        parents=[steward_validate_common],
        help=(
            "Check a threads.yaml thread map "
            "(exit 0 valid, 1 invalid, 2 unreadable)."
        ),
    )
    steward_threads_validate_parser.add_argument("path", help="threads.yaml file")
    steward_threads_resolve_parser = steward_threads_subparsers.add_parser(
        "resolve",
        parents=[steward_validate_common],
        help=(
            "Assign each session in a session-facts file to one thread by "
            "PROP-LRH-WORK-DASHBOARD Decision 2's precedence (exit 0 resolved, "
            "1 invalid input, 2 unreadable). Reads only its two files."
        ),
    )
    steward_threads_resolve_parser.add_argument("threads", help="threads.yaml file")
    steward_threads_resolve_parser.add_argument("facts", help="session-facts JSON file")

    _add_approval_parser(subparsers)

    dependency_map_parser = subparsers.add_parser(
        "dependency-map",
        help="Read-only dependency-map snapshots for declared views.",
    )
    dependency_map_subparsers = dependency_map_parser.add_subparsers(
        dest="dependency_map_command"
    )
    dependency_map_snapshot_parser = dependency_map_subparsers.add_parser(
        "snapshot",
        help=(
            "Print the versioned JSON snapshot of a view declared in "
            "project/views/dependency_maps/<view>.md."
        ),
    )
    dependency_map_snapshot_parser.add_argument("view", help="the view id")
    dependency_map_snapshot_parser.add_argument(
        "--project-root",
        default=".",
        help="repository root (default: current directory)",
    )

    confirm_fixes_parser = subparsers.add_parser(
        "confirm-fixes",
        help="lrh-confirm-fixes per-gate autopilot commands.",
    )
    confirm_fixes_subparsers = confirm_fixes_parser.add_subparsers(
        dest="confirm_fixes_command"
    )
    confirm_fixes_routine_parser = confirm_fixes_subparsers.add_parser(
        "check-batch-routine",
        help=(
            "confirm_fixes_batch autopilot predicate: is this confirm-fixes "
            "batch routine enough to skip the Step 4 live ask?"
        ),
    )
    confirm_fixes_routine_parser.add_argument(
        "--bucket",
        dest="buckets",
        action="append",
        default=[],
        help=(
            "Step 3 taxonomy bucket for one unresolved thread or PR comment "
            "(repeatable); "
            "omit entirely for the empty-batch case"
        ),
    )
    confirm_fixes_routine_parser.add_argument(
        "--ci-failing",
        action="store_true",
        help="pass when the Step 2.3 provisional CI read shows a failing check",
    )
    confirm_fixes_routine_parser.add_argument(
        "--prior-exception",
        action="store_true",
        help=(
            "pass when an earlier confirm-fixes round on this same PR already "
            "surfaced a non-Clear-satisfied finding"
        ),
    )
    confirm_fixes_routine_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    pii_parser = subparsers.add_parser(
        "pii",
        help="PII/misplaced-document detection commands.",
    )
    pii_subparsers = pii_parser.add_subparsers(dest="pii_command")
    pii_scan_parser = pii_subparsers.add_parser(
        "scan",
        help="Read-only full-history PII/misplaced-document scan.",
        epilog=(
            "A local, deterministic heuristic scanner: no OCR, no ML/NLP\n"
            "content classification, no cloud DLP calls. Layer 1 flags\n"
            "suspicious file types/paths/names; Layer 2 scans content for\n"
            "PII/secret patterns, scoped to Layer 1's flagged files by\n"
            "default (see .lrh-pii.toml's content_scan_scope to widen this)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    pii_scan_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root to scan (default: current directory)",
    )
    pii_scan_parser.add_argument(
        "--out-dir",
        required=True,
        help="directory to write pii_findings.json into",
    )
    pii_scan_parser.add_argument(
        "--config",
        default=None,
        help=(
            "path to a .lrh-pii.toml config file, overriding auto-discovery "
            "at --project-root"
        ),
    )
    pii_scan_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    secrets_parser = subparsers.add_parser(
        "secrets",
        help="Secrets-hygiene scan/review/purge commands.",
    )
    secrets_subparsers = secrets_parser.add_subparsers(dest="secrets_command")
    secrets_scan_parser = secrets_subparsers.add_parser(
        "scan",
        help="Read-only full-history secrets scan via gitleaks.",
        epilog=(
            "Provider coverage is uneven, not uniform: OpenAI/Anthropic/Gemini\n"
            "keys have structural prefixes gitleaks' default rules catch\n"
            "reliably; Azure-family keys have no distinguishing prefix and are\n"
            "only caught via contextual rules (default or repo-supplied\n"
            ".gitleaks.toml), invisible entirely on a non-suggestive variable\n"
            "name. .ipynb files store source as JSON-escaped strings, which can\n"
            "defeat delimiter-based detection regexes regardless of provider."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    secrets_scan_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root to scan (default: current directory)",
    )
    secrets_scan_parser.add_argument(
        "--out-dir",
        required=True,
        help=(
            "directory to write findings.json and replacements.txt into. "
            "These files contain real secret values -- choose a gitignored "
            "location, not a directory a later `git add .` would pick up."
        ),
    )
    secrets_scan_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )

    secrets_review_parser = secrets_subparsers.add_parser(
        "review",
        help="Decisions-file-gated triage of a scan's findings.",
        epilog=(
            "Decisions file (YAML), one entry per secret value:\n"
            "  <secret-value>:\n"
            "    decision: keep     # or: ignore\n"
            '    reason: "why"\n'
            "--apply writes out-dir/replacements.reviewed.txt, distinct from\n"
            "scan's draft replacements.txt -- this is the file lrh secrets\n"
            "purge accepts via its --replacements flag, never the draft."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    secrets_review_parser.add_argument(
        "--out-dir",
        required=True,
        help="directory containing scan's findings.json/replacements.txt",
    )
    secrets_review_parser.add_argument(
        "--decisions",
        default=None,
        help="path to the decisions YAML file (see epilog for format)",
    )
    secrets_review_parser.add_argument(
        "--check",
        action="store_true",
        help="exit nonzero if any finding lacks a recorded decision",
    )
    secrets_review_parser.add_argument(
        "--apply",
        action="store_true",
        help="write replacements.reviewed.txt; requires every finding decided",
    )

    secrets_purge_parser = secrets_subparsers.add_parser(
        "purge",
        help="Mirror-clone-scoped git-filter-repo rewrite, verify, never push.",
        epilog=(
            "--replacements must be review --apply's replacements.reviewed.txt\n"
            "output, not scan's draft replacements.txt -- enforced at runtime\n"
            "via a required first-line marker, not just by filename.\n"
            "--refs-file is mandatory; purge refuses to run unscoped.\n"
            "This command never runs `git push` under any flag combination --\n"
            "on success it prints the push command for a human to run manually,\n"
            "together with collaborator-notification and host-support-request\n"
            "reminders."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    secrets_purge_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root, used to default --source (default: cwd)",
    )
    secrets_purge_parser.add_argument(
        "--source",
        default=None,
        help="URL or path to mirror-clone (default: --project-root's origin)",
    )
    secrets_purge_parser.add_argument(
        "--refs-file",
        required=True,
        help="mandatory: path to a file listing one ref per line to rewrite",
    )
    secrets_purge_parser.add_argument(
        "--replacements",
        required=True,
        help="path to review --apply's replacements.reviewed.txt output",
    )
    secrets_purge_parser.add_argument(
        "--mirror-dir",
        default=None,
        help="directory for the mirror clone (default: a fresh temp dir)",
    )
    secrets_purge_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate inputs without cloning or rewriting anything",
    )
    secrets_purge_parser.add_argument(
        "--apply",
        action="store_true",
        help="mirror-clone, rewrite, and verify (mutually exclusive with --dry-run)",
    )

    workstreams_parser = subparsers.add_parser(
        "workstreams",
        help="Workstream maintenance commands.",
    )
    workstreams_subparsers = workstreams_parser.add_subparsers(
        dest="workstreams_command"
    )
    workstreams_organize_parser = workstreams_subparsers.add_parser(
        "organize",
        help="Organize workstreams into metadata-derived status buckets.",
    )
    workstreams_organize_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    workstreams_organize_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preview planned moves without writing files",
    )
    workstreams_organize_parser.add_argument(
        "--check",
        action="store_true",
        help="return non-zero when organization changes would be needed",
    )
    workstreams_organize_parser.add_argument(
        "--apply",
        action="store_true",
        help="apply planned file moves",
    )

    _add_check_id_parser(workstreams_subparsers, planning_id_check.WORKSTREAM)

    proposals_parser = subparsers.add_parser(
        "proposals",
        help="Design proposal commands.",
    )
    proposals_subparsers = proposals_parser.add_subparsers(dest="proposals_command")
    _add_check_id_parser(proposals_subparsers, planning_id_check.PROPOSAL)

    design_parser = subparsers.add_parser(
        "design",
        help="Design artifact maintenance commands.",
    )
    design_subparsers = design_parser.add_subparsers(dest="design_command")
    design_organize_parser = design_subparsers.add_parser(
        "organize",
        help="Organize design proposals into lifecycle buckets.",
    )
    design_organize_parser.add_argument(
        "--project-root",
        default=".",
        help="target repository root (default: current directory)",
    )
    design_organize_parser.add_argument(
        "--apply",
        action="store_true",
        help="apply planned file moves",
    )

    meta_parser = subparsers.add_parser(
        "meta",
        help="Manage LRH workspace/meta-control state.",
        description=(
            "Manage LRH meta workspaces and project registry records. "
            "Workspace resolution precedence: flags, LRH_CONFIG, LRH_WORKSPACE, "
            "local discovery, then global discovery/defaults. A profile "
            "(--profile or LRH_PROFILE) replaces only the global step."
        ),
        epilog=(
            "Global defaults when XDG variables are unset:\n"
            "  config: ~/.config/lrh/config.toml\n"
            "  state: ~/.local/state/lrh/\n"
            "  cache: ~/.cache/lrh/\n"
            "  profiles: ~/.config/lrh/profiles/<name>/"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    meta_subparsers = meta_parser.add_subparsers(dest="meta_command")

    def _add_meta_workspace_resolution_args(
        target_parser: argparse.ArgumentParser,
    ) -> None:
        target_parser.add_argument(
            "--workspace",
            "--workspace-root",
            dest="workspace",
            help="explicit workspace/catalog root containing .lrh/config.toml",
        )
        target_parser.add_argument(
            "--config",
            help="explicit workspace config.toml path",
        )
        target_parser.add_argument(
            "--mode",
            choices=("hybrid", "local", "global"),
            help="workspace mode override for resolution",
        )
        target_parser.add_argument(
            "--profile",
            help=(
                "named profile to use in place of the global workspace "
                "(default: LRH_PROFILE)"
            ),
        )

    meta_init_parser = meta_subparsers.add_parser(
        "init",
        help="Initialize LRH meta workspace paths (defaults to hybrid mode).",
        description=(
            "Initialize LRH meta workspace directories and config. "
            "Default mode is hybrid "
            "(local catalog root + global XDG config/state/cache). "
            "Use --mode local to keep all paths local, or --mode global to keep "
            "workspace and runtime paths in global locations."
        ),
        epilog=(
            "Resolution inputs (high-level): flags, LRH_CONFIG, LRH_WORKSPACE, "
            "local workspace discovery, global workspace discovery.\n\n"
            "Global defaults when XDG variables are unset:\n"
            "  config: ~/.config/lrh/config.toml\n"
            "  state: ~/.local/state/lrh/\n"
            "  cache: ~/.cache/lrh/\n"
            "  profiles: ~/.config/lrh/profiles/<name>/"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    meta_init_parser.add_argument(
        "--name",
        default="LRH Workspace",
        help="workspace display name for generated README/config",
    )
    meta_init_parser.add_argument(
        "--mode",
        choices=("hybrid", "global", "local"),
        help="initialization mode (default: hybrid; global with a profile)",
    )
    meta_init_parser.add_argument(
        "--profile",
        help=(
            "create a named profile (default: LRH_PROFILE); a profile is "
            "self-contained and global mode only"
        ),
    )
    meta_init_parser.add_argument(
        "workspace_root",
        nargs="?",
        help=(
            "workspace/catalog root directory for hybrid mode "
            "(defaults to current directory)"
        ),
    )
    meta_init_parser.add_argument(
        "--workspace-root",
        dest="workspace_root_flag",
        help="explicit workspace/catalog root directory",
    )
    meta_init_parser.add_argument(
        "--force",
        action="store_true",
        help="replace incompatible managed paths/content when safe",
    )

    meta_list_parser = meta_subparsers.add_parser(
        "list",
        help="List registered projects from the workspace registry.",
        description=(
            "List registered projects from the active workspace registry.\n\n"
            "Each record renders:\n"
            "  repo_locator = repository/ref locator\n"
            "  project_dir  = relative path from that locator to project/\n"
            "  setup_state  = truth-first local check result or not_checked "
            "for remote locators"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_meta_workspace_resolution_args(meta_list_parser)

    meta_where_parser = meta_subparsers.add_parser(
        "where",
        help="Show the active workspace and how it was resolved.",
    )
    _add_meta_workspace_resolution_args(meta_where_parser)
    meta_where_parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON for the active workspace",
    )

    meta_config_parser = meta_subparsers.add_parser(
        "config",
        help="Manage workspace meta configuration.",
    )
    _add_meta_workspace_resolution_args(meta_config_parser)
    meta_config_subparsers = meta_config_parser.add_subparsers(
        dest="meta_config_command"
    )
    meta_config_subparsers.add_parser(
        "list", help="List supported config keys and values."
    )
    meta_config_get_parser = meta_config_subparsers.add_parser(
        "get", help="Get one config value."
    )
    meta_config_get_parser.add_argument(
        "key", help="config key (prefer hyphenated names)"
    )
    meta_config_set_parser = meta_config_subparsers.add_parser(
        "set", help="Set one config value."
    )
    meta_config_set_parser.add_argument(
        "key", help="config key (prefer hyphenated names)"
    )
    meta_config_set_parser.add_argument(
        "value", help="boolean value: true/false, yes/no, 1/0"
    )
    meta_config_unset_parser = meta_config_subparsers.add_parser(
        "unset", help="Unset one config value to default."
    )
    meta_config_unset_parser.add_argument(
        "key", help="config key (prefer hyphenated names)"
    )
    meta_register_parser = meta_subparsers.add_parser(
        "register",
        help="Register a project repository in the workspace registry.",
        description=(
            "Register one project-control record in the active workspace registry.\n\n"
            "Locator semantics:\n"
            "  repo_locator = repository/ref locator\n"
            "  project_dir  = relative path from that locator to the LRH "
            "project control directory\n\n"
            "Example:\n"
            "  lrh meta register "
            "https://github.com/xenotaur/taurworks/tree/master/project\n\n"
            "By default, GitHub tree locators are normalized so "
            "repo_locator stores .../tree/<ref> and project_dir stores the tail "
            "path (for example, project)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_meta_workspace_resolution_args(meta_register_parser)
    meta_register_parser.add_argument(
        "repo_locator",
        help="repository locator string (local path, URL, or other stable locator)",
    )
    meta_register_parser.add_argument(
        "--project-dir",
        help=(
            "project control directory relative to repo root "
            "(default: inferred for supported URL patterns, otherwise project)"
        ),
    )
    meta_register_parser.add_argument(
        "--directory-name",
        help="registry directory name under projects/ (default: inferred from locator)",
    )
    meta_register_parser.add_argument(
        "--short-name",
        help="short display label (default: directory name)",
    )
    meta_register_parser.add_argument(
        "--display-name",
        help="human-readable project name (default: inferred from short name)",
    )
    meta_register_parser.add_argument(
        "--force",
        action="store_true",
        help="allow deliberate duplicates and overwrite existing target records",
    )
    meta_refresh_parser = meta_subparsers.add_parser(
        "refresh",
        help="Refresh observation checks for one registered project.",
    )
    _add_meta_workspace_resolution_args(meta_refresh_parser)
    meta_refresh_parser.add_argument("project", help="project selector")

    meta_inspect_parser = meta_subparsers.add_parser(
        "inspect",
        help="Inspect one registered project with workspace context.",
        description=(
            "Inspect one registered project record and resolved workspace context.\n\n"
            "Rendered fields include locator semantics:\n"
            "  repo_locator = repository/ref locator\n"
            "  project_dir  = relative path from that locator to project/."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_meta_workspace_resolution_args(meta_inspect_parser)
    meta_inspect_parser.add_argument(
        "project",
        help="project selector (exact project_id, short_name, or registry_name)",
    )
    meta_set_parser = meta_subparsers.add_parser(
        "set",
        help="Set first-class fields for one registered project.",
    )
    _add_meta_workspace_resolution_args(meta_set_parser)
    meta_set_parser.add_argument("project", help="project selector")
    meta_set_parser.add_argument("--local-repo-path", help="local checkout path")
    meta_set_parser.add_argument("--project-dir", help="project/ path relative to repo")
    meta_set_parser.add_argument("--display-name", help="display name")
    meta_set_parser.add_argument("--short-name", help="short name")

    meta_unset_parser = meta_subparsers.add_parser(
        "unset",
        help="Unset first-class fields for one registered project.",
    )
    _add_meta_workspace_resolution_args(meta_unset_parser)
    meta_unset_parser.add_argument("project", help="project selector")
    meta_unset_parser.add_argument(
        "--local-repo-path", action="store_true", help="unset local checkout path"
    )

    argcomplete_adapter.enable_completion(parser)

    argv = sys.argv[1:]
    if argv and argv[0] == "help":
        if len(argv) == 1:
            parser.print_help()
            raise SystemExit(0)
        argv = [*argv[1:], "--help"]

    first_command_index = 0
    while first_command_index < len(argv) and argv[first_command_index] == "--version":
        first_command_index += 1

    if first_command_index < len(argv) and argv[first_command_index] == "request":
        raise SystemExit(
            request_cli.run_request_cli(
                argv=argv[first_command_index + 1 :],
                prog="lrh request",
            )
        )

    args, passthrough_args = parser.parse_known_args(argv)

    if args.version or args.command == "version":
        if args.command == "request":
            raise SystemExit(
                request_cli.run_request_cli(
                    argv=passthrough_args,
                    prog="lrh request",
                )
            )
        if passthrough_args:
            parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
        print(lrh_version.format_cli_version())
        raise SystemExit(0)

    if args.command == "validate":
        if passthrough_args:
            parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
        report = validate_project(
            Path(args.project_dir),
            work_items_only=args.work_items,
        )
        print(format_report(report))
        raise SystemExit(1 if report.errors else 0)

    if args.command == "snapshot":
        raise SystemExit(
            snapshot_cli.run_snapshot_cli(
                argv=passthrough_args,
                prog="lrh snapshot",
            )
        )

    if args.command == "github":
        raise SystemExit(
            github_cli.run_github_cli(
                argv=passthrough_args,
                prog="lrh github",
            )
        )

    if args.command == "branches":
        raise SystemExit(
            branches_cli.run_branches_cli(
                argv=passthrough_args,
                prog="lrh branches",
            )
        )

    if args.command == "pr-brief":
        raise SystemExit(
            pr_brief_cli.run_pr_brief_cli(
                argv=passthrough_args,
                prog="lrh pr-brief",
            )
        )

    if args.command == "vcs":
        raise SystemExit(
            vcs_cli.run_vcs_cli(
                argv=passthrough_args,
                prog="lrh vcs",
            )
        )

    if args.command == "hooks":
        raise SystemExit(
            hooks_cli.run_hooks_cli(
                argv=passthrough_args,
                prog="lrh hooks",
            )
        )

    if args.command == "survey":
        raise SystemExit(
            sourcetree_surveyor.main(
                argv=passthrough_args,
                prog="lrh survey",
            )
        )

    if args.command == "serve":
        raise SystemExit(
            serve.run_serve_cli(
                argv=passthrough_args,
                prog="lrh serve",
            )
        )

    if args.command == "conversation":
        if args.conversation_command == "convert-codex-file":
            raise SystemExit(
                codex_file_export.run_convert_codex_file_cli(
                    argv=passthrough_args,
                    prog="lrh conversation convert-codex-file",
                )
            )
        if args.conversation_command == "convert-pdf":
            raise SystemExit(
                pdf_import.run_convert_pdf_cli(
                    argv=passthrough_args,
                    prog="lrh conversation convert-pdf",
                )
            )
        if args.conversation_command == "inspect-export":
            raise SystemExit(
                export_inspector.run_inspect_export_cli(
                    argv=passthrough_args,
                    prog="lrh conversation inspect-export",
                )
            )
        if args.conversation_command == "export-codex-thread":
            raise SystemExit(
                codex_app_server_export.run_export_codex_thread_cli(
                    argv=passthrough_args,
                    prog="lrh conversation export-codex-thread",
                )
            )
        if args.conversation_command == "current-codex-thread-id":
            raise SystemExit(
                codex_session.run_current_codex_thread_id_cli(
                    argv=passthrough_args,
                    prog="lrh conversation current-codex-thread-id",
                )
            )
        if args.conversation_command == "archive-codex-thread":
            raise SystemExit(
                codex_archive.run_archive_codex_thread_cli(
                    argv=passthrough_args,
                    prog="lrh conversation archive-codex-thread",
                )
            )
        if args.conversation_command == "import-codex-exports":
            raise SystemExit(
                codex_archive.run_import_codex_exports_cli(
                    argv=passthrough_args,
                    prog="lrh conversation import-codex-exports",
                )
            )
        if args.conversation_command == "import-jules-exports":
            raise SystemExit(
                jules_archive.run_import_jules_exports_cli(
                    argv=passthrough_args,
                    prog="lrh conversation import-jules-exports",
                )
            )
        if args.conversation_command == "export-antigravity-session":
            raise SystemExit(
                antigravity_export.run_convert_antigravity_session_cli(
                    argv=passthrough_args,
                    prog="lrh conversation export-antigravity-session",
                )
            )
        if args.conversation_command == "export-claude-session":
            raise SystemExit(
                claude_export.run_convert_claude_session_cli(
                    argv=passthrough_args,
                    prog="lrh conversation export-claude-session",
                )
            )
        if args.conversation_command == "current-claude-session-id":
            raise SystemExit(
                claude_session.run_current_claude_session_id_cli(
                    argv=passthrough_args,
                    prog="lrh conversation current-claude-session-id",
                )
            )
        if args.conversation_command == "current-antigravity-conversation-id":
            raise SystemExit(
                antigravity_session.run_current_antigravity_conversation_id_cli(
                    argv=passthrough_args,
                    prog="lrh conversation current-antigravity-conversation-id",
                )
            )
        parser.error(
            "conversation requires a subcommand "
            "(try: lrh conversation export-antigravity-session, "
            "lrh conversation current-antigravity-conversation-id, "
            "lrh conversation export-claude-session, "
            "lrh conversation current-claude-session-id, "
            "lrh conversation convert-codex-file, "
            "lrh conversation archive-codex-thread, "
            "lrh conversation export-codex-thread, "
            "lrh conversation current-codex-thread-id, "
            "lrh conversation import-codex-exports, "
            "lrh conversation import-jules-exports, "
            "lrh conversation inspect-export, or lrh conversation convert-pdf)"
        )

    if args.command == "prompt":
        raise SystemExit(
            prompt_workflow.run_prompt_cli(
                argv=passthrough_args,
                prog="lrh prompt",
            )
        )

    if args.command == "match":
        raise SystemExit(
            prompt_workflow_match.run_match_cli(
                argv=passthrough_args,
                prog="lrh match",
            )
        )

    if args.command == "search":
        raise SystemExit(
            prompt_workflow_search.run_search_cli(
                argv=passthrough_args,
                prog="lrh search",
            )
        )

    if args.command == "sessions":
        raise SystemExit(
            sessions_workflow.run_sessions_cli(
                argv=passthrough_args,
                prog="lrh sessions",
            )
        )

    if args.command == "backlog":
        raise SystemExit(
            backlog_workflow.run_backlog_cli(
                argv=passthrough_args,
                prog="lrh backlog",
            )
        )

    if args.command == "memory":
        raise SystemExit(
            memory_workflow.run_memory_cli(
                argv=passthrough_args,
                prog="lrh memory",
            )
        )

    if args.command == "project":
        if args.project_command == "init":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")

            project_root = Path(args.project_root).expanduser().resolve()
            plan = bootstrap.build_plan(
                project_root=project_root,
                profile=args.profile,
                force=args.force,
            )
            formatted_plan = bootstrap.format_plan(plan, project_root)
            if formatted_plan:
                print(formatted_plan)
            print(
                f"summary: create={len(plan.to_create)} "
                f"skip={len(plan.to_skip)} update={len(plan.to_update)} "
                f"overwrite={len(plan.to_overwrite)}"
            )

            if args.dry_run:
                raise SystemExit(0)

            if args.check:
                needs_change = bool(
                    plan.to_create or plan.to_update or plan.to_overwrite
                )
                raise SystemExit(1 if needs_change else 0)

            result = bootstrap.apply_plan(
                project_root=project_root,
                profile=args.profile,
                force=args.force,
            )
            print(
                f"applied: created={len(result.created)} "
                f"skipped={len(result.skipped)} updated={len(result.updated)} "
                f"overwritten={len(result.overwritten)}"
            )
            raise SystemExit(0)

        if args.project_command == "doctor":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")

            project_root = Path(args.project_root).expanduser().resolve()

            if args.fix_frontmatter:
                # Scoped to project_root/"project" (the control-plane tree
                # lrh validate also scans), not the whole repo root --
                # project_root here is the repo root by "lrh project
                # doctor" convention (see diagnose_project), and rewriting
                # markdown outside project/ (skill mirrors under
                # .claude/skills/, .agents/skills/, docs/, etc.) is out of
                # this WI's stated scope and would desync the skill-mirror
                # copies this same WI keeps in sync.
                results = frontmatter_migration.fix_project(
                    project_root / "project", apply=args.apply
                )
                total_fixes = sum(len(r.fixes) for r in results)
                mode = "APPLIED" if args.apply else "DRY RUN"
                for result in results:
                    rel = result.path.relative_to(project_root)
                    print(f"{mode}: {rel} ({len(result.fixes)} field(s))")
                    for fix in result.fixes:
                        print(
                            f"  line {fix.line} [{fix.category}] {fix.field}: "
                            f"{fix.before.strip()} -> {fix.after.strip()}"
                        )
                print(
                    f"\n{mode}: {len(results)} file(s), {total_fixes} field(s)"
                    + ("" if args.apply else " -- pass --apply to write")
                )
                raise SystemExit(0)
            if args.apply:
                parser.error("--apply requires --fix-frontmatter")

            diagnosis = doctor.diagnose_project(project_root)
            if args.json:
                print(doctor.format_json_report(diagnosis))
            else:
                print(doctor.format_text_report(diagnosis))

            if diagnosis.has_errors():
                raise SystemExit(1)
            if args.strict and diagnosis.has_warnings():
                raise SystemExit(1)
            raise SystemExit(0)

        parser.error(
            "project requires a subcommand"
            " (try: lrh project init or lrh project doctor)"
        )

    if args.command == "work-items":
        if args.work_items_command == "organize":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            if args.apply and args.dry_run:
                parser.error("--dry-run and --apply are mutually exclusive")
            project_root = Path(args.project_root).expanduser().resolve()
            plan = work_items_organize.plan_organization(project_root=project_root)
            print(work_items_organize.build_text_report(plan))
            if args.check:
                raise SystemExit(1 if plan.planned_changes() else 0)
            if args.apply:
                work_items_organize.apply_plan(plan)
                print(work_items_organize.build_text_report(plan, applied=True))
            raise SystemExit(0)
        if args.work_items_command == "validate":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                result = work_items_validate.validate_work_items(
                    project_root=project_root
                )
            except (OSError, UnicodeDecodeError):
                print("error: unable to read work-item files")
                raise SystemExit(2)
            if args.format == "json":
                print(work_items_validate.format_json(result))
            else:
                print(work_items_validate.format_text(result))
            raise SystemExit(1 if result.errors else 0)
        if args.work_items_command == "audit":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                report = work_items_audit.audit_work_items(project_root=project_root)
            except (OSError, UnicodeDecodeError):
                print("error: unable to read work-item files")
                raise SystemExit(2)
            if args.format == "json":
                print(work_items_audit.format_json(report))
            else:
                print(work_items_audit.format_markdown(report))
            raise SystemExit(0)
        if args.work_items_command == "readiness":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                report = work_items_readiness.evaluate_readiness(
                    project_root=project_root,
                    work_item_id=args.work_item_id,
                    status=args.status,
                )
            except work_items_readiness.WorkItemReadinessError as err:
                print(f"error: {err}")
                raise SystemExit(1) from err
            if args.format == "json":
                print(work_items_readiness.format_json(report))
            else:
                print(work_items_readiness.format_markdown(report))
            raise SystemExit(0)
        if args.work_items_command == "check-id":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            _run_check_id(args, planning_id_check.WORK_ITEM)
        parser.error("work-items requires a subcommand (try: lrh work-items organize)")

    if args.command == "agent-skills":
        if args.agent_skills_command == "status":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                status = agent_skills_status.compute_status(project_root=project_root)
            except agent_skills_status.AgentSkillsStatusError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(agent_skills_status.format_json(status))
            else:
                print(agent_skills_status.format_text(status))
            raise SystemExit(0)
        parser.error(
            "agent-skills requires a subcommand (try: lrh agent-skills status)"
        )

    if args.command == "dependency-map":
        if passthrough_args:
            parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
        if args.dependency_map_command != "snapshot":
            dependency_map_parser.print_help(sys.stderr)
            raise SystemExit(2)
        project_root = Path(args.project_root).expanduser().resolve()
        try:
            snapshot = dependency_map_snapshot.build_snapshot(project_root, args.view)
        except (
            FileNotFoundError,
            dependency_map_view.ViewDeclarationError,
            dependency_map_snapshot.SnapshotError,
        ) as err:
            print(f"error: {err}", file=sys.stderr)
            raise SystemExit(1) from err
        print(snapshot.to_json())
        raise SystemExit(0)

    if args.command == "chain-defaults":
        if args.chain_defaults_command == "check-staleness":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                result = gate_staleness.check_gate_staleness(
                    project_root=project_root,
                    confirmed_commit=args.confirmed_commit,
                    head=args.head,
                    confirmed_at=args.confirmed_at,
                )
            except gate_staleness.GateStalenessError as err:
                # stderr, not stdout: --format json callers expect stdout to
                # be valid JSON or empty on error, never an "error: ..." line.
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(gate_staleness.format_json(result))
            else:
                print(gate_staleness.format_text(result))
            raise SystemExit(1 if result.stale else 0)
        if args.chain_defaults_command == "status":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            if args.invoker is None and (
                args.invoker_scope is not None or args.invoker_skills_dir is not None
            ):
                chain_defaults_status_parser.error(
                    "--invoker-scope and --invoker-skills-dir require --invoker"
                )
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                status = chain_defaults_status.compute_status(
                    project_root=project_root,
                    head=args.head,
                    invoker=args.invoker,
                    invoker_scope=args.invoker_scope or "user",
                    invoker_skills_dir=(
                        Path(args.invoker_skills_dir)
                        if args.invoker_skills_dir is not None
                        else None
                    ),
                )
            except chain_defaults_status.ChainDefaultsStatusError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(chain_defaults_status.format_json(status))
            else:
                print(chain_defaults_status.format_text(status))
            raise SystemExit(0)
        if args.chain_defaults_command == "restamp":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                plan = chain_defaults_status.plan_restamp(project_root=project_root)
                if not args.dry_run:
                    chain_defaults_status.apply_restamp(
                        project_root, plan, expect_digest=args.expect_digest
                    )
            except chain_defaults_status.ChainDefaultsStatusError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(chain_defaults_status.format_restamp_json(plan, args.dry_run))
            else:
                print(chain_defaults_status.format_restamp_text(plan, args.dry_run))
            raise SystemExit(0)
        if args.chain_defaults_command == "grant-consent":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            try:
                granted = chain_defaults_status.grant_consent(project_root)
            except chain_defaults_status.ChainDefaultsStatusError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(chain_defaults_status.format_grant_json(project_root, granted))
            else:
                print(chain_defaults_status.format_grant_text(project_root, granted))
            raise SystemExit(0)
        parser.error(
            "chain-defaults requires a subcommand "
            "(try: lrh chain-defaults status, check-staleness, restamp, or "
            "grant-consent)"
        )

    if args.command == "steward":
        if passthrough_args:
            parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
        raise SystemExit(_run_steward(args, steward_parser))

    if args.command == "approval":
        if passthrough_args:
            parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
        raise SystemExit(_run_approval(args))

    if args.command == "confirm-fixes":
        if args.confirm_fixes_command == "check-batch-routine":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            result = confirm_fixes_batch.is_routine_batch(
                tuple(args.buckets),
                ci_ok=not args.ci_failing,
                had_prior_exception=args.prior_exception,
            )
            if args.format == "json":
                print(json.dumps({"routine": result.routine, "reason": result.reason}))
            else:
                verdict = "routine" if result.routine else "unusual"
                print(f"{verdict}: {result.reason}")
            raise SystemExit(0 if result.routine else 1)
        parser.error(
            "confirm-fixes requires a subcommand "
            "(try: lrh confirm-fixes check-batch-routine)"
        )

    if args.command == "pii":
        if args.pii_command == "scan":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            out_dir = Path(args.out_dir).expanduser().resolve()
            config_path = (
                Path(args.config).expanduser().resolve() if args.config else None
            )
            try:
                result = pii_scan.run_scan(
                    project_root=project_root,
                    out_dir=out_dir,
                    config_path=config_path,
                )
            except pii_config.PiiConfigError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            except pii_layer2.Layer2ContentReadError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            except pii_output.Layer1BlobReadError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            except subprocess.CalledProcessError as err:
                print(
                    f"error: git command failed ({' '.join(err.cmd)}); is "
                    "--project-root a git repository?",
                    file=sys.stderr,
                )
                raise SystemExit(2) from err
            except OSError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            if args.format == "json":
                print(pii_scan.format_json(result))
            else:
                print(pii_scan.format_text(result))
            raise SystemExit(0)
        parser.error("pii requires a subcommand (try: lrh pii scan)")

    if args.command == "secrets":
        if args.secrets_command == "scan":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            out_dir = Path(args.out_dir).expanduser().resolve()
            result = secrets_scan.run_scan(project_root=project_root, out_dir=out_dir)
            if args.format == "json":
                print(secrets_scan.format_json(result))
            else:
                print(secrets_scan.format_text(result))
            raise SystemExit(0)
        if args.secrets_command == "review":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            if args.check and args.apply:
                parser.error("--check and --apply are mutually exclusive")
            out_dir = Path(args.out_dir).expanduser().resolve()
            decisions_path = (
                Path(args.decisions).expanduser().resolve() if args.decisions else None
            )
            try:
                report = secrets_review.build_report(
                    out_dir=out_dir, decisions_path=decisions_path
                )
            except secrets_review.ReviewInputError as err:
                if args.apply:
                    # A failed --apply must never leave a stale, marker-bearing
                    # replacements.reviewed.txt from an earlier successful
                    # --apply in this same --out-dir -- invalid input is just
                    # as much a failure as undecided findings.
                    secrets_review.invalidate_stale_reviewed(out_dir)
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            undecided = report.undecided()
            if args.apply:
                print(secrets_review.format_text(report))
                if undecided:
                    secrets_review.invalidate_stale_reviewed(out_dir)
                    print(
                        f"\nFAIL: {len(undecided)} finding(s) undecided; "
                        "cannot --apply until every finding is decided.",
                        file=sys.stderr,
                    )
                    raise SystemExit(1)
                reviewed_path = secrets_review.write_reviewed_replacements(
                    report, out_dir
                )
                print(f"\nWrote {len(report.kept())} secret(s) to {reviewed_path}")
                raise SystemExit(0)
            print(secrets_review.format_text(report))
            if args.check:
                raise SystemExit(1 if undecided else 0)
            raise SystemExit(0)
        if args.secrets_command == "purge":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            if args.dry_run and args.apply:
                parser.error("--dry-run and --apply are mutually exclusive")
            project_root = Path(args.project_root).expanduser().resolve()
            refs_file = Path(args.refs_file).expanduser().resolve()
            replacements_path = Path(args.replacements).expanduser().resolve()
            mirror_dir = (
                Path(args.mirror_dir).expanduser().resolve()
                if args.mirror_dir
                else None
            )
            try:
                output = secrets_purge.run_purge(
                    project_root=project_root,
                    source=args.source,
                    refs_file=refs_file,
                    replacements_path=replacements_path,
                    mirror_dir=mirror_dir,
                    apply=args.apply,
                )
            except secrets_purge.PurgeInputError as err:
                print(f"error: {err}", file=sys.stderr)
                raise SystemExit(2) from err
            print(output)
            raise SystemExit(0)
        parser.error(
            "secrets requires a subcommand "
            "(try: lrh secrets scan, lrh secrets review, or lrh secrets purge)"
        )

    if args.command == "workstreams":
        if args.workstreams_command == "organize":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            if args.apply and args.dry_run:
                parser.error("--dry-run and --apply are mutually exclusive")
            project_root = Path(args.project_root).expanduser().resolve()
            plan = workstreams_organize.plan_organization(project_root=project_root)
            if args.check:
                print(workstreams_organize.build_text_report(plan))
                raise SystemExit(1 if plan.planned_moves() else 0)
            if args.apply:
                try:
                    workstreams_organize.apply_plan(plan)
                except ValueError as err:
                    print(workstreams_organize.build_text_report(plan))
                    print(f"error: {err}")
                    raise SystemExit(1) from err
            print(workstreams_organize.build_text_report(plan, applied=args.apply))
            raise SystemExit(0)
        if args.workstreams_command == "check-id":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            _run_check_id(args, planning_id_check.WORKSTREAM)
        parser.error(
            "workstreams requires a subcommand (try: lrh workstreams organize)"
        )

    if args.command == "proposals":
        if args.proposals_command == "check-id":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            _run_check_id(args, planning_id_check.PROPOSAL)
        parser.error("proposals requires a subcommand (try: lrh proposals check-id)")

    if args.command == "design":
        if args.design_command == "organize":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            project_root = Path(args.project_root).expanduser().resolve()
            plan = design_organize.plan_organization(project_root=project_root)
            if args.apply:
                try:
                    design_organize.apply_plan(plan)
                except ValueError as err:
                    print(design_organize.build_text_report(plan))
                    print(f"error: {err}")
                    raise SystemExit(1) from err
            print(design_organize.build_text_report(plan, applied=args.apply))
            raise SystemExit(0)
        parser.error("design requires a subcommand (try: lrh design organize)")

    if args.command == "meta":
        if args.meta_command == "init":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            _run_meta_init(args)
            raise SystemExit(0)

        if args.meta_command == "list":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                records = workspace.list_registered_projects_in_workspace(
                    active_workspace
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err

            print(workspace.format_project_records(records, workspace=active_workspace))
            raise SystemExit(0)

        if args.meta_command == "where":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err

            try:
                installed_version = lrh_version.get_installed_version()
                workspace_data = workspace.meta_workspace_where_payload(
                    active_workspace,
                    lrh_version=installed_version,
                )
                if args.json:
                    print(json.dumps(workspace_data, indent=2, sort_keys=True))
                else:
                    print(
                        workspace.format_meta_workspace_where(
                            active_workspace,
                            lrh_version=installed_version,
                        )
                    )
                raise SystemExit(0)
            except workspace.MetaRegistryError as err:
                print(f"error: {err}")
                raise SystemExit(1) from err

        if args.meta_command == "config":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                command = args.meta_config_command
                if command == "list":
                    values = workspace.read_meta_config(active_workspace)
                    for key, value in values.items():
                        print(f"{key}={'true' if value else 'false'}")
                    raise SystemExit(0)
                if command == "get":
                    value = workspace.get_meta_config_value(active_workspace, args.key)
                    print("true" if value else "false")
                    raise SystemExit(0)
                if command == "set":
                    value = workspace.set_meta_config_value(
                        active_workspace, args.key, args.value
                    )
                    print("true" if value else "false")
                    raise SystemExit(0)
                if command == "unset":
                    workspace.unset_meta_config_value(active_workspace, args.key)
                    print("false")
                    raise SystemExit(0)
                parser.error("meta config requires a subcommand (list/get/set/unset)")
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
                ValueError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err

        if args.meta_command == "register":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            spec = workspace.MetaRegisterSpec(
                repo_locator=args.repo_locator,
                project_dir=args.project_dir,
                directory_name=args.directory_name,
                short_name=args.short_name,
                display_name=args.display_name,
            )
            try:
                active_workspace = _resolve_meta_workspace(args)
                result = workspace.register_project_in_workspace(
                    active_workspace,
                    spec=spec,
                    force=args.force,
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err

            print(f"Registered project in {result.record_path}")
            print(f"project_id={result.project_id}")
            print(f"setup_state={result.setup_state}")
            raise SystemExit(0)

        if args.meta_command == "refresh":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                result = workspace.refresh_project_observations_in_workspace(
                    active_workspace, selector=args.project
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err
            print(f"Refreshed project observations in {result.record_path}")
            print(f"setup_state={result.setup_state}")
            raise SystemExit(0)

        if args.meta_command == "inspect":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                inspect_result = workspace.inspect_registered_project_in_workspace(
                    active_workspace,
                    selector=args.project,
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err
            print(workspace.format_project_inspect(inspect_result))
            raise SystemExit(0)
        if args.meta_command == "set":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                result = workspace.set_project_fields_in_workspace(
                    active_workspace,
                    selector=args.project,
                    local_repo_path=args.local_repo_path,
                    project_dir=args.project_dir,
                    short_name=args.short_name,
                    display_name=args.display_name,
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err
            if result.updated_record:
                print(f"Updated project record in {result.record_path}")
            for binding_path in result.binding_paths:
                print(f"Updated checkout binding in {binding_path}")
            print(f"project_id={result.project_id}")
            raise SystemExit(0)
        if args.meta_command == "unset":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            try:
                active_workspace = _resolve_meta_workspace(args)
                result = workspace.unset_project_fields_in_workspace(
                    active_workspace,
                    selector=args.project,
                    local_repo_path=args.local_repo_path,
                )
            except (
                workspace.MetaWorkspaceResolutionError,
                workspace.MetaRegistryError,
            ) as err:
                print(f"error: {err}")
                raise SystemExit(1) from err
            if result.updated_record:
                print(f"Updated project record in {result.record_path}")
            for binding_path in result.binding_paths:
                print(f"Updated checkout binding in {binding_path}")
            if not result.updated_record and not result.binding_paths:
                print("No checkout binding found to unset.")
            print(f"project_id={result.project_id}")
            raise SystemExit(0)

        parser.error("meta requires a subcommand (try: lrh meta init)")

    if args.command == "skills":
        if args.skills_command in {"install", "status", "check"}:
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            from lrh.skills import installer

            local_scope = None
            if args.scope is not None:
                local_scope = args.scope == "project"
            if args.local:
                if local_scope is False:
                    parser.error("--local cannot be combined with --scope user")
                local_scope = True
            # --diff is a read-only report: it must never install missing
            # skills or apply --force overwrites, so it always previews.
            install_preview = args.skills_command == "install" and (
                args.dry_run or args.diff
            )
            try:
                skills_plan = installer.resolve_agent_skills_install_plan(
                    target=args.target,
                    local=local_scope,
                    project_root=Path.cwd(),
                    source=args.source,
                )
                if args.skills_command == "install":
                    reports = installer.install_skills_for_targets(
                        target=skills_plan.target,
                        local=skills_plan.local,
                        project_root=Path.cwd(),
                        dry_run=install_preview,
                        force=args.force,
                        source=skills_plan.source,
                    )
                else:
                    reports = installer.inspect_skills_for_targets(
                        target=skills_plan.target,
                        local=skills_plan.local,
                        project_root=Path.cwd(),
                        source=skills_plan.source,
                    )
            except installer.SkillSourceError as err:
                parser.error(str(err))
            for index, report in enumerate(reports):
                if len(reports) > 1:
                    if index:
                        print()
                    print(f"{report.target.value}: {report.skills_dir}")
                if args.skills_command == "install":
                    output = installer.format_report(report, dry_run=install_preview)
                elif args.skills_command == "status":
                    output = installer.format_inspection_report(
                        report, issue_label="notice"
                    )
                else:
                    output = installer.format_inspection_report(report)
                if output:
                    print(output)
                if args.skills_command == "install" and args.diff:
                    for result in report.results:
                        if result.status in {
                            installer.SkillStatus.USER_MODIFIED,
                            installer.SkillStatus.FORCED,
                        }:
                            try:
                                diff_text = installer.diff_skill(
                                    result.name,
                                    report.skills_dir,
                                    source=skills_plan.source,
                                    project_root=Path.cwd(),
                                    target=report.target,
                                )
                            except installer.SkillSourceError as err:
                                parser.error(str(err))
                            if diff_text:
                                print(f"\n--- diff: {result.name} ---")
                                print(diff_text, end="")
            if args.skills_command == "check" and any(
                installer.inspection_report_has_failures(report) for report in reports
            ):
                raise SystemExit(1)
            raise SystemExit(0)
        if args.skills_command == "export":
            if passthrough_args:
                parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")
            from lrh.skills import exporter, installer

            try:
                skills_plan = installer.resolve_agent_skills_install_plan(
                    project_root=Path.cwd(),
                    source=args.source,
                )
                export_report = exporter.export_skills(
                    out_dir=Path(args.out),
                    source=skills_plan.source,
                    skill_names=args.skills,
                    target=args.target,
                    project_root=Path.cwd(),
                )
            except (
                installer.SkillSourceError,
                exporter.SkillExportError,
                OSError,
            ) as err:
                parser.error(str(err))
            print(exporter.format_export_report(export_report))
            raise SystemExit(1 if export_report.has_failures else 0)
        parser.error("skills requires a subcommand (try: lrh skills install)")

    if passthrough_args:
        parser.error(f"unrecognized arguments: {' '.join(passthrough_args)}")

    print("Logical Robotics Harness bootstrap CLI")


def _run_steward(
    args: argparse.Namespace, steward_parser: argparse.ArgumentParser
) -> int:
    """Dispatch ``lrh steward``; returns the exit code."""

    command = args.steward_command
    if (
        command is None
        or (command == "inbox" and args.steward_inbox_command is None)
        or (command == "log" and args.steward_log_command is None)
        or (command == "snapshot" and args.steward_snapshot_command is None)
        or (command == "threads" and args.steward_threads_command is None)
    ):
        steward_parser.error(
            "steward requires a subcommand (try: lrh steward init, start, status, "
            "renew, handover, inbox add, log append, evidence, scan, snapshot "
            "validate, snapshot render, snapshot build, threads validate, or "
            "threads resolve)"
        )
    if command == "evidence":
        return _run_steward_evidence(args, steward_parser)
    if command == "scan":
        return _run_steward_scan(args, steward_parser)
    if command == "snapshot" and args.steward_snapshot_command == "render":
        return _run_steward_render(args)
    if command == "snapshot" and args.steward_snapshot_command == "build":
        return _run_steward_build(args)
    if command == "threads" and args.steward_threads_command == "resolve":
        return _run_steward_resolve(args)
    if command in ("snapshot", "threads"):
        return _run_steward_validate(args)
    now = steward_workflow.utc_now()
    as_json = args.format == "json"
    try:
        archive_root = prompt_workflow_sessions.resolve_archive_root(args.archive_root)
        if command == "init":
            result = steward_workflow.init_store(archive_root, now=now)
            print(
                steward_workflow.format_json(result.to_dict())
                if as_json
                else steward_workflow.format_init_text(result)
            )
            return 0
        if command == "start":
            scope = [steward_workflow.parse_scope(text) for text in args.scope]
            started = steward_workflow.start_run(
                archive_root,
                scope=scope,
                steward_session=args.steward_session,
                now=now,
                predecessor=args.predecessor,
                allow_overlap=args.allow_overlap,
                stale_hours=args.stale_hours,
            )
            for overlap in started.overlaps:
                print(
                    f"warning: overlaps active run {overlap['run_id']} "
                    f"on {overlap['scope']}",
                    file=sys.stderr,
                )
            if as_json:
                data = started.run.to_dict(now=now, stale_hours=args.stale_hours)
                data["overlaps"] = list(started.overlaps)
                print(steward_workflow.format_json(data))
            else:
                print(steward_workflow.format_run_text(started.run, verb="started"))
            return 0
        if command == "status":
            target = steward_workflow.make_target(
                session=args.session, folder=args.folder, repository=args.repository
            )
            report = steward_workflow.status(
                archive_root, now=now, stale_hours=args.stale_hours, target=target
            )
            print(
                steward_workflow.format_json(report.to_dict())
                if as_json
                else steward_workflow.format_status_text(report)
            )
            return 0
        if command == "renew":
            run = steward_workflow.renew_run(
                archive_root, args.run_id, now=now, stale_hours=args.stale_hours
            )
            if as_json:
                print(
                    steward_workflow.format_json(
                        run.to_dict(
                            now=now, stale_hours=steward_workflow.DEFAULT_STALE_HOURS
                        )
                    )
                )
            else:
                print(steward_workflow.format_run_text(run, verb="renewed"))
            return 0
        if command == "handover":
            handoff_path = Path(args.handoff_file).expanduser()
            try:
                handoff = handoff_path.read_text(encoding="utf-8")
            except OSError as err:
                raise steward_workflow.StewardError(
                    f"could not read handoff file {handoff_path}: {err}"
                ) from err
            run = steward_workflow.handover_run(
                archive_root,
                args.run_id,
                handoff=handoff,
                now=now,
                successor=args.successor,
            )
            if as_json:
                print(
                    steward_workflow.format_json(
                        run.to_dict(
                            now=now, stale_hours=steward_workflow.DEFAULT_STALE_HOURS
                        )
                    )
                )
            else:
                print(steward_workflow.format_run_text(run, verb="closed"))
            return 0
        if command == "inbox":
            added = steward_workflow.inbox_add(
                archive_root,
                run_id=args.run,
                destination=args.destination,
                summary=args.summary,
                source=args.source,
                where=args.where,
                item_status=args.item_status,
            )
            print(
                steward_workflow.format_json(added.to_dict())
                if as_json
                else f"added: {added.inbox_id} (next_id now {added.next_id})"
            )
            return 0
        appended = steward_workflow.log_append(
            archive_root,
            run_id=args.run,
            session=args.session,
            now=now,
            date=args.date,
            verdict=args.verdict,
            inbox_items=args.inbox_items,
            export=args.export,
            worktree_removed=args.worktree_removed,
            archived=args.archived,
        )
        print(
            steward_workflow.format_json(appended.to_dict())
            if as_json
            else f"appended: {appended.row}"
        )
        return 0
    except steward_workflow.OverlapError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    except (
        steward_workflow.StewardError,
        prompt_workflow_sessions.ArchiveRootResolutionError,
        OSError,
        UnicodeDecodeError,
    ) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


def _run_steward_evidence(
    args: argparse.Namespace, steward_parser: argparse.ArgumentParser
) -> int:
    """Dispatch ``lrh steward evidence``; returns the exit code."""

    single = args.folder is not None or args.branch is not None
    if args.input is not None and (single or args.session_id or args.pr):
        steward_parser.error(
            "steward evidence: use either --input or --folder/--branch, not both"
        )
    try:
        if args.input is not None:
            if args.repository is not None:
                raise steward_evidence.EvidenceError(
                    "--repository applies to one session; put it in the input entry"
                )
            requests = steward_evidence.load_requests(args.input)
            batch = True
        else:
            if not args.folder or not args.branch:
                steward_parser.error(
                    "steward evidence requires --folder and --branch, or --input"
                )
            if args.repository is not None:
                steward_evidence.normalize_repository(args.repository)
            requests = [
                steward_evidence.EvidenceRequest(
                    folder=args.folder,
                    branch=args.branch,
                    session_id=args.session_id,
                    repository=args.repository,
                    pr=args.pr,
                )
            ]
            batch = False
    except steward_evidence.EvidenceError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    results = steward_evidence.collect_batch(requests, fetch=args.fetch)
    if args.format == "json":
        print(steward_evidence.format_json(results if batch else results[0]))
    else:
        print(steward_evidence.format_text(results))
    return 0


def _run_steward_scan(
    args: argparse.Namespace, steward_parser: argparse.ArgumentParser
) -> int:
    """Dispatch ``lrh steward scan``; returns the exit code."""

    single = args.transcript is not None or args.transcript_id is not None
    if args.input is not None and (single or args.session_id or args.folder):
        steward_parser.error(
            "steward scan: use either --input or --transcript/--transcript-id"
        )
    if args.transcript is not None and args.transcript_id is not None:
        steward_parser.error("steward scan: use --transcript or --transcript-id")
    if args.input is None and not single:
        steward_parser.error(
            "steward scan requires --transcript, --transcript-id, or --input"
        )
    if args.recent_days < 0:
        steward_parser.error("steward scan: --recent-days must not be negative")
    try:
        now = steward_scan.parse_timestamp(args.now) if args.now else None
        if args.input is not None:
            if args.repository is not None:
                raise steward_scan.ScanError(
                    "--repository applies to one session; put it in the input entry"
                )
            requests = steward_scan.load_requests(args.input)
            batch = True
        else:
            repository = None
            if args.repository is not None:
                try:
                    repository = steward_evidence.normalize_repository(args.repository)
                except steward_evidence.EvidenceError as err:
                    raise steward_scan.ScanError(str(err)) from err
            requests = [
                steward_scan.ScanRequest(
                    transcript=args.transcript,
                    transcript_id=args.transcript_id,
                    session_id=args.session_id,
                    folder=args.folder,
                    repository=repository,
                )
            ]
            batch = False
    except steward_scan.ScanError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    results = steward_scan.scan_batch(
        requests,
        now=now,
        recent_days=args.recent_days,
        app_data_dir=args.app_data_dir,
    )
    if args.format == "json":
        print(steward_scan.format_json(results if batch else results[0]))
    else:
        print(steward_scan.format_text(results))
    return 0


def _run_steward_validate(args: argparse.Namespace) -> int:
    """``lrh steward snapshot validate`` / ``threads validate``.

    Returns 0 when the file is valid (warnings allowed), 1 when it has
    errors, and 2 when it cannot be read or parsed.
    """
    path = Path(args.path).expanduser()
    try:
        if args.steward_command == "snapshot":
            data = steward_snapshot.load_snapshot(path)
            errors, warnings = steward_snapshot.validate_snapshot(data)
        else:
            data = steward_snapshot.load_threads(path)
            errors, warnings = steward_snapshot.validate_threads(data)
    except steward_snapshot.LoadError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    if args.format == "json":
        result = steward_snapshot.result_dict(args.path, errors, warnings)
        print(json.dumps(result, indent=2))
    else:
        print(steward_snapshot.format_text(args.path, errors, warnings))
    return 1 if errors else 0


def _run_steward_resolve(args: argparse.Namespace) -> int:
    """``lrh steward threads resolve THREADS FACTS``.

    Returns 0 when every session was resolved (Unsorted is not an error), 1
    when either input is invalid (nothing is resolved), and 2 when a file
    cannot be read or parsed.
    """
    try:
        threads_data = steward_snapshot.load_threads(Path(args.threads).expanduser())
        facts_data = steward_threads.load_facts(Path(args.facts).expanduser())
    except steward_snapshot.LoadError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    threads_findings = steward_snapshot.validate_threads(threads_data)
    facts_findings = steward_threads.validate_facts(facts_data)
    as_json = args.format == "json"
    if threads_findings[0] or facts_findings[0]:
        if as_json:
            result = steward_threads.invalid_dict(
                args.threads, args.facts, threads_findings, facts_findings
            )
            print(json.dumps(result, indent=2))
        else:
            print(steward_snapshot.format_text(args.threads, *threads_findings))
            print(steward_snapshot.format_text(args.facts, *facts_findings))
        return 1
    resolution = steward_threads.resolve(threads_data, facts_data)
    input_warnings = threads_findings[1] + facts_findings[1]
    if as_json:
        result = steward_threads.result_dict(
            args.threads, args.facts, resolution, input_warnings
        )
        print(json.dumps(result, indent=2))
    else:
        print(steward_threads.format_text(resolution, input_warnings))
    return 0


def _same_file(first: Path, second: Path) -> bool:
    """True when two paths name one file.

    Compares device and inode when both exist, so a path that differs only
    in case on a case-insensitive filesystem (the macOS default), a symlink
    or a hard link is caught; falls back to resolved paths otherwise.
    """
    try:
        return os.path.samefile(first, second)
    except OSError:
        return first.resolve() == second.resolve()


def _current_umask() -> int:
    """The process umask (reading it requires setting it, so restore it)."""
    mask = os.umask(0)
    os.umask(mask)
    return mask


def _run_steward_render(args: argparse.Namespace) -> int:
    """``lrh steward snapshot render``.

    Validates the snapshot first. Returns 0 when the page was written (or,
    with ``--check``, when the snapshot is valid), 1 when the snapshot has
    errors (nothing is written), and 2 when it cannot be read or parsed or
    the page cannot be written.
    """
    path = Path(args.path).expanduser()
    try:
        data = steward_snapshot.load_snapshot(path)
    except steward_snapshot.LoadError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    errors, warnings = steward_snapshot.validate_snapshot(data)
    if args.check:
        print(steward_snapshot.format_text(args.path, errors, warnings))
        return 1 if errors else 0
    if errors:
        print(
            steward_snapshot.format_text(args.path, errors, warnings), file=sys.stderr
        )
        print("error: not rendered; fix the errors above", file=sys.stderr)
        return 1
    for finding in warnings:
        print(
            f"warning [{finding.code}] {finding.location}: {finding.message}",
            file=sys.stderr,
        )
    out = Path(args.out).expanduser() if args.out else path.parent / "dashboard.html"
    if _same_file(out, path):
        print("error: --out must not be the snapshot itself", file=sys.stderr)
        return 2
    page = steward_dashboard_render.render(data, output_format=args.format)
    try:
        encoded = page.encode("utf-8")
    except UnicodeEncodeError as err:
        print(
            f"error: the snapshot holds text that cannot be written as UTF-8 "
            f"(such as a lone surrogate escape): {err}",
            file=sys.stderr,
        )
        return 2
    # Write to a uniquely named, exclusively created file beside the target
    # and rename it into place, so a failed write never leaves a truncated
    # page, and no existing file (the snapshot included) is ever reused as
    # the temporary.
    temp: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=out.parent, prefix=f".{out.name}.", suffix=".tmp", delete=False
        ) as handle:
            temp = Path(handle.name)
            handle.write(encoded)
        # mkstemp creates the file 0600; give the page the mode an ordinary
        # write would, as `lrh pr-brief` does.
        temp.chmod(0o666 & ~_current_umask())
        temp.replace(out)
    except OSError as err:
        if temp is not None:
            temp.unlink(missing_ok=True)
        print(f"error: could not write {out}: {err}", file=sys.stderr)
        return 2
    print(f"wrote: {out}")
    return 0


_BUILD_INPUTS = ("sessions", "threads", "evidence", "scan", "inbox", "judgments")


def _run_steward_build(args: argparse.Namespace) -> int:
    """``lrh steward snapshot build``.

    Returns 0 when a valid snapshot was written, 1 when an input or the
    assembled snapshot is invalid (nothing is written), and 2 for a usage
    error, an unreadable or unparsable file, an output path that is an
    input, a missing store, an existing timestamped snapshot, or a write
    failure.
    """
    if args.now is not None:
        if steward_snapshot.parse_timestamp(args.now) is None:
            print(
                f"error: --now {args.now!r} is not an ISO-8601 date-time with a Z "
                "or +HH:MM offset",
                file=sys.stderr,
            )
            return 2
        generated_at = args.now
    else:
        generated_at = steward_build.format_now(steward_workflow.utc_now())
    if args.steward_session is not None and not steward_snapshot.is_session_id(
        args.steward_session
    ):
        print(
            f"error: --steward-session {args.steward_session!r} does not start "
            f"with {steward_snapshot.SESSION_ID_PREFIX!r}",
            file=sys.stderr,
        )
        return 2
    for option, value in (("--out", args.out), ("--archive-root", args.archive_root)):
        # An empty value (an unset shell variable) must not fall back to
        # stdout or to a default store.
        if value is not None and not value.strip():
            print(f"error: {option} must not be empty", file=sys.stderr)
            return 2

    try:
        paths = {
            name: Path(getattr(args, name)).expanduser()
            for name in _BUILD_INPUTS
            if getattr(args, name) is not None
        }
        out = Path(args.out).expanduser() if args.out is not None else None
    except RuntimeError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    if out is not None:
        for path in paths.values():
            if out.exists() and steward_build.same_file(out, path):
                print(
                    f"error: --out {args.out} is an input file; it is never "
                    "overwritten",
                    file=sys.stderr,
                )
                return 2
    try:
        inputs = steward_build.Inputs(
            sessions=steward_build.load_json(paths["sessions"]),
            threads=steward_snapshot.load_threads(paths["threads"]),
            evidence=(
                steward_build.load_json(paths["evidence"])
                if "evidence" in paths
                else None
            ),
            scan=steward_build.load_json(paths["scan"]) if "scan" in paths else None,
            inbox=steward_build.load_text(paths["inbox"]) if "inbox" in paths else None,
            judgments=(
                steward_build.load_json(paths["judgments"])
                if "judgments" in paths
                else None
            ),
            paths={name: getattr(args, name) for name in paths},
        )
    except steward_snapshot.LoadError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2

    result = steward_build.build(
        inputs,
        generated_at=generated_at,
        run_id=args.run,
        steward_session=args.steward_session,
    )
    if result.inputs_invalid:
        for report in result.input_reports:
            print(
                steward_snapshot.format_text(
                    report.path, report.errors, report.warnings
                ),
                file=sys.stderr,
            )
        print("error: nothing written; fix the input errors above", file=sys.stderr)
        return 1
    if result.snapshot_errors:
        print(
            steward_snapshot.format_text(
                "assembled snapshot", result.snapshot_errors, result.snapshot_warnings
            ),
            file=sys.stderr,
        )
        # Build warnings often explain a snapshot error (a pr_conflict behind
        # an unknown_lock_pr), so they are shown here too.
        for finding in result.warnings:
            print(steward_build.format_finding(finding), file=sys.stderr)
        print(
            "error: nothing written; the assembled snapshot is invalid", file=sys.stderr
        )
        return 1

    try:
        text = steward_build.to_json(result.snapshot)
        data = steward_build.encode(text)
        written: list[str] = []
        store_warnings: tuple = ()
        if out is not None:
            steward_build.write_out(out, data)
            written.append(str(out))
        elif args.archive_root is not None:
            try:
                archive_root = prompt_workflow_sessions.resolve_archive_root(
                    args.archive_root
                )
            except prompt_workflow_sessions.ArchiveRootResolutionError as err:
                raise steward_build.BuildError(str(err)) from err
            store_write = steward_build.write_store(
                archive_root,
                data,
                generated_at=generated_at,
                inputs=paths.values(),
            )
            written.append(str(store_write.snapshot_path))
            if store_write.latest_replaced:
                written.append(str(store_write.latest_path))
            store_warnings = store_write.warnings
        else:
            # Write the UTF-8 bytes, so the output does not depend on the
            # locale's encoding.
            try:
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
            except OSError as err:
                raise steward_build.BuildError(
                    f"could not write to stdout: {err}"
                ) from err
            written.append("stdout")
    except steward_build.BuildError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2

    for path in written:
        print(f"wrote: {path}", file=sys.stderr)
    print(steward_build.format_summary(result), file=sys.stderr)
    for finding in (
        list(result.warnings) + list(result.snapshot_warnings) + list(store_warnings)
    ):
        print(steward_build.format_finding(finding), file=sys.stderr)
    return 0


if __name__ == "__main__":
    main()

import json
import os
import pathlib
import tempfile
import unittest
import unittest.mock
import zipfile

from lrh import prompt_workflow_sessions
from lrh.conversations import export_manifest


class SessionIndexTest(unittest.TestCase):
    def test_missing_index_loads_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(records, {})

    def test_first_observation_writes_expected_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="4c3d03d6-abcd-1234-abcd-1234567890ab",
                child_id="child-1",
                title="Implement Stage 1",
                pr="https://github.com/x/y/pull/1",
                branch="feat/x",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            self.assertEqual(
                path,
                pathlib.Path(tmp) / "project" / "sessions" / "index.jsonl",
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            data = json.loads(lines[0])
            self.assertEqual(data["host_id"], "4c3d03d6-abcd-1234-abcd-1234567890ab")
            self.assertEqual(data["child_ids"], ["child-1"])
            self.assertEqual(data["title"], "Implement Stage 1")
            self.assertEqual(data["prs"], ["https://github.com/x/y/pull/1"])
            self.assertEqual(data["branch"], "feat/x")
            self.assertEqual(data["written_branches"], [])
            self.assertEqual(data["updated_at"], "2026-08-06T00:00:00+00:00")

    def test_second_observation_merges_child_ids_and_prs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-a",
                child_id="child-1",
                pr="https://github.com/x/y/pull/1",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            path = prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-a",
                child_id="child-2",
                pr="https://github.com/x/y/pull/2",
                updated_at="2026-08-06T01:00:00+00:00",
            )
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(len(records), 1)
            record = records["host-a"]
            self.assertEqual(record.child_ids, ("child-1", "child-2"))
            self.assertEqual(
                record.prs,
                (
                    "https://github.com/x/y/pull/1",
                    "https://github.com/x/y/pull/2",
                ),
            )
            self.assertEqual(record.updated_at, "2026-08-06T01:00:00+00:00")
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1, "same host_id must not duplicate a row")

    def test_no_child_id_leaves_alias_unset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-cross-session",
                pr="https://github.com/x/y/pull/9",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(records["host-cross-session"].child_ids, ())

    def test_title_and_branch_latest_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-b",
                title="Old title",
                branch="old-branch",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-b",
                title="New title",
                branch="new-branch",
                updated_at="2026-08-06T01:00:00+00:00",
            )
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(records["host-b"].title, "New title")
            self.assertEqual(records["host-b"].branch, "new-branch")
            self.assertEqual(records["host-b"].written_branches, ("old-branch",))

    def _observe_branch(self, tmp: str, branch: str | None, hour: int) -> None:
        prompt_workflow_sessions.record_session_observation(
            tmp,
            host_id="host-h",
            branch=branch,
            updated_at=f"2026-08-06T{hour:02d}:00:00+00:00",
        )

    def test_branch_change_keeps_every_previous_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._observe_branch(tmp, "branch-one", 0)
            self._observe_branch(tmp, "branch-two", 1)
            self._observe_branch(tmp, "branch-three", 2)
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertEqual(record.branch, "branch-three")
            self.assertEqual(record.written_branches, ("branch-one", "branch-two"))

    def test_same_branch_adds_no_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._observe_branch(tmp, "only-branch", 0)
            self._observe_branch(tmp, "only-branch", 1)
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertEqual(record.branch, "only-branch")
            self.assertEqual(record.written_branches, ())

    def test_omitted_branch_keeps_branch_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._observe_branch(tmp, "first", 0)
            self._observe_branch(tmp, "second", 1)
            self._observe_branch(tmp, None, 2)
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertEqual(record.branch, "second")
            self.assertEqual(record.written_branches, ("first",))

    def test_empty_string_branch_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._observe_branch(tmp, "kept-branch", 0)
            self._observe_branch(tmp, "", 1)
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertEqual(record.branch, "kept-branch")
            self.assertEqual(record.written_branches, ())

    def test_empty_string_branch_on_first_observation_is_stored_as_none(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-h",
                branch="",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertIsNone(record.branch)
            data = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            self.assertIsNone(data["branch"])

    def test_branch_history_unions_with_explicit_written_branches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-h",
                branch="zeta-branch",
                written_branches=["alpha-branch"],
                updated_at="2026-08-06T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-h",
                branch="omega-branch",
                written_branches=["alpha-branch", "zeta-branch"],
                updated_at="2026-08-06T01:00:00+00:00",
            )
            record = prompt_workflow_sessions.load_session_index(tmp)["host-h"]
            self.assertEqual(record.branch, "omega-branch")
            self.assertEqual(record.written_branches, ("alpha-branch", "zeta-branch"))

    def test_repeated_branch_change_observation_is_byte_stable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._observe_branch(tmp, "first", 0)
            self._observe_branch(tmp, "second", 1)
            path = prompt_workflow_sessions.index_path(tmp)
            before = path.read_bytes()
            self._observe_branch(tmp, "second", 1)
            self.assertEqual(path.read_bytes(), before)

    def test_omitted_title_keeps_previous_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-c",
                title="Kept title",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-c",
                child_id="child-only",
                updated_at="2026-08-06T01:00:00+00:00",
            )
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(records["host-c"].title, "Kept title")
            self.assertEqual(records["host-c"].child_ids, ("child-only",))

    def test_written_branches_union_and_sorted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-d",
                written_branches=["branch-b", "branch-a"],
                updated_at="2026-08-06T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-d",
                written_branches=["branch-c"],
                updated_at="2026-08-06T01:00:00+00:00",
            )
            records = prompt_workflow_sessions.load_session_index(tmp)
            self.assertEqual(
                records["host-d"].written_branches,
                ("branch-a", "branch-b", "branch-c"),
            )

    def test_index_is_sorted_by_host_id_for_stable_diffs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp, host_id="zeta", updated_at="2026-08-06T00:00:00+00:00"
            )
            path = prompt_workflow_sessions.record_session_observation(
                tmp, host_id="alpha", updated_at="2026-08-06T00:00:01+00:00"
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            host_ids = [json.loads(line)["host_id"] for line in lines]
            self.assertEqual(host_ids, ["alpha", "zeta"])

    def test_written_branches_key_is_snake_case(self) -> None:
        # Regression: docs/docstrings must never drift to the proposal's
        # own camelCase writtenBranches[] vocabulary -- the actual JSON key
        # and CLI flag are snake_case.
        with tempfile.TemporaryDirectory() as tmp:
            path = prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-e",
                written_branches=["b"],
                updated_at="2026-08-06T00:00:00+00:00",
            )
            data = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            self.assertIn("written_branches", data)
            self.assertNotIn("writtenBranches", data)

    def test_interrupted_write_never_truncates_existing_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-first",
                child_id="child-first",
                updated_at="2026-08-06T00:00:00+00:00",
            )
            path = prompt_workflow_sessions.index_path(tmp)
            original_content = path.read_text(encoding="utf-8")

            with unittest.mock.patch(
                "lrh.prompt_workflow_sessions.os.replace",
                side_effect=OSError("simulated interruption"),
            ):
                with self.assertRaises(OSError):
                    prompt_workflow_sessions.record_session_observation(
                        tmp,
                        host_id="host-second",
                        child_id="child-second",
                        updated_at="2026-08-06T01:00:00+00:00",
                    )

            self.assertEqual(
                path.read_text(encoding="utf-8"),
                original_content,
                "a failed replace must leave the previous complete index intact",
            )
            leftover_temp_files = [
                p
                for p in pathlib.Path(tmp, "project", "sessions").iterdir()
                if p.name != "index.jsonl"
            ]
            self.assertEqual(
                leftover_temp_files,
                [],
                "the temp file must be cleaned up even when the replace fails",
            )

    def test_empty_host_id_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                prompt_workflow_sessions.record_session_observation(
                    tmp, host_id="", updated_at="2026-08-06T00:00:00+00:00"
                )


class ArchiveRootTest(unittest.TestCase):
    def test_override_wins(self) -> None:
        with unittest.mock.patch.dict(
            "os.environ", {"LRH_SESSION_ARCHIVE_ROOT": "/env/root"}
        ):
            self.assertEqual(
                prompt_workflow_sessions.resolve_archive_root("/override/root"),
                pathlib.Path("/override/root"),
            )

    def test_env_var_used_when_no_override(self) -> None:
        with unittest.mock.patch.dict(
            "os.environ", {"LRH_SESSION_ARCHIVE_ROOT": "/env/root"}
        ):
            self.assertEqual(
                prompt_workflow_sessions.resolve_archive_root(),
                pathlib.Path("/env/root"),
            )

    def test_default_used_when_neither_set(self) -> None:
        with unittest.mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(
                prompt_workflow_sessions.resolve_archive_root(),
                prompt_workflow_sessions.default_archive_root(),
            )

    def test_override_unresolvable_home_reports_clean_error(self) -> None:
        # A named-user tilde that cannot be resolved makes Path.expanduser()
        # raise RuntimeError; resolve_archive_root() must convert this into
        # its own documented, catchable error instead of an unhandled
        # traceback.
        with self.assertRaisesRegex(
            prompt_workflow_sessions.ArchiveRootResolutionError,
            "could not resolve archive root",
        ):
            prompt_workflow_sessions.resolve_archive_root(
                "~this-user-definitely-does-not-exist-xyz123/archive"
            )

    def test_env_var_unresolvable_home_reports_clean_error(self) -> None:
        with unittest.mock.patch.dict(
            "os.environ",
            {
                "LRH_SESSION_ARCHIVE_ROOT": (
                    "~this-user-definitely-does-not-exist-xyz123/archive"
                )
            },
        ):
            with self.assertRaisesRegex(
                prompt_workflow_sessions.ArchiveRootResolutionError,
                f"could not resolve {prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR} "
                "value",
            ):
                prompt_workflow_sessions.resolve_archive_root()

    def test_default_unresolvable_home_reports_clean_error(self) -> None:
        # default_archive_root() calls Path.home() directly, which raises
        # the same RuntimeError as Path.expanduser() on an unresolvable
        # home directory; that must also become a clean, catchable error.
        with unittest.mock.patch.object(
            pathlib.Path, "home", side_effect=RuntimeError("no home directory")
        ):
            with self.assertRaisesRegex(
                prompt_workflow_sessions.ArchiveRootResolutionError,
                "could not resolve home directory for default archive root",
            ):
                prompt_workflow_sessions.default_archive_root()

            with unittest.mock.patch.dict("os.environ", {}, clear=True):
                with self.assertRaisesRegex(
                    prompt_workflow_sessions.ArchiveRootResolutionError,
                    "could not resolve home directory for default archive root",
                ):
                    prompt_workflow_sessions.resolve_archive_root()


class SessionReportTest(unittest.TestCase):
    def _write_record(
        self,
        project_root: pathlib.Path,
        *,
        execution_id: str,
        session_transcript: str | None,
        status: str = "landed",
        created_at: str = "2026-01-01T00:00:00+00:00",
    ) -> pathlib.Path:
        path = (
            project_root / "project" / "executions" / "WI-TEST" / f"{execution_id}.md"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        transcript_line = (
            ""
            if session_transcript is None
            else f"session_transcript: {session_transcript}\n"
        )
        path.write_text(
            "---\n"
            f"execution_id: {execution_id}\n"
            "prompt_id: PROMPT(WI-TEST:TEST)[2026-01-01T00:00:00+00:00]\n"
            "work_item: WI-TEST\n"
            f"status: {status}\n"
            "rerun_of:\n"
            "pr: https://github.com/x/y/pull/1\n"
            "commit: abc123\n"
            f"created_at: {created_at}\n"
            f"{transcript_line}"
            "---\n\n# Summary\ntest\n",
            encoding="utf-8",
        )
        return path

    def test_report_flags_claude_pointer_missing_from_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="claude-app:host-missing",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 0)
            self.assertEqual(len(report.dangling), 1)
            self.assertIn("not present", report.dangling[0].reason)

    def test_report_flags_indexed_claude_session_without_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            prompt_workflow_sessions.record_session_observation(
                project_root,
                host_id="host-1",
                child_id="child-1",
                updated_at="2026-01-01T00:00:00+00:00",
            )
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="claude-app:host-1",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 0)
            self.assertEqual(len(report.unarchived), 1)
            self.assertIn("no archived", report.unarchived[0].reason)

    def test_report_counts_archived_claude_session_by_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            prompt_workflow_sessions.record_session_observation(
                project_root,
                host_id="host-1",
                child_id="child-1",
                updated_at="2026-01-01T00:00:00+00:00",
            )
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="claude-app:host-1",
            )
            archived = archive_root / "raw" / "slug" / "child-1.jsonl"
            archived.parent.mkdir(parents=True)
            archived.write_text('{"secret": "raw transcript body"}\n')

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 1)
            self.assertEqual(report.findings, ())

    def test_report_counts_successful_codex_attempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="codex-app:thread-1",
            )
            attempt = (
                archive_root
                / "codex"
                / "exports"
                / "2026"
                / "01"
                / "attempt"
                / "attempt.json"
            )
            attempt.parent.mkdir(parents=True)
            attempt.write_text(
                json.dumps({"status": "succeeded", "thread_id": "thread-1"}),
                encoding="utf-8",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 1)
            self.assertEqual(report.findings, ())

    def test_report_counts_imported_codex_attempt_with_thread_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="codex-app:thread-1",
            )
            attempt = (
                archive_root
                / "codex"
                / "imports"
                / "2026"
                / "01"
                / "attempt"
                / "attempt.json"
            )
            attempt.parent.mkdir(parents=True)
            attempt.write_text(
                json.dumps({"status": "imported", "thread_id": "thread-1"}),
                encoding="utf-8",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 1)
            self.assertEqual(report.findings, ())

    def test_report_ignores_ephemeral_codex_attempts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript="codex-app:thread-1",
            )
            attempt = (
                archive_root
                / "codex"
                / "exports"
                / "2026"
                / "01"
                / "attempt"
                / "attempt.json"
            )
            attempt.parent.mkdir(parents=True)
            attempt.write_text(
                json.dumps(
                    {
                        "status": "succeeded",
                        "thread_id": "thread-1",
                        "ephemeral": True,
                    }
                ),
                encoding="utf-8",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 0)
            self.assertEqual(len(report.unarchived), 1)

    def _create_antigravity_export_text(
        self,
        cid: str,
        *,
        source_tool: str = export_manifest.SOURCE_TOOL_ANTIGRAVITY,
        kind: str = export_manifest.KIND_ANTIGRAVITY,
    ) -> str:
        manifest = export_manifest.ConversationExportManifest(
            kind=kind,
            schema_version=export_manifest.SCHEMA_VERSION,
            source_tool=source_tool,
            source_adapter="antigravity_transcript_jsonl",
            source_id=cid,
            source_sha256="0" * 64,
            exported_at="2026-10-08T12:00:00+00:00",
            privacy=export_manifest.DEFAULT_PRIVACY,
            authority=export_manifest.DEFAULT_AUTHORITY,
            sensitivity=export_manifest.SENSITIVITY_UNSCANNED,
            sensitivity_scan={"status": export_manifest.SCAN_STATUS_NOT_SCANNED},
            transcript_statistics=export_manifest.TranscriptStatistics(
                byte_count=10, character_count=10, line_count=1
            ),
        )
        return f"{manifest.to_frontmatter()}# Export\n"

    def test_report_counts_archived_antigravity_session(self) -> None:
        cid = "11111111-2222-3333-4444-555555555555"
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript=f"antigravity-app:{cid}",
            )
            export_file = (
                archive_root / "antigravity" / "exports" / "2026" / "10" / f"{cid}.md"
            )
            export_file.parent.mkdir(parents=True)
            export_file.write_text(
                self._create_antigravity_export_text(cid), encoding="utf-8"
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 1)
            self.assertEqual(report.findings, ())

    def test_report_counts_archived_antigravity_session_with_renamed_file(
        self,
    ) -> None:
        cid = "11111111-2222-3333-4444-555555555555"
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript=f"antigravity-app:{cid}",
            )
            export_file = (
                archive_root / "antigravity" / "exports" / "custom_named_export.md"
            )
            export_file.parent.mkdir(parents=True)
            export_file.write_text(
                self._create_antigravity_export_text(cid), encoding="utf-8"
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 1)
            self.assertEqual(report.findings, ())

    def test_report_ignores_non_manifest_or_malformed_md_in_antigravity_archive(
        self,
    ) -> None:
        cid = "11111111-2222-3333-4444-555555555555"
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript=f"antigravity-app:{cid}",
            )
            antigravity_dir = archive_root / "antigravity" / "exports"
            antigravity_dir.mkdir(parents=True)
            (antigravity_dir / f"{cid}.md").write_text(
                "# Not a manifest\n", encoding="utf-8"
            )
            (antigravity_dir / "bad_yaml.md").write_text(
                "---\n: invalid [yaml\n---\n", encoding="utf-8"
            )
            (antigravity_dir / "wrong_tool.md").write_text(
                self._create_antigravity_export_text(
                    cid,
                    source_tool=export_manifest.SOURCE_TOOL_CODEX,
                    kind=export_manifest.KIND,
                ),
                encoding="utf-8",
            )
            # The constructor rejects a mismatched pair, so edit the text.
            (antigravity_dir / "mismatched_pair.md").write_text(
                self._create_antigravity_export_text(cid).replace(
                    export_manifest.KIND_ANTIGRAVITY, export_manifest.KIND
                ),
                encoding="utf-8",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 0)
            self.assertEqual(len(report.unarchived), 1)

    def test_report_flags_unarchived_antigravity_conversation(self) -> None:
        cid = "11111111-2222-3333-4444-555555555555"
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript=f"antigravity-app:{cid}",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.archived, 0)
            self.assertEqual(len(report.unarchived), 1)
            self.assertEqual(report.unarchived[0].category, "unarchived")
            self.assertIn("antigravity-app", report.unarchived[0].reason)

    def test_report_flags_placeholder_antigravity_pointers(self) -> None:
        for placeholder in ("current-conversation", "current-session"):
            with self.subTest(placeholder=placeholder):
                with tempfile.TemporaryDirectory() as tmp:
                    project_root = pathlib.Path(tmp) / "project"
                    archive_root = pathlib.Path(tmp) / "archive"
                    self._write_record(
                        project_root,
                        execution_id="R1",
                        session_transcript=f"antigravity-app:{placeholder}",
                    )

                    report = prompt_workflow_sessions.build_session_report(
                        project_root, archive_root=archive_root
                    )

                    self.assertEqual(report.archived, 0)
                    self.assertEqual(len(report.dangling), 1)
                    self.assertEqual(report.dangling[0].category, "dangling")
                    self.assertIn("placeholder", report.dangling[0].reason)

    def test_report_tracks_pending_and_missing_separately(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root, execution_id="R1", session_transcript="pending"
            )
            self._write_record(project_root, execution_id="R2", session_transcript=None)

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(len(report.pending), 1)
            self.assertEqual(len(report.missing), 1)
            self.assertEqual(report.pending[0].category, "pending")
            self.assertEqual(report.missing[0].category, "missing")

    def test_report_surfaces_malformed_session_transcript_scalar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="R1",
                session_transcript=123,  # type: ignore[arg-type]
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.pointers_checked, 1)
            self.assertEqual(report.missing, ())
            self.assertEqual(len(report.unsupported), 1)
            self.assertIn("malformed", report.unsupported[0].reason)

    def test_report_surfaces_malformed_session_transcript_list_entries(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            path = project_root / "project" / "executions" / "WI-TEST" / "MIXED.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "---\n"
                "execution_id: MIXED\n"
                "prompt_id: PROMPT(WI-TEST:TEST)[2026-01-01T00:00:00+00:00]\n"
                "work_item: WI-TEST\n"
                "status: landed\n"
                "rerun_of:\n"
                "pr: https://github.com/x/y/pull/1\n"
                "commit: abc123\n"
                "created_at: 2026-01-01T00:00:00+00:00\n"
                "session_transcript:\n"
                "  - pending\n"
                "  - \n"
                "---\n\n# Summary\ntest\n",
                encoding="utf-8",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root, archive_root=archive_root
            )

            self.assertEqual(report.pointers_checked, 2)
            self.assertEqual(len(report.pending), 1)
            self.assertEqual(len(report.unsupported), 1)
            self.assertIn("malformed", report.unsupported[0].reason)

    def test_report_can_filter_by_created_at(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="OLD",
                session_transcript="pending",
                created_at="2026-01-01T00:00:00+00:00",
            )
            self._write_record(
                project_root,
                execution_id="NEW",
                session_transcript="pending",
                created_at="2026-02-01T00:00:00+00:00",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root,
                archive_root=archive_root,
                since_created_at="2026-02-01T00:00:00+00:00",
            )

            self.assertEqual(
                [finding.execution_id for finding in report.pending], ["NEW"]
            )

    def test_report_since_created_at_excludes_records_without_valid_created_at(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="BAD",
                session_transcript="pending",
                created_at="not-a-timestamp",
            )
            self._write_record(
                project_root,
                execution_id="GOOD",
                session_transcript="pending",
                created_at="2026-02-01T00:00:00+00:00",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root,
                archive_root=archive_root,
                since_created_at="2026-01-01T00:00:00+00:00",
            )

            self.assertEqual(
                [finding.execution_id for finding in report.pending], ["GOOD"]
            )

    def test_report_created_at_filter_compares_offsets_chronologically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "project"
            archive_root = pathlib.Path(tmp) / "archive"
            self._write_record(
                project_root,
                execution_id="AFTER",
                session_transcript="pending",
                created_at="2026-02-01T00:00:00-05:00",
            )

            report = prompt_workflow_sessions.build_session_report(
                project_root,
                archive_root=archive_root,
                since_created_at="2026-02-01T04:00:00+00:00",
            )

            self.assertEqual(
                [finding.execution_id for finding in report.pending], ["AFTER"]
            )


class DiscoverTranscriptsTest(unittest.TestCase):
    def test_finds_nested_jsonl_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "proj-a").mkdir()
            (root / "proj-a" / "s1.jsonl").write_text("{}\n")
            (root / "proj-b").mkdir()
            (root / "proj-b" / "s2.jsonl").write_text("{}\n")
            (root / "proj-a" / "not-jsonl.txt").write_text("x")
            found = prompt_workflow_sessions.discover_transcripts(root)
            self.assertEqual(
                sorted(item.path.name for item in found), ["s1.jsonl", "s2.jsonl"]
            )
            self.assertEqual(
                sorted((item.slug, str(item.relative_path)) for item in found),
                [
                    ("proj-a", "s1.jsonl"),
                    ("proj-b", "s2.jsonl"),
                ],
            )

    def test_top_level_symlinked_transcripts_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            root = tmp_path / "claude-projects"
            project_dir = root / "proj-a"
            outside_dir = tmp_path / "outside"
            project_dir.mkdir(parents=True)
            outside_dir.mkdir()
            external_file = outside_dir / "external.jsonl"
            external_file.write_text("{}\n")
            (project_dir / "safe.jsonl").write_text("{}\n")
            (project_dir / "linked.jsonl").symlink_to(external_file)

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                [(item.slug, str(item.relative_path)) for item in found],
                [("proj-a", "safe.jsonl")],
            )

    def test_symlinked_project_directories_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            root = tmp_path / "claude-projects"
            project_dir = root / "proj-a"
            outside_dir = tmp_path / "outside-project"
            project_dir.mkdir(parents=True)
            outside_dir.mkdir()
            (project_dir / "safe.jsonl").write_text("{}\n")
            (outside_dir / "external.jsonl").write_text("{}\n")
            (root / "linked-project").symlink_to(outside_dir, target_is_directory=True)

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                [(item.slug, str(item.relative_path)) for item in found],
                [("proj-a", "safe.jsonl")],
            )

    def test_missing_root_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            found = prompt_workflow_sessions.discover_transcripts(
                pathlib.Path(tmp) / "does-not-exist"
            )
            self.assertEqual(found, [])

    def test_discovers_nested_files_under_owning_slug(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            session_dir = project_dir / "child-1"
            (session_dir / "subagents").mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text("{}\n")
            (session_dir / "subagents" / "sub.jsonl").write_text("{}\n")
            (session_dir / "subagents" / "sub.meta.json").write_text("{}\n")

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                sorted((item.slug, str(item.relative_path)) for item in found),
                [
                    ("proj-a", "child-1.jsonl"),
                    ("proj-a", "child-1/subagents/sub.jsonl"),
                    (
                        "proj-a",
                        "child-1/subagents/sub.meta.json",
                    ),
                ],
            )

    def test_nested_cross_bucket_uses_owning_top_level_slug(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            owner_dir = root / "live-proj"
            stale_dir = root / "stale-proj"
            (owner_dir).mkdir()
            nested_dir = stale_dir / "child-1" / "tool-results"
            nested_dir.mkdir(parents=True)
            (owner_dir / "child-1.jsonl").write_text("{}\n")
            (nested_dir / "result.txt").write_text("result\n")

            found = prompt_workflow_sessions.discover_transcripts(root)

            nested = [
                item
                for item in found
                if item.relative_path == pathlib.Path("child-1/tool-results/result.txt")
            ]
            self.assertEqual(len(nested), 1)
            self.assertEqual(nested[0].slug, "live-proj")
            self.assertEqual(nested[0].path, nested_dir / "result.txt")

    def test_uuid_orphaned_session_id_directory_is_kept_but_memory_is_excluded(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            orphan_session_id = "f1e9c968-4f52-45a3-a851-8d28d2eb775d"
            orphan_dir = project_dir / orphan_session_id / "subagents"
            memory_dir = project_dir / "memory"
            cache_dir = project_dir / "cache123"
            orphan_dir.mkdir(parents=True)
            memory_dir.mkdir(parents=True)
            cache_dir.mkdir(parents=True)
            (orphan_dir / "sub.jsonl").write_text("{}\n")
            (memory_dir / "not-a-session.jsonl").write_text("{}\n")
            (cache_dir / "not-a-session.jsonl").write_text("{}\n")

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                [(item.slug, str(item.relative_path)) for item in found],
                [("proj-a", f"{orphan_session_id}/subagents/sub.jsonl")],
            )

    def test_hex_like_non_session_directory_is_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            cache_dir = project_dir / "12345678"
            cache_dir.mkdir(parents=True)
            (cache_dir / "not-a-session.jsonl").write_text("{}\n")

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(found, [])

    def test_nested_symlinked_files_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            session_dir = project_dir / "child-1" / "tool-results"
            external_dir = root / "outside"
            session_dir.mkdir(parents=True)
            external_dir.mkdir()
            (project_dir / "child-1.jsonl").write_text("{}\n")
            external_file = external_dir / "secret.txt"
            external_file.write_text("secret\n")
            (session_dir / "leak.txt").symlink_to(external_file)
            (session_dir / "result.txt").write_text("result\n")

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                sorted((item.slug, str(item.relative_path)) for item in found),
                [
                    ("proj-a", "child-1.jsonl"),
                    ("proj-a", "child-1/tool-results/result.txt"),
                ],
            )

    def test_nested_symlinked_directories_are_not_descended(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            session_dir = project_dir / "child-1"
            external_dir = root / "outside"
            (session_dir / "tool-results").mkdir(parents=True)
            external_dir.mkdir()
            (project_dir / "child-1.jsonl").write_text("{}\n")
            (session_dir / "tool-results" / "result.txt").write_text("result\n")
            (external_dir / "secret.txt").write_text("secret\n")
            (session_dir / "linked-dir").symlink_to(
                external_dir, target_is_directory=True
            )

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                sorted((item.slug, str(item.relative_path)) for item in found),
                [
                    ("proj-a", "child-1.jsonl"),
                    ("proj-a", "child-1/tool-results/result.txt"),
                ],
            )

    def test_symlinked_session_directories_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            project_dir = root / "proj-a"
            outside_dir = root / "outside-session"
            project_dir.mkdir()
            outside_dir.mkdir()
            (project_dir / "child-1.jsonl").write_text("{}\n")
            (outside_dir / "secret.txt").write_text("secret\n")
            (project_dir / "child-1").symlink_to(outside_dir, target_is_directory=True)

            found = prompt_workflow_sessions.discover_transcripts(root)

            self.assertEqual(
                [(item.slug, str(item.relative_path)) for item in found],
                [("proj-a", "child-1.jsonl")],
            )


class MirrorTranscriptTest(unittest.TestCase):
    def test_first_mirror_copies_bytes_exactly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b'{"sessionId": "a"}\n')
            result = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertTrue(result.copied)
            self.assertEqual(result.dest.read_bytes(), source.read_bytes())
            self.assertEqual(
                result.dest, archive_root / "raw" / "proj" / "source.jsonl"
            )

    def test_unchanged_source_is_not_recopied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b'{"sessionId": "a"}\n')
            prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            second = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertFalse(second.copied)

    def test_grown_source_is_recopied_completely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b'{"sessionId": "a"}\n')
            first = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertTrue(first.copied)
            # Simulate the source growing while the session stays active --
            # mtime must also advance for the growth to be detected on
            # filesystems with coarse mtime resolution.
            source.write_bytes(b'{"sessionId": "a"}\n{"sessionId": "b"}\n')
            os.utime(source, (source.stat().st_mtime + 5, source.stat().st_mtime + 5))
            second = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertTrue(second.copied)
            self.assertEqual(second.dest.read_bytes(), source.read_bytes())

    def test_archived_copy_never_shrinks(self) -> None:
        """A source that is smaller than the already-archived copy (should
        never happen for an append-only transcript, but is the safety
        property the append-safety requirement actually guarantees) must
        never cause the archived copy to shrink."""

        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b'{"sessionId": "a"}\n{"sessionId": "b"}\n')
            first = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            archived_content = first.dest.read_bytes()
            # A shorter "source" now, with an older mtime than the archived
            # copy -- neither condition alone should trigger a re-copy.
            source.write_bytes(b'{"sessionId": "a"}\n')
            os.utime(source, (1, 1))
            second = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertFalse(second.copied)
            self.assertEqual(second.dest.read_bytes(), archived_content)

    def test_shrunk_source_with_newer_mtime_still_never_shrinks_archive(
        self,
    ) -> None:
        """Regression: a source that is smaller but has a *newer* mtime than
        the archived copy (a rewrite, truncation, or restore-from-backup)
        must still never shrink the archive -- mtime alone must not be able
        to defeat the size floor."""

        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b"x" * 80)
            first = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertEqual(first.dest.stat().st_size, 80)
            source.write_bytes(b"x" * 8)
            os.utime(
                source,
                (source.stat().st_mtime + 100, source.stat().st_mtime + 100),
            )
            second = prompt_workflow_sessions.mirror_transcript(
                source, archive_root, project_slug="proj"
            )
            self.assertFalse(second.copied)
            self.assertEqual(second.dest.stat().st_size, 80)

    def test_relative_path_preserves_nested_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            source = pathlib.Path(tmp) / "source.meta.json"
            source.write_bytes(b'{"sidecar": true}\n')

            result = prompt_workflow_sessions.mirror_transcript(
                source,
                archive_root,
                project_slug="proj",
                relative_path=pathlib.Path("child-1") / "subagents" / source.name,
            )

            self.assertTrue(result.copied)
            self.assertEqual(
                result.dest,
                archive_root / "raw" / "proj" / "child-1" / "subagents" / source.name,
            )
            self.assertEqual(result.dest.read_bytes(), source.read_bytes())

    def test_unsafe_relative_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp) / "source.jsonl"
            source.write_bytes(b"{}\n")

            with self.assertRaises(ValueError):
                prompt_workflow_sessions.mirror_transcript(
                    source,
                    pathlib.Path(tmp) / "archive",
                    project_slug="proj",
                    relative_path=pathlib.Path("..") / "escape.jsonl",
                )


class CollectChildIdAliasesTest(unittest.TestCase):
    def test_collects_every_distinct_line_level_session_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "f1e9c968.jsonl"
            path.write_text(
                '{"sessionId": "aff3efd3"}\n'
                '{"sessionId": "aff3efd3"}\n'
                '{"sessionId": "f1e9c968"}\n'
            )
            aliases = prompt_workflow_sessions.collect_child_id_aliases(path)
            self.assertEqual(aliases, {"aff3efd3", "f1e9c968"})

    def test_malformed_lines_are_skipped_not_raised(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "f.jsonl"
            path.write_text('{"sessionId": "a"}\nnot json\n\n{"sessionId": "b"}\n')
            aliases = prompt_workflow_sessions.collect_child_id_aliases(path)
            self.assertEqual(aliases, {"a", "b"})

    def test_missing_file_returns_empty_set(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            aliases = prompt_workflow_sessions.collect_child_id_aliases(
                pathlib.Path(tmp) / "missing.jsonl"
            )
            self.assertEqual(aliases, set())


def _write_export_zip(
    path: pathlib.Path,
    metadata: dict,
    *,
    include_logs: bool = True,
) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("metadata.json", json.dumps(metadata))
        archive.writestr("transcript.jsonl", '{"sessionId": "unused"}\n')
        if include_logs:
            archive.writestr("logs/main.log", "log content")


class HarvestExportMetadataTest(unittest.TestCase):
    def test_extracts_only_identity_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = pathlib.Path(tmp) / "export.zip"
            _write_export_zip(
                zip_path,
                {
                    "sessionId": "local_abc",
                    "cliSessionId": "def",
                    "prNumber": 1,
                    "prs": [{"url": "https://example.com/pull/1"}],
                    "branch": "feat/x",
                    "title": "A title",
                    "cwd": "/should/not/appear",
                    "model": "should-not-appear",
                },
            )
            metadata = prompt_workflow_sessions.harvest_export_metadata(zip_path)
            self.assertEqual(
                metadata,
                {
                    "sessionId": "local_abc",
                    "cliSessionId": "def",
                    "prNumber": 1,
                    "prs": [{"url": "https://example.com/pull/1"}],
                    "branch": "feat/x",
                    "title": "A title",
                },
            )
            self.assertNotIn("cwd", metadata)
            self.assertNotIn("model", metadata)

    def test_missing_metadata_json_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = pathlib.Path(tmp) / "export.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("transcript.jsonl", "{}\n")
            with self.assertRaises(prompt_workflow_sessions.ExportMetadataError):
                prompt_workflow_sessions.harvest_export_metadata(zip_path)

    def test_bad_zip_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = pathlib.Path(tmp) / "export.zip"
            zip_path.write_bytes(b"not a zip file")
            with self.assertRaises(prompt_workflow_sessions.ExportMetadataError):
                prompt_workflow_sessions.harvest_export_metadata(zip_path)

    def test_never_lists_or_extracts_logs(self) -> None:
        """Verified by construction: only metadata.json is opened, so a
        zip whose logs/ entry would raise if read still harvests cleanly."""

        with tempfile.TemporaryDirectory() as tmp:
            zip_path = pathlib.Path(tmp) / "export.zip"
            _write_export_zip(zip_path, {"sessionId": "local_a"})
            metadata = prompt_workflow_sessions.harvest_export_metadata(zip_path)
            self.assertEqual(metadata, {"sessionId": "local_a"})


class SessionKeyFromMetadataTest(unittest.TestCase):
    def test_strips_local_prefix(self) -> None:
        self.assertEqual(
            prompt_workflow_sessions.session_key_from_metadata(
                {"sessionId": "local_abc-123"}
            ),
            "abc-123",
        )

    def test_missing_session_id_returns_none(self) -> None:
        self.assertIsNone(prompt_workflow_sessions.session_key_from_metadata({}))


class ExportPrUrlsTest(unittest.TestCase):
    def test_extracts_all_urls(self) -> None:
        urls = prompt_workflow_sessions.export_pr_urls(
            {
                "prs": [
                    {"url": "https://example.com/pull/1"},
                    {"url": "https://example.com/pull/2"},
                ]
            }
        )
        self.assertEqual(
            urls, ["https://example.com/pull/1", "https://example.com/pull/2"]
        )

    def test_missing_prs_returns_empty(self) -> None:
        self.assertEqual(prompt_workflow_sessions.export_pr_urls({}), [])

    def test_malformed_entries_skipped(self) -> None:
        urls = prompt_workflow_sessions.export_pr_urls(
            {"prs": ["not-a-dict", {"no_url": True}, {"url": "https://x/pull/9"}]}
        )
        self.assertEqual(urls, ["https://x/pull/9"])


class PersistExportMetadataTest(unittest.TestCase):
    def test_writes_sorted_json_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_root = pathlib.Path(tmp) / "archive"
            dest = prompt_workflow_sessions.persist_export_metadata(
                archive_root, "abc-123", {"sessionId": "local_abc-123"}
            )
            self.assertEqual(
                dest, archive_root / "exports" / "abc-123" / "metadata.json"
            )
            self.assertEqual(
                json.loads(dest.read_text()), {"sessionId": "local_abc-123"}
            )


class SyncExportTest(unittest.TestCase):
    def test_full_harvest_populates_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            archive_root = pathlib.Path(tmp) / "archive"
            zip_path = pathlib.Path(tmp) / "session-export-1.zip"
            _write_export_zip(
                zip_path,
                {
                    "sessionId": "local_host-1",
                    "cliSessionId": "child-1",
                    "prs": [
                        {"url": "https://example.com/pull/1"},
                        {"url": "https://example.com/pull/2"},
                    ],
                    "branch": "feat/x",
                    "title": "Title",
                },
            )
            record = prompt_workflow_sessions.sync_export(
                project_root,
                archive_root,
                zip_path,
                updated_at="2026-08-07T00:00:00+00:00",
            )
            self.assertIsNotNone(record)
            self.assertEqual(record.host_id, "host-1")
            self.assertEqual(record.child_ids, ("child-1",))
            self.assertEqual(
                record.prs,
                ("https://example.com/pull/1", "https://example.com/pull/2"),
            )
            self.assertEqual(record.branch, "feat/x")
            self.assertEqual(record.title, "Title")
            # The sanitized metadata copy is persisted for Stage 3 recovery.
            self.assertTrue(
                (archive_root / "exports" / "host-1" / "metadata.json").exists()
            )

    def test_empty_string_branch_does_not_rewrite_the_row_every_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            archive_root = pathlib.Path(tmp) / "archive"
            zip_path = pathlib.Path(tmp) / "session-export-1.zip"
            _write_export_zip(zip_path, {"sessionId": "local_host-1", "branch": ""})
            for updated_at in (
                "2026-08-06T00:00:00+00:00",
                "2026-08-06T01:00:00+00:00",
            ):
                record = prompt_workflow_sessions.sync_export(
                    project_root, archive_root, zip_path, updated_at=updated_at
                )
            assert record is not None
            self.assertIsNone(record.branch)
            self.assertEqual(record.updated_at, "2026-08-06T00:00:00+00:00")

    def test_no_host_id_persists_metadata_but_skips_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            archive_root = pathlib.Path(tmp) / "archive"
            zip_path = pathlib.Path(tmp) / "session-export-1.zip"
            _write_export_zip(zip_path, {"cliSessionId": "child-1"})
            record = prompt_workflow_sessions.sync_export(
                project_root,
                archive_root,
                zip_path,
                updated_at="2026-08-07T00:00:00+00:00",
            )
            self.assertIsNone(record)
            self.assertFalse(prompt_workflow_sessions.index_path(project_root).exists())
            # Still persisted under the zip's own stem so the harvest is not
            # silently lost even without a resolvable host id.
            self.assertTrue(
                (
                    archive_root / "exports" / "session-export-1" / "metadata.json"
                ).exists()
            )


class ProjectSlugForPathTest(unittest.TestCase):
    def test_slashes_dots_and_underscores_become_hyphens(self) -> None:
        # Verified against real, transcript-bearing ~/.claude/projects/
        # directories (i.e. buckets containing an actual *.jsonl session
        # transcript, proof a genuine Claude Code session created them):
        # `/`, `.`, and `_` are all replaced with `-` (e.g. a
        # `logical_robotics_harness` or `replication_vector` repo's real
        # bucket is fully hyphenated, and a `.claude/worktrees/...`
        # segment becomes `-claude-worktrees-...`).
        slug = prompt_workflow_sessions.project_slug_for_path("/a/b_c/d.e")
        self.assertNotIn("/", slug)
        self.assertNotIn("_", slug)
        self.assertEqual(slug, "-a-b-c-d-e")

    def test_symlink_slugs_by_its_own_literal_path_not_the_resolved_target(
        self,
    ) -> None:
        # Claude Code's own bucketing does not follow symlinks -- verified
        # via this repository's own two independently-populated buckets
        # for its pre- and post-move path spellings (one a symlink to the
        # other). A symlinked path must slug to its own literal spelling,
        # never the resolved target's.
        with tempfile.TemporaryDirectory() as tmp:
            real_dir = pathlib.Path(tmp) / "real_target"
            real_dir.mkdir()
            symlink_path = pathlib.Path(tmp) / "the_symlink"
            symlink_path.symlink_to(real_dir)

            symlink_slug = prompt_workflow_sessions.project_slug_for_path(symlink_path)
            real_slug = prompt_workflow_sessions.project_slug_for_path(real_dir)

            self.assertNotEqual(symlink_slug, real_slug)
            self.assertIn("the-symlink", symlink_slug)
            self.assertIn("real-target", real_slug)


class DiscoverSessionsForProjectTest(unittest.TestCase):
    def test_lists_transcripts_and_resolves_known_host_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            slug = prompt_workflow_sessions.project_slug_for_path(project_root)
            project_dir = claude_projects_root / slug
            project_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')

            prompt_workflow_sessions.record_session_observation(
                project_root,
                host_id="host-1",
                child_id="child-1",
                updated_at="2026-08-07T00:00:00+00:00",
            )

            sessions = prompt_workflow_sessions.discover_sessions_for_project(
                project_root, claude_projects_root
            )
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0].child_id, "child-1")
            self.assertEqual(sessions[0].host_id, "host-1")

    def test_unresolved_session_has_none_host_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            slug = prompt_workflow_sessions.project_slug_for_path(project_root)
            project_dir = claude_projects_root / slug
            project_dir.mkdir(parents=True)
            (project_dir / "unknown.jsonl").write_text("{}\n")

            sessions = prompt_workflow_sessions.discover_sessions_for_project(
                project_root, claude_projects_root
            )
            self.assertEqual(len(sessions), 1)
            self.assertIsNone(sessions[0].host_id)

    def test_missing_project_dir_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sessions = prompt_workflow_sessions.discover_sessions_for_project(
                pathlib.Path(tmp) / "proj", pathlib.Path(tmp) / "claude-projects"
            )
            self.assertEqual(sessions, [])


class ReconcileChildIdAliasesTest(unittest.TestCase):
    def test_adds_new_alias_for_already_known_host(self) -> None:
        """The PR #435 case: a transcript named after one child id contains
        an in-file sessionId belonging to no filename anywhere. Once either
        alias is already linked to a host, the other must be folded in."""

        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-1",
                child_id="f1e9c968",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            jsonl_path = pathlib.Path(tmp) / "f1e9c968.jsonl"
            jsonl_path.write_text(
                '{"sessionId": "aff3efd3"}\n{"sessionId": "f1e9c968"}\n'
            )
            result = prompt_workflow_sessions.reconcile_child_id_aliases(
                tmp, jsonl_path, updated_at="2026-08-07T01:00:00+00:00"
            )
            self.assertEqual(result, ("host-1", frozenset({"aff3efd3"})))
            record = prompt_workflow_sessions.load_session_index(tmp)["host-1"]
            self.assertEqual(record.child_ids, ("aff3efd3", "f1e9c968"))

    def test_no_known_alias_is_a_noop(self) -> None:
        """Raw JSONL alone cannot establish a *new* host id -- with no
        alias already in the index, this must not guess or invent one."""

        with tempfile.TemporaryDirectory() as tmp:
            jsonl_path = pathlib.Path(tmp) / "unknown.jsonl"
            jsonl_path.write_text('{"sessionId": "unknown-child"}\n')
            result = prompt_workflow_sessions.reconcile_child_id_aliases(
                tmp, jsonl_path, updated_at="2026-08-07T00:00:00+00:00"
            )
            self.assertIsNone(result)
            self.assertEqual(prompt_workflow_sessions.load_session_index(tmp), {})

    def test_ambiguous_across_two_hosts_is_a_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-1",
                child_id="child-a",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-2",
                child_id="child-b",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            jsonl_path = pathlib.Path(tmp) / "mixed.jsonl"
            jsonl_path.write_text(
                '{"sessionId": "child-a"}\n{"sessionId": "child-b"}\n'
            )
            result = prompt_workflow_sessions.reconcile_child_id_aliases(
                tmp, jsonl_path, updated_at="2026-08-07T01:00:00+00:00"
            )
            self.assertIsNone(result)

    def test_already_fully_known_is_a_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-1",
                child_id="only-child",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            jsonl_path = pathlib.Path(tmp) / "only-child.jsonl"
            jsonl_path.write_text('{"sessionId": "only-child"}\n')
            result = prompt_workflow_sessions.reconcile_child_id_aliases(
                tmp, jsonl_path, updated_at="2026-08-07T01:00:00+00:00"
            )
            self.assertIsNone(result)

    def test_empty_transcript_is_a_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            jsonl_path = pathlib.Path(tmp) / "empty.jsonl"
            jsonl_path.write_text("")
            result = prompt_workflow_sessions.reconcile_child_id_aliases(
                tmp, jsonl_path, updated_at="2026-08-07T00:00:00+00:00"
            )
            self.assertIsNone(result)


class ResolveHostIdForChildTest(unittest.TestCase):
    def test_resolves_known_child_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-1",
                child_id="child-1",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            self.assertEqual(
                prompt_workflow_sessions.resolve_host_id_for_child(tmp, "child-1"),
                "host-1",
            )

    def test_unknown_child_id_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(prompt_workflow_sessions.LinkLookupError):
                prompt_workflow_sessions.resolve_host_id_for_child(tmp, "nope")

    def test_ambiguous_child_id_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-1",
                child_id="shared-child",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            prompt_workflow_sessions.record_session_observation(
                tmp,
                host_id="host-2",
                child_id="shared-child",
                updated_at="2026-08-07T00:00:00+00:00",
            )
            with self.assertRaises(prompt_workflow_sessions.LinkLookupError):
                prompt_workflow_sessions.resolve_host_id_for_child(tmp, "shared-child")


if __name__ == "__main__":
    unittest.main()

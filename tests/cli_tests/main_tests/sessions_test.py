import argparse
import json
import os
import pathlib
import plistlib
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile

from lrh import prompt_workflow_sessions, sessions_workflow
from tests import testing_support


class SessionsCliTest(unittest.TestCase):
    def _repo_root(self) -> pathlib.Path:
        return pathlib.Path(__file__).resolve().parents[3]

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "sessions", *args],
            check=False,
            capture_output=True,
            text=True,
            cwd=self._repo_root(),
        )

    def test_sessions_no_subcommand_errors(self) -> None:
        completed = self._run()
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("requires a subcommand", completed.stderr)

    def test_sync_mirrors_transcript_and_reports_no_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            project_dir = claude_projects_root / "-fake-proj"
            project_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')
            archive_root = pathlib.Path(tmp) / "archive"
            project_root = pathlib.Path(tmp) / "proj"

            completed = self._run(
                "sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--archive-root",
                str(archive_root),
                "--project-root",
                str(project_root),
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("1 transcript(s) mirrored", completed.stdout)
            self.assertTrue(
                (archive_root / "raw" / "-fake-proj" / "child-1.jsonl").exists()
            )

    def test_sync_archive_root_unresolvable_home_reports_clean_error(self) -> None:
        # A named-user tilde that cannot be resolved for --archive-root makes
        # prompt_workflow_sessions.resolve_archive_root() raise
        # ArchiveRootResolutionError; the CLI must report this as its
        # documented concise nonzero error, not an unhandled traceback.
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            claude_projects_root.mkdir()

            completed = self._run(
                "sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--archive-root",
                "~this-user-definitely-does-not-exist-xyz123/archive",
            )
            self.assertEqual(completed.returncode, 1)
            self.assertIn("could not resolve archive root", completed.stderr)

    def test_sync_dry_run_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            project_dir = claude_projects_root / "-fake-proj"
            project_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')
            archive_root = pathlib.Path(tmp) / "archive"

            completed = self._run(
                "sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--archive-root",
                str(archive_root),
                "--dry-run",
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("dry-run:", completed.stdout)
            self.assertFalse(archive_root.exists())

    def test_sync_dry_run_reports_nested_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            live_project_dir = claude_projects_root / "-live-proj"
            stale_project_dir = claude_projects_root / "-stale-proj"
            nested_dir = stale_project_dir / "child-1" / "tool-results"
            live_project_dir.mkdir(parents=True)
            nested_dir.mkdir(parents=True)
            (live_project_dir / "child-1.jsonl").write_text(
                '{"sessionId": "child-1"}\n'
            )
            (nested_dir / "result.txt").write_text("result\n")
            archive_root = pathlib.Path(tmp) / "archive"

            completed = self._run(
                "sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--archive-root",
                str(archive_root),
                "--dry-run",
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn(
                str(
                    archive_root
                    / "raw"
                    / "-live-proj"
                    / "child-1"
                    / "tool-results"
                    / "result.txt"
                ),
                completed.stdout,
            )
            self.assertFalse(archive_root.exists())

    def test_closeout_sync_wraps_sync_with_human_visible_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            project_dir = claude_projects_root / "-fake-proj"
            project_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')
            archive_root = pathlib.Path(tmp) / "archive"

            completed = self._run(
                "closeout-sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--archive-root",
                str(archive_root),
                "--dry-run",
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("closeout session archive sync", completed.stdout)
            self.assertIn("dry-run:", completed.stdout)
            self.assertIn("closeout-sync complete", completed.stdout)
            self.assertFalse(archive_root.exists())

    def test_schedule_renders_weekly_launchd_plist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            project_root.mkdir()
            completed = self._run(
                "schedule",
                "--project-root",
                str(project_root),
                "--archive-root",
                "/tmp/lrh-archive",
                "--lrh-command",
                "/usr/local/bin/lrh",
                "--label",
                "org.example.lrh.sessions",
                "--weekday",
                "2",
                "--hour",
                "3",
                "--minute",
                "4",
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            plist = plistlib.loads(completed.stdout.encode("utf-8"))
            self.assertEqual(plist["Label"], "org.example.lrh.sessions")
            self.assertEqual(
                plist["ProgramArguments"][:2],
                ["/bin/sh", "-lc"],
            )
            command = plist["ProgramArguments"][2]
            self.assertIn("/usr/local/bin/lrh sessions sync", command)
            self.assertIn("--project-root", command)
            self.assertIn(str(project_root.resolve()), command)
            self.assertIn("--archive-root /tmp/lrh-archive", command)
            self.assertEqual(
                plist["StartCalendarInterval"],
                {"Weekday": 2, "Hour": 3, "Minute": 4},
            )

    def test_schedule_writes_plist_to_output_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            project_root.mkdir()
            output = pathlib.Path(tmp) / "LaunchAgents" / "org.example.plist"

            completed = self._run(
                "schedule",
                "--project-root",
                str(project_root),
                "--output",
                str(output),
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn(f"wrote: {output}", completed.stdout)
            plist = plistlib.loads(output.read_bytes())
            self.assertIn("Label", plist)
            self.assertEqual(plist["WorkingDirectory"], str(project_root.resolve()))

    def test_sync_harvests_export_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            claude_projects_root.mkdir()
            exports_dir = pathlib.Path(tmp) / "exports"
            exports_dir.mkdir()
            zip_path = exports_dir / "session-export-1.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr(
                    "metadata.json",
                    json.dumps(
                        {
                            "sessionId": "local_host-1",
                            "cliSessionId": "child-1",
                            "branch": "feat/x",
                            "title": "T",
                            "prs": [{"url": "https://example.com/pull/1"}],
                        }
                    ),
                )
            archive_root = pathlib.Path(tmp) / "archive"
            project_root = pathlib.Path(tmp) / "proj"

            completed = self._run(
                "sync",
                "--claude-projects-root",
                str(claude_projects_root),
                "--exports-dir",
                str(exports_dir),
                "--archive-root",
                str(archive_root),
                "--project-root",
                str(project_root),
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("1 export(s) harvested", completed.stdout)
            index_path = project_root / "project" / "sessions" / "index.jsonl"
            self.assertIn("host-1", index_path.read_text())

    def _write_export_zip(
        self,
        directory: pathlib.Path,
        name: str = "session-export-1.zip",
        *,
        title: str | None = None,
        modified: float | None = None,
    ) -> pathlib.Path:
        directory.mkdir(parents=True, exist_ok=True)
        metadata = {"sessionId": "local_host-1", "cliSessionId": "c-1"}
        if title is not None:
            metadata["title"] = title
        zip_path = directory / name
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("metadata.json", json.dumps(metadata))
        if modified is not None:
            os.utime(zip_path, (modified, modified))
        return zip_path

    def _harvest(self, root: pathlib.Path, zip_path: pathlib.Path) -> None:
        prompt_workflow_sessions.sync_export(
            root,
            root / "archive",
            zip_path,
            updated_at="2026-02-01T00:00:00+00:00",
        )

    def _title(self, root: pathlib.Path) -> str | None:
        return prompt_workflow_sessions.load_session_index(root)["host-1"].title

    def _sync_with_default_exports(
        self, tmp: str, *extra: str
    ) -> tuple[subprocess.CompletedProcess, pathlib.Path]:
        root = pathlib.Path(tmp)
        (root / "claude-projects").mkdir()
        project_root = root / "proj"
        project_root.mkdir()
        self._write_export_zip(root / "archive" / "incoming" / "proj")
        completed = self._run(
            "sync",
            "--claude-projects-root",
            str(root / "claude-projects"),
            "--archive-root",
            str(root / "archive"),
            "--project-root",
            str(project_root),
            *extra,
        )
        return completed, project_root / "project" / "sessions" / "index.jsonl"

    def test_sync_harvests_from_default_exports_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            completed, index_path = self._sync_with_default_exports(tmp)

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("1 export(s) harvested", completed.stdout)
            self.assertIn("host-1", index_path.read_text())

    def test_sync_empty_exports_dir_skips_harvest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            completed, index_path = self._sync_with_default_exports(
                tmp, "--exports-dir", ""
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("0 export(s) harvested", completed.stdout)
            self.assertFalse(index_path.exists())

    def test_schedule_keeps_empty_exports_dir(self) -> None:
        plist = sessions_workflow.build_launchd_plist(project_root=".", exports_dir="")

        self.assertIn("--exports-dir '' ", plist["ProgramArguments"][-1] + " ")

    def _schedule_command(self, env: dict[str, str], **kwargs: object) -> str:
        with unittest.mock.patch.dict(os.environ, env, clear=False):
            plist = sessions_workflow.build_launchd_plist(project_root=".", **kwargs)
        return plist["ProgramArguments"][-1]

    def test_schedule_carries_archive_root_from_the_environment(self) -> None:
        command = self._schedule_command(
            {prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR: "/tmp/env-archive"}
        )

        self.assertIn("--archive-root /tmp/env-archive", command)

    def test_schedule_flag_wins_over_the_environment(self) -> None:
        command = self._schedule_command(
            {prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR: "/tmp/env-archive"},
            archive_root="/tmp/flag-archive",
        )

        self.assertIn("--archive-root /tmp/flag-archive", command)
        self.assertNotIn("env-archive", command)

    def test_schedule_without_a_root_passes_no_archive_root(self) -> None:
        with unittest.mock.patch.dict(os.environ):
            os.environ.pop(prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR, None)
            command = self._schedule_command({})
        self.assertNotIn("--archive-root", command)

        for empty in ("", None):
            with self.subTest(archive_root=empty):
                command = self._schedule_command(
                    {prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR: ""},
                    archive_root=empty,
                )
                self.assertNotIn("--archive-root", command)

    def test_schedule_makes_relative_roots_absolute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            here = pathlib.Path(tmp).resolve()
            with unittest.mock.patch("os.getcwd", return_value=str(here)):
                from_env = self._schedule_command(
                    {prompt_workflow_sessions.ARCHIVE_ROOT_ENV_VAR: "rel/env"}
                )
                from_flag = self._schedule_command({}, archive_root="rel/flag")

        self.assertIn(f"--archive-root {here / 'rel' / 'env'}", from_env)
        self.assertIn(f"--archive-root {here / 'rel' / 'flag'}", from_flag)

    def test_schedule_keeps_dot_dot_after_a_symlink_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            here = pathlib.Path(tmp).resolve()
            with unittest.mock.patch("os.getcwd", return_value=str(here)):
                relative = self._schedule_command({}, archive_root="link/../archive")
                absolute = self._schedule_command(
                    {}, archive_root="/storage/link/../archive"
                )

        self.assertIn(f"--archive-root {here}/link/../archive", relative)
        self.assertIn("--archive-root /storage/link/../archive", absolute)

    def test_schedule_reports_an_unresolvable_home_cleanly(self) -> None:
        with self.assertRaises(prompt_workflow_sessions.ArchiveRootResolutionError):
            self._schedule_command({}, archive_root="~no-such-user-lrh-test/archive")

        completed = self._run(
            "schedule", "--archive-root", "~no-such-user-lrh-test/archive"
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("error:", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_default_exports_dir_is_shared_by_worktrees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            main = pathlib.Path(tmp) / "myrepo"
            linked = pathlib.Path(tmp) / "linked-worktree"
            main.mkdir()
            identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
            # An inherited GIT_DIR would send these commands to a real repo.
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            for command in (
                ["init", "-q"],
                [*identity, "commit", "-q", "--allow-empty", "-m", "init"],
                ["worktree", "add", "-q", str(linked)],
            ):
                subprocess.run(
                    ["git", "-C", str(main), *command],
                    check=True,
                    capture_output=True,
                    env=env,
                )
            archive_root = pathlib.Path(tmp) / "archive"

            for project_root in (main, linked):
                self.assertEqual(
                    prompt_workflow_sessions.default_exports_dir(
                        archive_root, project_root
                    ),
                    archive_root / "incoming" / "myrepo",
                )

    def test_default_exports_dir_looks_past_layout_directory_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name in ("alpha", "beta"):
                subprocess.run(
                    ["git", "init", "-q", "--bare", str(root / name / ".bare")],
                    check=True,
                    capture_output=True,
                    env={
                        k: v for k, v in os.environ.items() if not k.startswith("GIT_")
                    },
                )
                (root / name / ".git").write_text("gitdir: ./.bare\n")

            with unittest.mock.patch.dict(os.environ, {"GIT_DIR": str(root)}):
                for name in ("alpha", "beta"):
                    self.assertEqual(
                        prompt_workflow_sessions.default_exports_dir(root, root / name),
                        root / "incoming" / name,
                    )

    def test_rereading_a_zip_does_not_undo_a_newer_title(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            zip_path = self._write_export_zip(root / "exports", title="from zip")
            self._harvest(root, zip_path)
            prompt_workflow_sessions.record_session_observation(
                root,
                host_id="host-1",
                title="newer",
                updated_at="2026-03-01T00:00:00+00:00",
            )
            index_path = root / "project" / "sessions" / "index.jsonl"
            before = index_path.read_text()

            self._harvest(root, zip_path)

            self.assertEqual(index_path.read_text(), before)

    def test_newest_of_several_zips_wins_in_either_order(self) -> None:
        for order in ((1, 2), (2, 1)):
            with self.subTest(order=order), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                zips = {
                    number: self._write_export_zip(
                        root / "exports",
                        f"session-export-{number}.zip",
                        title=title,
                        modified=number * 1000.0,
                    )
                    for number, title in ((1, "old"), (2, "new"))
                }
                for _ in range(2):
                    for number in order:
                        self._harvest(root, zips[number])

                self.assertEqual(self._title(root), "new")

    def test_newer_zip_reapplies_after_its_index_change_is_discarded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            prompt_workflow_sessions.record_session_observation(
                root,
                host_id="host-1",
                title="old",
                updated_at="1970-01-01T00:00:00+00:00",
            )
            index_path = root / "project" / "sessions" / "index.jsonl"
            committed = index_path.read_text()
            zip_path = self._write_export_zip(root / "exports", title="new")
            self._harvest(root, zip_path)

            index_path.write_text(committed)
            self._harvest(root, zip_path)

            self.assertEqual(self._title(root), "new")

    def test_older_zip_cannot_replace_a_title_a_newer_zip_confirmed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            prompt_workflow_sessions.record_session_observation(
                root,
                host_id="host-1",
                child_id="c-1",
                title="new",
                updated_at="1970-01-01T00:00:00+00:00",
            )
            older = self._write_export_zip(
                root / "exports", "session-export-1.zip", title="old", modified=1000.0
            )
            newer = self._write_export_zip(
                root / "exports", "session-export-2.zip", title="new", modified=2000.0
            )

            self._harvest(root, newer)
            self._harvest(root, older)

            self.assertEqual(self._title(root), "new")

    def test_harvest_accepts_an_index_row_without_updated_at(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            index_path = root / "project" / "sessions" / "index.jsonl"
            index_path.parent.mkdir(parents=True)
            index_path.write_text('{"host_id": "host-1"}\n')

            self._harvest(root, self._write_export_zip(root / "exports", title="t"))

            self.assertEqual(self._title(root), "t")

    def test_sync_mirrors_nested_file_without_alias_reconciliation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"
            project_dir = claude_projects_root / "-fake-proj"
            nested_dir = project_dir / "child-1" / "subagents"
            nested_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')
            (nested_dir / "sub.jsonl").write_text('{"sessionId": "nested"}\n')
            archive_root = pathlib.Path(tmp) / "archive"
            project_root = pathlib.Path(tmp) / "proj"
            args = argparse.Namespace(
                claude_projects_root=str(claude_projects_root),
                exports_dir=None,
                archive_root=str(archive_root),
                project_root=str(project_root),
                dry_run=False,
            )

            with unittest.mock.patch(
                "lrh.prompt_workflow_sessions.reconcile_child_id_aliases",
                return_value=None,
            ) as reconcile:
                with testing_support.suppress_output(suppress_stderr=False):
                    exit_code = sessions_workflow._run_sync(args)

            self.assertEqual(exit_code, 0)
            self.assertTrue(
                (
                    archive_root
                    / "raw"
                    / "-fake-proj"
                    / "child-1"
                    / "subagents"
                    / "sub.jsonl"
                ).exists()
            )
            reconcile.assert_called_once_with(
                str(project_root),
                project_dir / "child-1.jsonl",
                updated_at=unittest.mock.ANY,
            )

    def test_discover_lists_transcripts_as_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            claude_projects_root = pathlib.Path(tmp) / "claude-projects"

            # Compute the real slug so the fixture directory matches what
            # discover will actually look for.
            slug_completed = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import sys; sys.path.insert(0, 'src'); "
                        "from lrh import prompt_workflow_sessions as pws; "
                        f"print(pws.project_slug_for_path(r'{project_root}'))"
                    ),
                ],
                check=True,
                capture_output=True,
                text=True,
                cwd=self._repo_root(),
            )
            slug = slug_completed.stdout.strip()
            project_dir = claude_projects_root / slug
            project_dir.mkdir(parents=True)
            (project_dir / "child-1.jsonl").write_text('{"sessionId": "child-1"}\n')

            completed = self._run(
                "discover",
                "--claude-projects-root",
                str(claude_projects_root),
                "--project-root",
                str(project_root),
                "--format",
                "json",
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            data = json.loads(completed.stdout)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["child_id"], "child-1")
            self.assertIsNone(data[0]["host_id"])

    def test_link_promotes_child_id_to_session_transcript(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            record_path = project_root / "project" / "executions" / "AD_HOC" / "r.md"
            record_path.parent.mkdir(parents=True)
            record_path.write_text(
                "---\n"
                "execution_id: R\n"
                "prompt_id: PROMPT(AD_HOC:R)[2026-01-01T00:00:00+00:00]\n"
                "work_item: AD_HOC\n"
                "status: landed\n"
                "rerun_of:\n"
                "pr:\n"
                "commit:\n"
                "created_at: 2026-01-01T00:00:00+00:00\n"
                "session_transcript: pending\n"
                "---\n\n# Summary\ntest\n",
                encoding="utf-8",
            )

            index_completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lrh.cli.main",
                    "prompt",
                    "record-session-alias",
                    "--host-id",
                    "host-1",
                    "--child-id",
                    "child-1",
                    "--project-root",
                    str(project_root),
                ],
                check=True,
                capture_output=True,
                text=True,
                cwd=self._repo_root(),
            )
            self.assertEqual(index_completed.returncode, 0, msg=index_completed.stderr)

            completed = self._run(
                "link",
                "--execution-id",
                "R",
                "--child-id",
                "child-1",
                "--project-root",
                str(project_root),
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn(
                "session_transcript: claude-app:host-1",
                record_path.read_text(encoding="utf-8"),
            )

    def test_link_unknown_child_id_fails_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            completed = self._run(
                "link",
                "--execution-id",
                "R",
                "--child-id",
                "nonexistent",
                "--project-root",
                str(project_root),
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("no session in the index", completed.stderr)

    def test_report_json_is_metadata_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            archive_root = pathlib.Path(tmp) / "archive"
            record_path = project_root / "project" / "executions" / "WI-TEST" / "r.md"
            record_path.parent.mkdir(parents=True)
            record_path.write_text(
                "---\n"
                "execution_id: R\n"
                "prompt_id: PROMPT(WI-TEST:R)[2026-01-01T00:00:00+00:00]\n"
                "work_item: WI-TEST\n"
                "status: landed\n"
                "rerun_of:\n"
                "pr: https://github.com/x/y/pull/1\n"
                "commit: abc123\n"
                "created_at: 2026-01-01T00:00:00+00:00\n"
                "session_transcript: claude-app:host-1\n"
                "---\n\n# Summary\ntest\n",
                encoding="utf-8",
            )
            index_completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lrh.cli.main",
                    "prompt",
                    "record-session-alias",
                    "--host-id",
                    "host-1",
                    "--child-id",
                    "child-1",
                    "--project-root",
                    str(project_root),
                ],
                check=True,
                capture_output=True,
                text=True,
                cwd=self._repo_root(),
            )
            self.assertEqual(index_completed.returncode, 0, msg=index_completed.stderr)
            archived = archive_root / "raw" / "slug" / "child-1.jsonl"
            archived.parent.mkdir(parents=True)
            archived.write_text("RAW TRANSCRIPT SECRET\n", encoding="utf-8")

            completed = self._run(
                "report",
                "--project-root",
                str(project_root),
                "--archive-root",
                str(archive_root),
                "--format",
                "json",
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertNotIn("RAW TRANSCRIPT SECRET", completed.stdout)
            data = json.loads(completed.stdout)
            self.assertEqual(data["archived"], 1)
            self.assertEqual(data["dangling"], [])
            self.assertEqual(data["unarchived"], [])

    def test_report_text_lists_unarchived_without_body_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            archive_root = pathlib.Path(tmp) / "archive"
            record_path = project_root / "project" / "executions" / "WI-TEST" / "r.md"
            record_path.parent.mkdir(parents=True)
            record_path.write_text(
                "---\n"
                "execution_id: R\n"
                "prompt_id: PROMPT(WI-TEST:R)[2026-01-01T00:00:00+00:00]\n"
                "work_item: WI-TEST\n"
                "status: landed\n"
                "rerun_of:\n"
                "pr: https://github.com/x/y/pull/1\n"
                "commit: abc123\n"
                "created_at: 2026-01-01T00:00:00+00:00\n"
                "session_transcript: claude-app:host-1\n"
                "---\n\n# Summary\ntest\n",
                encoding="utf-8",
            )
            index_completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lrh.cli.main",
                    "prompt",
                    "record-session-alias",
                    "--host-id",
                    "host-1",
                    "--child-id",
                    "child-1",
                    "--project-root",
                    str(project_root),
                ],
                check=True,
                capture_output=True,
                text=True,
                cwd=self._repo_root(),
            )
            self.assertEqual(index_completed.returncode, 0, msg=index_completed.stderr)

            completed = self._run(
                "report",
                "--project-root",
                str(project_root),
                "--archive-root",
                str(archive_root),
            )

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertIn("session archive report", completed.stdout)
            self.assertIn("unarchived: 1", completed.stdout)
            self.assertIn("R [landed]", completed.stdout)

    def test_report_rejects_invalid_since_created_at(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_root = pathlib.Path(tmp) / "proj"
            completed = self._run(
                "report",
                "--project-root",
                str(project_root),
                "--since-created-at",
                "not-a-timestamp",
            )

            self.assertEqual(completed.returncode, 1)
            self.assertIn("since_created_at must be an ISO timestamp", completed.stderr)

    def test_deeplink_prints_the_claude_link_on_stdout(self) -> None:
        host_id = "a6e3e7d1-6dca-4a75-999f-73b646ceb1fa"
        completed = self._run("deeplink", f"claude-app:{host_id}")

        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        self.assertEqual(
            completed.stdout, f"claude://claude.ai/epitaxy/local_{host_id}\n"
        )
        self.assertEqual(completed.stderr, "")

    def test_deeplink_prints_the_codex_link_on_stdout(self) -> None:
        thread_id = "01a032cd-cef2-73c0-9714-b61b36ae4513"
        completed = self._run("deeplink", f"codex-app:{thread_id}")

        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        self.assertEqual(completed.stdout, f"codex://threads/{thread_id}\n")
        self.assertEqual(completed.stderr, "")

    def test_deeplink_without_a_known_link_exits_1_with_a_message_on_stderr(
        self,
    ) -> None:
        for pointer in (
            "pending",
            "none",
            "antigravity-app:a6e3e7d1-6dca-4a75-999f-73b646ceb1fa",
            "claude-app:not-a-uuid",
        ):
            with self.subTest(pointer=pointer):
                completed = self._run("deeplink", pointer)

                self.assertEqual(completed.returncode, 1)
                self.assertEqual(completed.stdout, "")
                self.assertIn("no deep link is known", completed.stderr)

    def test_deeplink_requires_a_pointer_argument(self) -> None:
        completed = self._run("deeplink")

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stdout, "")


if __name__ == "__main__":
    unittest.main()

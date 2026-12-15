"""CLI tests for the `check-id` subcommands."""

import contextlib
import io
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

from lrh import planning_id_check
from lrh.cli import main as cli_main


class CheckIdCliTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name)
        work_item = self.root / "project" / "work_items" / "proposed" / "WI-SAMPLE.md"
        work_item.parent.mkdir(parents=True)
        work_item.write_text("content\n", encoding="utf-8")

    def _run(self, *argv: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["lrh", *argv]),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit) as raised,
        ):
            cli_main.main()
        return raised.exception.code, stdout.getvalue(), stderr.getvalue()

    def _check(self, group: str, artifact_id: str) -> tuple[int, str, str]:
        return self._run(
            group,
            "check-id",
            artifact_id,
            "--project-root",
            str(self.root),
            "--no-remote",
        )

    def test_taken_id_exits_one(self) -> None:
        code, stdout, _ = self._check("work-items", "WI-SAMPLE")
        self.assertEqual(code, 1)
        self.assertIn("TAKEN", stdout)
        self.assertIn("project/work_items/proposed/WI-SAMPLE.md", stdout)

    def test_free_id_exits_zero_for_every_group(self) -> None:
        for group, artifact_id in (
            ("work-items", "WI-NEW"),
            ("workstreams", "WS-NEW"),
            ("proposals", "new-idea"),
        ):
            with self.subTest(group=group):
                code, stdout, _ = self._check(group, artifact_id)
                self.assertEqual(code, 0)
                self.assertIn("FREE", stdout)

    def test_no_remote_flag_controls_the_remote_search(self) -> None:
        free = planning_id_check.IdCheckResult(
            kind=planning_id_check.WORK_ITEM,
            artifact_id="WI-NEW",
            matches=[],
            searched_remote=True,
        )
        for extra, include_remote in (((), True), (("--no-remote",), False)):
            with (
                self.subTest(extra=extra),
                mock.patch.object(
                    planning_id_check, "check_id", return_value=free
                ) as check,
            ):
                self._run("work-items", "check-id", "WI-NEW", *extra)
                self.assertEqual(
                    check.call_args.kwargs, {"include_remote": include_remote}
                )

    def test_invalid_id_exits_two(self) -> None:
        code, _, stderr = self._check("workstreams", "not-a-workstream")
        self.assertEqual(code, 2)
        self.assertIn("invalid workstream id", stderr)

    def test_incomplete_check_exits_three(self) -> None:
        with mock.patch.object(
            planning_id_check,
            "check_id",
            side_effect=planning_id_check.IdCheckError("gh pr list failed"),
        ):
            code, stdout, stderr = self._check("work-items", "WI-NEW")
        self.assertEqual(code, 3)
        self.assertNotIn("FREE", stdout)
        self.assertIn("gh pr list failed", stderr)


if __name__ == "__main__":
    unittest.main()

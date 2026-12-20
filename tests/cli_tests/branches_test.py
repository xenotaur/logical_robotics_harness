import contextlib
import io
import json
import pathlib
import tempfile
import unittest
import unittest.mock

from lrh import branch_hygiene
from lrh.cli import branches as branches_cli
from lrh.cli import main as cli_main


class LrhBranchesCliTest(unittest.TestCase):
    def test_lrh_branches_help(self) -> None:
        stdout = io.StringIO()
        with unittest.mock.patch("sys.argv", ["lrh", "branches", "--help"]):
            with contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main.main()
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("survey", stdout.getvalue())

    def test_lrh_branches_survey_help_documents_report_only_contract(self) -> None:
        stdout = io.StringIO()
        with unittest.mock.patch("sys.argv", ["lrh", "branches", "survey", "--help"]):
            with contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main.main()
        self.assertEqual(ctx.exception.code, 0)
        output = " ".join(stdout.getvalue().split())
        self.assertIn("never executes them itself", output)
        self.assertIn("--write-delete-commands", output)
        self.assertIn("--format", output)

    def test_json_format_keeps_stdout_parseable_when_writing_delete_commands(
        self,
    ) -> None:
        # The write-confirmation message must not be appended after the
        # JSON document on stdout -- a consumer parsing --format json
        # output would otherwise fail on the trailing non-JSON line.
        info = branch_hygiene.BranchInfo(
            name="stale",
            branch_class=branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            reason="ancestor",
            has_upstream=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            out_path = pathlib.Path(tmp) / "delete.sh"
            with unittest.mock.patch(
                "lrh.branch_hygiene.survey_local_branches", return_value=[info]
            ):
                stdout = io.StringIO()
                stderr = io.StringIO()
                with (
                    contextlib.redirect_stdout(stdout),
                    contextlib.redirect_stderr(stderr),
                ):
                    exit_code = branches_cli.run_branches_cli(
                        [
                            "survey",
                            "--format",
                            "json",
                            "--write-delete-commands",
                            str(out_path),
                        ],
                        prog="lrh branches",
                    )
            self.assertEqual(exit_code, 0)
            parsed = json.loads(stdout.getvalue())
            self.assertEqual(parsed[0]["name"], "stale")
            self.assertIn("Wrote reviewable delete commands", stderr.getvalue())
            self.assertTrue(out_path.exists())

    def test_survey_error_goes_to_stderr_and_leaves_stdout_clean(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with unittest.mock.patch(
            "lrh.branch_hygiene.survey_local_branches",
            side_effect=branch_hygiene.BranchHygieneError("boom: no origin/HEAD"),
        ):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = branches_cli.run_branches_cli(
                    ["survey", "--format", "json"], prog="lrh branches"
                )
        self.assertEqual(exit_code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("boom: no origin/HEAD", stderr.getvalue())

    def test_lrh_branches_survey_requires_subcommand(self) -> None:
        stderr = io.StringIO()
        with unittest.mock.patch("sys.argv", ["lrh", "branches"]):
            with contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main.main()
        self.assertNotEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()

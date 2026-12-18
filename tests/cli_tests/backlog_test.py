import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


class BacklogCliTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = pathlib.Path(tmp.name) / "project"
        entry = self.project / "backlog" / "open" / "memory-idea.md"
        entry.parent.mkdir(parents=True)
        entry.write_text(
            "---\n"
            "id: memory-idea\n"
            'title: "lrh memory command"\n'
            "status: open\n"
            "noted: 2026-12-01\n"
            "priority: P2\n"
            "---\n\nWell-formed writes.\n",
            encoding="utf-8",
        )
        legacy = self.project / "design" / "backlog.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("# Backlog\n\n## Well-formed idea\n", encoding="utf-8")

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "backlog", *args],
            check=False,
            capture_output=True,
            text=True,
            cwd=pathlib.Path(__file__).resolve().parents[2],
        )

    def test_no_subcommand_errors(self) -> None:
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertIn("requires a subcommand", completed.stderr)

    def test_help(self) -> None:
        for sub in ("list", "search"):
            completed = self._run(sub, "--help")
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn(f"lrh backlog {sub}", completed.stdout)

    def test_listed_in_top_level_help(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertIn("backlog", completed.stdout)

    def test_list(self) -> None:
        completed = self._run(
            "list", "--project-dir", str(self.project), "--format", "json"
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            [e["id"] for e in json.loads(completed.stdout)], ["memory-idea"]
        )

    def test_search(self) -> None:
        completed = self._run(
            "search", "well-formed", "--project-dir", str(self.project)
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("matches: 2", completed.stdout)
        self.assertIn("[legacy]", completed.stdout)

    def test_search_no_match_exits_1(self) -> None:
        completed = self._run("search", "zzz", "--project-dir", str(self.project))
        self.assertEqual(completed.returncode, 1)


if __name__ == "__main__":
    unittest.main()

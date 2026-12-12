import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest


class StewardCliTest(unittest.TestCase):
    """`lrh steward` run as a subprocess against a temporary archive root."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _lrh(self, *args: str) -> subprocess.CompletedProcess:
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        env = os.environ.copy()
        src = str(repo_root / "src")
        env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "steward", *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def _json(self, *args: str) -> dict:
        result = self._lrh(*args, "--archive-root", str(self.root), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_full_run_lifecycle(self) -> None:
        init = self._json("init")
        self.assertIn("inbox.md", init["created"])
        self.assertEqual(self._json("init")["created"], [])

        first = self._json(
            "start", "--scope", "repository:o/r", "--steward-session", "s1"
        )
        self.assertEqual(first["state"], "active")

        overlap = self._lrh(
            "start",
            "--scope",
            "repository:o/r",
            "--steward-session",
            "s2",
            "--archive-root",
            str(self.root),
        )
        self.assertEqual(overlap.returncode, 1)
        self.assertIn("--allow-overlap", overlap.stderr)

        second = self._json(
            "start", "--scope", "session:abc", "--steward-session", "s2"
        )
        status = self._json("status", "--session", "abc", "--repository", "o/r")
        self.assertEqual(status["counts"]["active"], 2)
        self.assertEqual(status["resolution"]["owner"], second["run_id"])
        self.assertEqual(status["resolution"]["delegating"], [first["run_id"]])

        renewed = self._json("renew", first["run_id"])
        self.assertEqual(renewed["run_id"], first["run_id"])

        added = self._json(
            "inbox",
            "add",
            "--run",
            first["run_id"],
            "--destination",
            "lrh-wi",
            "--summary",
            "item",
            "--source",
            "test",
        )
        self.assertEqual(added["inbox_id"], "INBOX-001")

        appended = self._json(
            "log", "append", "--run", first["run_id"], "--session", "closed one"
        )
        self.assertIn(first["run_id"], appended["row"])

        handoff = self.root / "handoff.md"
        handoff.write_text("### In flight\n\nNothing.\n", encoding="utf-8")
        closed = self._json(
            "handover",
            first["run_id"],
            "--handoff-file",
            str(handoff),
            "--successor",
            second["run_id"],
        )
        self.assertEqual(closed["state"], "closed")
        self.assertEqual(closed["successor"], second["run_id"])

        text = self._lrh("status", "--archive-root", str(self.root))
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("active 1, stale 0, closed 1", text.stdout)

    def test_missing_store_is_an_error(self) -> None:
        result = self._lrh(
            "status", "--archive-root", str(self.root), "--format", "json"
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("lrh steward init", result.stderr)

    def test_bad_scope_is_an_error(self) -> None:
        self._json("init")
        result = self._lrh(
            "start",
            "--scope",
            "planet:earth",
            "--steward-session",
            "s",
            "--archive-root",
            str(self.root),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown scope kind", result.stderr)

    def test_undecodable_inbox_is_a_clean_error(self) -> None:
        self._json("init")
        run = self._json("start", "--scope", "machine:m", "--steward-session", "s")
        inbox = self.root / "claude" / "triage" / "inbox.md"
        inbox.write_bytes(b"---\nnext_id: INBOX-001\n---\n\xff\xfe\n")
        result = self._lrh(
            "inbox",
            "add",
            "--run",
            run["run_id"],
            "--destination",
            "d",
            "--summary",
            "s",
            "--source",
            "x",
            "--archive-root",
            str(self.root),
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("error:"), result.stderr)

    def test_unwritable_archive_root_is_a_clean_error(self) -> None:
        blocker = self.root / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        result = self._lrh("init", "--archive-root", str(blocker / "sub"))
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stderr.startswith("error:"), result.stderr)

    def test_requires_subcommand(self) -> None:
        self.assertEqual(self._lrh().returncode, 2)
        self.assertEqual(self._lrh("inbox").returncode, 2)


if __name__ == "__main__":
    unittest.main()

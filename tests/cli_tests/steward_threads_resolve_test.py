import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "steward"


class StewardThreadsResolveCliTest(unittest.TestCase):
    """`lrh steward threads resolve` run as a subprocess."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _lrh(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        src = str(REPO_ROOT / "src")
        env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "lrh.cli.main",
                "steward",
                "threads",
                "resolve",
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def _fixture(self, name: str) -> str:
        return str(FIXTURES / name)

    def test_json_report(self) -> None:
        threads = self._fixture("threads_valid.yaml")
        facts = self._fixture("session_facts_valid.json")
        result = self._lrh(threads, facts, "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["threads"], report["facts"]), (threads, facts))
        self.assertTrue(report["valid"])
        self.assertEqual(report["counts"]["unsorted"], 2)
        self.assertEqual(len(report["sessions"]), 9)
        self.assertEqual(report["warnings"], [])

    def test_text_is_the_default(self) -> None:
        result = self._lrh(
            self._fixture("threads_ties.yaml"), self._fixture("session_facts_ties.json")
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Unsorted (tied: north, south)", result.stdout)
        self.assertIn("counts: pin 0,", result.stdout)

    def test_unsorted_is_not_an_error(self) -> None:
        facts = self.root / "facts.json"
        facts.write_text(
            json.dumps(
                {
                    "sessions": [
                        {
                            "session_id": "local_00000000-0000-4000-8000-000000000099",
                            "title": "Nothing matches",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        result = self._lrh(self._fixture("threads_valid.yaml"), str(facts))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Nothing matches: Unsorted", result.stdout)
        self.assertIn("warning [stale_pin]", result.stdout)

    def test_invalid_facts_exit_one(self) -> None:
        result = self._lrh(
            self._fixture("threads_valid.yaml"),
            self._fixture("session_facts_invalid.json"),
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertFalse(report["valid"])
        self.assertNotIn("sessions", report)
        threads_result, facts_result = report["inputs"]
        self.assertTrue(threads_result["valid"])
        self.assertFalse(facts_result["valid"])
        self.assertIn("duplicate_session", [e["code"] for e in facts_result["errors"]])

    def test_invalid_threads_exit_one(self) -> None:
        result = self._lrh(
            self._fixture("threads_invalid_parent_cycle.yaml"),
            self._fixture("session_facts_valid.json"),
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("[parent_cycle]", result.stdout)
        self.assertNotIn("(by ", result.stdout)

    def test_unreadable_or_unparsable_exit_two(self) -> None:
        missing = self._lrh(
            str(self.root / "absent.yaml"), self._fixture("session_facts_valid.json")
        )
        self.assertEqual(missing.returncode, 2)
        bad = self.root / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        result = self._lrh(self._fixture("threads_valid.yaml"), str(bad))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not valid JSON", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_usage_errors_exit_two(self) -> None:
        self.assertEqual(self._lrh(self._fixture("threads_valid.yaml")).returncode, 2)
        result = self._lrh(
            self._fixture("threads_valid.yaml"),
            self._fixture("session_facts_valid.json"),
            "--format",
            "yaml",
        )
        self.assertEqual(result.returncode, 2)

    def test_inputs_are_not_modified(self) -> None:
        threads = FIXTURES / "threads_valid.yaml"
        facts = FIXTURES / "session_facts_valid.json"
        before = (threads.read_bytes(), facts.read_bytes())
        self._lrh(str(threads), str(facts))
        self.assertEqual((threads.read_bytes(), facts.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()

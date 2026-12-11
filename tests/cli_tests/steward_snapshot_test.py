import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "steward"


class StewardValidateCliTest(unittest.TestCase):
    """`lrh steward snapshot|threads validate` run as a subprocess."""

    def _lrh(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        src = str(REPO_ROOT / "src")
        env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "steward", *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def _json(self, *args: str, code: int) -> dict:
        result = self._lrh(*args, "--format", "json")
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_valid_snapshot_exits_zero(self) -> None:
        path = str(FIXTURES / "snapshot_valid.json")
        data = self._json("snapshot", "validate", path, code=0)
        self.assertEqual(
            data, {"path": path, "valid": True, "errors": [], "warnings": []}
        )

    def test_invalid_snapshot_exits_one(self) -> None:
        path = str(FIXTURES / "snapshot_invalid_unknown_lock_pr.json")
        data = self._json("snapshot", "validate", path, code=1)
        self.assertFalse(data["valid"])
        self.assertEqual([e["code"] for e in data["errors"]], ["unknown_lock_pr"])
        self.assertEqual(set(data["errors"][0]), {"code", "location", "message"})

    def test_warnings_alone_exit_zero(self) -> None:
        path = str(FIXTURES / "snapshot_warning_missing_pr.json")
        data = self._json("snapshot", "validate", path, code=0)
        self.assertTrue(data["valid"])
        self.assertEqual([w["code"] for w in data["warnings"]], ["missing_pr"])

    def test_threads_valid_and_invalid(self) -> None:
        valid = self._json(
            "threads", "validate", str(FIXTURES / "threads_valid.yaml"), code=0
        )
        self.assertTrue(valid["valid"])
        invalid = self._json(
            "threads",
            "validate",
            str(FIXTURES / "threads_invalid_unknown_pin_thread.yaml"),
            code=1,
        )
        self.assertEqual([e["code"] for e in invalid["errors"]], ["unknown_pin_thread"])

    def test_text_output(self) -> None:
        result = self._lrh(
            "threads",
            "validate",
            str(FIXTURES / "threads_warning_deep_nesting.yaml"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("valid (0 error(s), 1 warning(s))", result.stdout)
        self.assertIn("warning [deep_nesting]", result.stdout)

    def test_unreadable_and_unparsable_files_exit_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_json = pathlib.Path(tmp) / "bad.json"
            bad_json.write_text("{", encoding="utf-8")
            bad_yaml = pathlib.Path(tmp) / "bad.yaml"
            bad_yaml.write_text("threads: [", encoding="utf-8")
            cases = (
                ("snapshot", str(bad_json)),
                ("threads", str(bad_yaml)),
                ("snapshot", str(pathlib.Path(tmp) / "absent.json")),
            )
            for kind, path in cases:
                with self.subTest(kind=kind, path=path):
                    result = self._lrh(kind, "validate", path, "--format", "json")
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("error:", result.stderr)

    def test_usage_errors_exit_two(self) -> None:
        for args in (("snapshot",), ("threads",), ("snapshot", "validate")):
            with self.subTest(args=args):
                self.assertEqual(self._lrh(*args).returncode, 2)


if __name__ == "__main__":
    unittest.main()

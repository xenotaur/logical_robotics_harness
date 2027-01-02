"""``scripts/test`` runs, or rejects, every argument it is given.

Each test runs the script under the system bash (3.2 on macOS) from a temporary
directory holding a few tiny test modules, so the real suite never runs.
"""

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SYSTEM_BASH = pathlib.Path("/bin/bash")

PASSING = """\
import unittest


class {name}(unittest.TestCase):
    def test_{method}(self):
        print("ran {method}")
"""
FAILING = PASSING + '        self.fail("expected failure")\n'


class ScriptsTestArgumentsTest(unittest.TestCase):
    def setUp(self) -> None:
        if not SYSTEM_BASH.exists():
            self.skipTest("no /bin/bash on this platform")
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = pathlib.Path(temp_dir.name).resolve()
        self._write("tests/a_test.py", PASSING, "Alpha", "alpha")
        self._write("tests/b_test.py", PASSING, "Beta", "beta")
        self._write("tests/broken.py", FAILING, "Broken", "broken")
        self._write("tests/sub/c_test.py", PASSING, "Gamma", "gamma")
        self._write("tests/other/d_test.py", PASSING, "Delta", "delta")

    def _write(self, path: str, template: str, name: str, method: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        (target.parent / "__init__.py").touch()
        target.write_text(template.format(name=name, method=method), encoding="utf-8")

    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, PYTHON=sys.executable)
        env.pop("LRH_LOG_REDIRECT", None)
        return subprocess.run(
            [str(SYSTEM_BASH), str(REPO_ROOT / "scripts" / "test"), *args],
            check=False,
            capture_output=True,
            text=True,
            cwd=self.root,
            env=env,
            timeout=60,
        )

    def _assert_ran(
        self, result: subprocess.CompletedProcess[str], *methods: str
    ) -> None:
        output = result.stdout + result.stderr
        ran = {
            line.removeprefix("ran ")
            for line in result.stdout.splitlines()
            if line.startswith("ran ")
        }
        self.assertEqual(ran, set(methods), output)
        self.assertEqual(result.returncode, 0, output)

    def _assert_rejected(
        self, result: subprocess.CompletedProcess[str], *named: str
    ) -> None:
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("scripts/test: error:", result.stderr)
        for text in named:
            self.assertIn(text, result.stderr)
        self.assertNotIn("Ran ", result.stderr)

    def test_no_arguments_discovers_the_tests_directory(self) -> None:
        self._assert_ran(self._run(), "alpha", "beta", "gamma", "delta")

    def test_one_directory(self) -> None:
        self._assert_ran(self._run("tests/sub"), "gamma")

    def test_one_file(self) -> None:
        self._assert_ran(self._run("./tests/a_test.py"), "alpha")

    def test_module_names(self) -> None:
        self._assert_ran(self._run("tests.a_test", "tests.b_test"), "alpha", "beta")

    def test_two_files_both_run(self) -> None:
        result = self._run("tests/a_test.py", "tests/b_test.py")

        self._assert_ran(result, "alpha", "beta")
        self.assertIn("Ran 2 tests", result.stderr)

    def test_file_and_module_name_both_run(self) -> None:
        self._assert_ran(self._run("tests/a_test.py", "tests.b_test"), "alpha", "beta")

    def test_failure_in_second_file_fails_the_script(self) -> None:
        result = self._run("tests/a_test.py", "tests/broken.py")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ran alpha", result.stdout)
        self.assertIn("expected failure", result.stderr)

    def test_missing_second_file_fails_the_script(self) -> None:
        result = self._run("tests/a_test.py", "tests/missing_test.py")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("missing_test", result.stderr)

    def test_log_mode_runs_every_file_and_reports_failure(self) -> None:
        result = self._run("--log", "tests/a_test.py", "tests/broken.py")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[FAIL]", result.stdout)
        (log,) = (self.root / "tmp" / "logs").glob("test_*.log")
        log_text = log.read_text(encoding="utf-8")
        self.assertIn("ran alpha", log_text)
        self.assertIn("ran broken", log_text)

    def test_filter_applies_after_files(self) -> None:
        result = self._run("tests/a_test.py", "tests/b_test.py", "-k", "beta")

        self._assert_ran(result, "beta")

    def test_filter_applies_to_a_directory_in_either_order(self) -> None:
        self._assert_ran(self._run("tests", "-k", "gamma"), "gamma")
        self._assert_ran(self._run("-k", "gamma", "tests"), "gamma")

    def test_filter_value_is_not_treated_as_a_path(self) -> None:
        # "tests" is a directory here, but as the value of -k it is a pattern.
        self._assert_ran(self._run("tests/a_test.py", "-k", "tests"), "alpha")

    def test_filter_in_a_flag_cluster_takes_a_value(self) -> None:
        self._assert_ran(self._run("tests/a_test.py", "-vk", "alpha"), "alpha")
        self._assert_ran(self._run("tests", "-vk", "gamma"), "gamma")
        self._assert_ran(self._run("-vk", "delta"), "delta")

    def test_filter_attached_to_its_flag(self) -> None:
        self._assert_ran(self._run("-kbeta", "tests"), "beta")

    def test_filter_without_a_value_is_rejected(self) -> None:
        self._assert_rejected(self._run("tests/a_test.py", "-k"), "-k needs a value")

    def test_flags_without_a_target_apply_to_the_whole_suite(self) -> None:
        self._assert_ran(self._run("-v"), "alpha", "beta", "gamma", "delta")
        self._assert_ran(self._run("-k", "delta"), "delta")

    def test_discover_subcommand_is_passed_through(self) -> None:
        result = self._run("discover", "-s", "tests/sub", "-p", "c_*.py")

        self._assert_ran(result, "gamma")

    def test_unknown_flag_fails(self) -> None:
        result = self._run("tests/a_test.py", "--no-such-flag")

        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("--no-such-flag", result.stderr)

    def test_several_directories_are_rejected(self) -> None:
        self._assert_rejected(
            self._run("tests/sub", "tests/other"), "tests/sub", "tests/other"
        )

    def test_directory_mixed_with_a_file_is_rejected(self) -> None:
        self._assert_rejected(
            self._run("tests/a_test.py", "tests/sub"), "tests.a_test", "tests/sub"
        )

    def test_log_mode_rejects_without_writing_a_log(self) -> None:
        self._assert_rejected(self._run("--log", "tests/sub", "tests/other"))
        self.assertFalse((self.root / "tmp").exists())


if __name__ == "__main__":
    unittest.main()

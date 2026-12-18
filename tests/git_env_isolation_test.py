"""Guardrail: test runs must not pass inherited ``GIT_*`` variables to git."""

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
# Two names git sets for hooks and one made up, so that isolation narrowed to a
# list of known names fails too.
_INHERITED = {
    "GIT_DIR": "/nonexistent/.git",
    "GIT_INDEX_FILE": "/nonexistent/index",
    "GIT_LRH_PROBE": "1",
}


def _write_fake_python(path: pathlib.Path) -> None:
    """A stand-in interpreter that records the ``GIT_*`` names it was given."""

    path.write_text(
        "#!/bin/sh\n"
        'echo called >> "$LRH_PROBE_LOG"\n'
        'env | grep "^GIT_" >> "$LRH_PROBE_LOG"\n'
        "exit 0\n"
    )
    path.chmod(0o755)


class GitEnvIsolationTest(unittest.TestCase):
    def test_importing_the_test_package_removes_git_variables(self) -> None:
        program = (
            "import os, tests; "
            "print(sorted(n for n in os.environ if n.startswith('GIT_')))"
        )
        completed = subprocess.run(
            [sys.executable, "-c", program],
            cwd=_REPO_ROOT,
            env=dict(os.environ, **_INHERITED),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(completed.stdout.strip(), "[]")

    def test_runner_scripts_remove_git_variables(self) -> None:
        for script in ("test", "smoke", "coverage"):
            with self.subTest(script=script), tempfile.TemporaryDirectory() as tmp:
                bin_dir = pathlib.Path(tmp)
                for name in ("python", "python3"):
                    _write_fake_python(bin_dir / name)
                log = bin_dir / "probe.log"
                env = dict(
                    os.environ,
                    **_INHERITED,
                    PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    PYTHON=str(bin_dir / "python"),
                    LRH_PROBE_LOG=str(log),
                    LRH_LOG_REDIRECT="0",
                )
                subprocess.run(
                    ["bash", str(_REPO_ROOT / "scripts" / script)],
                    cwd=_REPO_ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                lines = log.read_text().splitlines()
                self.assertIn("called", lines)
                self.assertEqual([x for x in lines if x.startswith("GIT_")], [])


if __name__ == "__main__":
    unittest.main()

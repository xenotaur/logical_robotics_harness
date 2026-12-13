import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "steward"


class StewardSnapshotRenderCliTest(unittest.TestCase):
    """`lrh steward snapshot render` run as a subprocess."""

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
                "snapshot",
                "render",
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def _copy(self, name: str) -> pathlib.Path:
        target = self.root / name
        shutil.copy(FIXTURES / name, target)
        return target

    def test_default_output_is_next_to_the_snapshot(self) -> None:
        snapshot = self._copy("snapshot_valid.json")
        result = self._lrh(str(snapshot))
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.root / "dashboard.html"
        self.assertTrue(out.is_file())
        self.assertIn(f"wrote: {out}", result.stdout)
        self.assertTrue(out.read_text(encoding="utf-8").startswith("<title>"))

    def test_out_and_standalone(self) -> None:
        out = self.root / "page.html"
        result = self._lrh(
            str(FIXTURES / "snapshot_valid.json"),
            "--out",
            str(out),
            "--format",
            "standalone",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(out.read_text(encoding="utf-8").startswith("<!doctype html>"))

    def test_check_writes_nothing(self) -> None:
        snapshot = self._copy("snapshot_valid.json")
        result = self._lrh(str(snapshot), "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("valid (0 error(s), 0 warning(s))", result.stdout)
        self.assertFalse((self.root / "dashboard.html").exists())

    def test_check_reports_invalid(self) -> None:
        snapshot = self._copy("snapshot_invalid_unknown_lock_pr.json")
        result = self._lrh(str(snapshot), "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("[unknown_lock_pr]", result.stdout)
        self.assertFalse((self.root / "dashboard.html").exists())

    def test_invalid_snapshot_is_not_rendered(self) -> None:
        snapshot = self._copy("snapshot_invalid_lifecycle_detail.json")
        result = self._lrh(str(snapshot))
        self.assertEqual(result.returncode, 1)
        self.assertIn("[lifecycle_detail]", result.stderr)
        self.assertIn("not rendered", result.stderr)
        self.assertFalse((self.root / "dashboard.html").exists())

    def test_warnings_go_to_stderr_and_still_render(self) -> None:
        snapshot = self._copy("snapshot_warning_missing_pr.json")
        result = self._lrh(str(snapshot))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("warning [missing_pr]", result.stderr)
        self.assertTrue((self.root / "dashboard.html").is_file())

    def test_unreadable_and_unparsable_exit_two(self) -> None:
        missing = self._lrh(str(self.root / "absent.json"))
        self.assertEqual(missing.returncode, 2)
        bad = self.root / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assertEqual(self._lrh(str(bad)).returncode, 2)

    def test_unwritable_output_exits_two(self) -> None:
        out = self.root / "no-such-dir" / "page.html"
        result = self._lrh(str(FIXTURES / "snapshot_valid.json"), "--out", str(out))
        self.assertEqual(result.returncode, 2)
        self.assertIn("could not write", result.stderr)

    def test_unencodable_text_exits_two_and_keeps_the_old_page(self) -> None:
        data = (FIXTURES / "snapshot_valid.json").read_text(encoding="utf-8")
        snapshot = self.root / "surrogate.json"
        snapshot.write_text(
            data.replace('"Build the example parser"', '"Build \\ud800 parser"'),
            encoding="utf-8",
        )
        page = self.root / "dashboard.html"
        page.write_text("previous page", encoding="utf-8")
        result = self._lrh(str(snapshot))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("cannot be written as UTF-8", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(page.read_text(encoding="utf-8"), "previous page")
        names = sorted(path.name for path in self.root.iterdir())
        self.assertEqual(names, ["dashboard.html", "surrogate.json"])

    def test_snapshot_named_like_a_temporary_survives(self) -> None:
        snapshot = self.root / ".dashboard.html.tmp"
        shutil.copy(FIXTURES / "snapshot_valid.json", snapshot)
        before = snapshot.read_text(encoding="utf-8")
        result = self._lrh(str(snapshot))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot.read_text(encoding="utf-8"), before)
        page = self.root / "dashboard.html"
        self.assertTrue(page.read_text(encoding="utf-8").startswith("<title>"))
        names = sorted(path.name for path in self.root.iterdir())
        self.assertEqual(names, [".dashboard.html.tmp", "dashboard.html"])

    def test_out_differing_only_in_case_is_refused(self) -> None:
        snapshot = self.root / "Snap.json"
        shutil.copy(FIXTURES / "snapshot_valid.json", snapshot)
        variant = self.root / "snap.json"
        if not variant.exists():
            self.skipTest("filesystem is case-sensitive")
        before = snapshot.read_text(encoding="utf-8")
        result = self._lrh(str(snapshot), "--out", str(variant))
        self.assertEqual(result.returncode, 2)
        self.assertIn("must not be the snapshot", result.stderr)
        self.assertEqual(snapshot.read_text(encoding="utf-8"), before)

    def test_symlinked_out_to_the_snapshot_is_refused(self) -> None:
        snapshot = self._copy("snapshot_valid.json")
        link = self.root / "page.html"
        link.symlink_to(snapshot)
        result = self._lrh(str(snapshot), "--out", str(link))
        self.assertEqual(result.returncode, 2)

    def test_page_mode_follows_the_umask(self) -> None:
        mask = os.umask(0)
        os.umask(mask)
        out = self.root / "page.html"
        result = self._lrh(str(FIXTURES / "snapshot_valid.json"), "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(out.stat().st_mode & 0o777, 0o666 & ~mask)

    def test_out_must_not_be_the_snapshot(self) -> None:
        snapshot = self._copy("snapshot_valid.json")
        before = snapshot.read_text(encoding="utf-8")
        result = self._lrh(str(snapshot), "--out", str(snapshot))
        self.assertEqual(result.returncode, 2)
        self.assertIn("must not be the snapshot", result.stderr)
        self.assertEqual(snapshot.read_text(encoding="utf-8"), before)

    def test_usage_errors_exit_two(self) -> None:
        self.assertEqual(self._lrh().returncode, 2)
        result = self._lrh(str(FIXTURES / "snapshot_valid.json"), "--format", "pdf")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()

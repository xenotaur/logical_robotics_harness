import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BUILD = REPO_ROOT / "tests" / "fixtures" / "steward" / "build"
NOW = "2026-12-13T00:00:00Z"


class StewardSnapshotBuildCliTest(unittest.TestCase):
    """`lrh steward snapshot build` run as a subprocess."""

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
            [sys.executable, "-m", "lrh.cli.main", "steward", "snapshot", *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def _build(self, *extra: str, judgments: str = "judgments.json"):
        return self._lrh(
            "build",
            "--sessions",
            str(BUILD / "sessions.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
            "--evidence",
            str(BUILD / "evidence.json"),
            "--scan",
            str(BUILD / "scan.json"),
            "--inbox",
            str(BUILD / "inbox.md"),
            "--judgments",
            str(BUILD / judgments),
            *extra,
        )

    def _store(self) -> pathlib.Path:
        snapshots = self.root / "claude" / "triage" / "snapshots"
        snapshots.mkdir(parents=True)
        return snapshots

    def test_stdout_is_a_valid_snapshot(self) -> None:
        result = self._build("--now", NOW)
        self.assertEqual(result.returncode, 0, result.stderr)
        snapshot = json.loads(result.stdout)
        self.assertEqual(snapshot["generated_at"], NOW)
        self.assertTrue(result.stdout.endswith("}\n"))
        self.assertIn("wrote: stdout", result.stderr)
        self.assertIn("sessions: 9 (2 unjudged)", result.stderr)
        self.assertIn("warning [inbox_unplaced]", result.stderr)
        out = self.root / "snapshot.json"
        out.write_text(result.stdout, encoding="utf-8")
        check = self._lrh("validate", str(out))
        self.assertEqual(check.returncode, 0, check.stdout)

    def test_byte_for_byte_repeatable(self) -> None:
        first = self._build("--now", NOW)
        second = self._build("--now", NOW)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)

    def test_out_writes_and_replaces(self) -> None:
        out = self.root / "snap.json"
        out.write_text("old", encoding="utf-8")
        result = self._build("--now", NOW, "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(json.loads(out.read_text("utf-8"))["generated_at"], NOW)
        self.assertIn(f"wrote: {out}", result.stderr)

    def test_out_refuses_an_input(self) -> None:
        judgments = self.root / "judgments.json"
        shutil.copy(BUILD / "judgments.json", judgments)
        before = judgments.read_bytes()
        # On a case-insensitive filesystem a name differing only in case is
        # the same file; elsewhere use the path itself.
        variant = self.root / "JUDGMENTS.json"
        out = variant if variant.exists() else judgments
        result = self._lrh(
            "build",
            "--sessions",
            str(BUILD / "sessions.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
            "--judgments",
            str(judgments),
            "--out",
            str(out),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("is an input file", result.stderr)
        self.assertEqual(judgments.read_bytes(), before)

    def test_archive_root_writes_timestamped_and_latest(self) -> None:
        snapshots = self._store()
        result = self._build("--now", NOW, "--archive-root", str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        stamped = snapshots / "20261213T000000Z.json"
        latest = snapshots / "latest.json"
        self.assertEqual(stamped.read_bytes(), latest.read_bytes())
        self.assertNotEqual(stamped.stat().st_ino, latest.stat().st_ino)
        self.assertEqual(result.stdout, "")

        again = self._build("--now", NOW, "--archive-root", str(self.root))
        self.assertEqual(again.returncode, 2)
        self.assertIn("already exists", again.stderr)
        self.assertEqual(
            sorted(p.name for p in snapshots.iterdir()),
            ["20261213T000000Z.json", "latest.json"],
        )

    def test_archive_root_newer_wins(self) -> None:
        snapshots = self._store()
        self._build("--now", "2026-12-13T01:00:00Z", "--archive-root", str(self.root))
        result = self._build(
            "--now", "2026-12-13T05:00:00+05:00", "--archive-root", str(self.root)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("warning [latest_newer]", result.stderr)
        latest = json.loads((snapshots / "latest.json").read_text("utf-8"))
        self.assertEqual(latest["generated_at"], "2026-12-13T01:00:00Z")
        self.assertTrue((snapshots / "20261213T000000Z.json").exists())

    def test_archive_root_needs_a_store(self) -> None:
        result = self._build("--now", NOW, "--archive-root", str(self.root))
        self.assertEqual(result.returncode, 2)
        self.assertIn("no steward store", result.stderr)
        (self.root / "claude" / "triage").mkdir(parents=True)
        result = self._build("--now", NOW, "--archive-root", str(self.root))
        self.assertEqual(result.returncode, 2)
        self.assertIn("no snapshots/ folder", result.stderr)

    def test_out_and_archive_root_are_exclusive(self) -> None:
        result = self._build(
            "--out", str(self.root / "x.json"), "--archive-root", str(self.root)
        )
        self.assertEqual(result.returncode, 2)

    def test_invalid_judgments_exit_1(self) -> None:
        out = self.root / "snap.json"
        result = self._build(
            "--now", NOW, "--out", str(out), judgments="judgments_invalid.json"
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("judgments_invalid.json: invalid", result.stderr)
        self.assertIn("[vocabulary]", result.stderr)
        self.assertFalse(out.exists())
        self.assertEqual(result.stdout, "")

    def test_unknown_session_judgment_exit_1(self) -> None:
        result = self._build("--now", NOW, judgments="judgments_unknown_session.json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("[unknown_session]", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_invalid_assembled_snapshot_exit_1(self) -> None:
        judgments = json.loads((BUILD / "judgments.json").read_text("utf-8"))
        judgments["sessions"]["local_00000000-0000-4000-8000-000000000001"]["ask"][
            "kind"
        ] = "please"
        path = self.root / "judgments.json"
        path.write_text(json.dumps(judgments), encoding="utf-8")
        result = self._lrh(
            "build",
            "--sessions",
            str(BUILD / "sessions.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
            "--judgments",
            str(path),
            "--now",
            NOW,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("assembled snapshot: invalid", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_snapshot_error_shows_the_build_warnings(self) -> None:
        evidence = json.loads((BUILD / "evidence.json").read_text("utf-8"))
        evidence[2]["pr"] = dict(evidence[0]["pr"], head_oid="9" * 40)
        path = self.root / "evidence.json"
        path.write_text(json.dumps(evidence), encoding="utf-8")
        result = self._lrh(
            "build",
            "--sessions",
            str(BUILD / "sessions.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
            "--evidence",
            str(path),
            "--judgments",
            str(BUILD / "judgments.json"),
            "--now",
            NOW,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("[unknown_lock_pr]", result.stderr)
        self.assertIn("warning [pr_conflict]", result.stderr)

    def test_evidence_object_is_exit_1_and_text_is_exit_2(self) -> None:
        single = self.root / "evidence.json"
        single.write_text('{"session_id": "local_x"}', encoding="utf-8")
        base = [
            "build",
            "--sessions",
            str(BUILD / "sessions.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
        ]
        result = self._lrh(*base, "--evidence", str(single))
        self.assertEqual(result.returncode, 1)
        self.assertIn("[not_a_list]", result.stderr)
        text = self.root / "evidence.txt"
        text.write_text("local_x: ok\n", encoding="utf-8")
        result = self._lrh(*base, "--evidence", str(text))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not valid JSON", result.stderr)

    def test_bad_now_and_missing_file_exit_2(self) -> None:
        result = self._build("--now", "2026-12-13")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--now", result.stderr)
        result = self._lrh(
            "build",
            "--sessions",
            str(self.root / "missing.json"),
            "--threads",
            str(BUILD / "threads.yaml"),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("could not read", result.stderr)

    def test_bad_steward_session_and_empty_outputs_exit_2(self) -> None:
        result = self._build("--now", NOW, "--steward-session", "steward")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--steward-session", result.stderr)
        for option in ("--out", "--archive-root"):
            result = self._build("--now", NOW, option, "")
            self.assertEqual(result.returncode, 2, option)
            self.assertIn("must not be empty", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_stdout_is_utf8_whatever_the_locale(self) -> None:
        sessions = json.loads((BUILD / "sessions.json").read_text("utf-8"))
        sessions["sessions"][0]["title"] = "Build the CLI pars\u00e9r"
        path = self.root / "sessions.json"
        path.write_text(json.dumps(sessions), encoding="utf-8")
        env = os.environ.copy()
        env["PYTHONPATH"] = (
            str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
        )
        env["PYTHONIOENCODING"] = "ascii"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "lrh.cli.main",
                "steward",
                "snapshot",
                "build",
                "--sessions",
                str(path),
                "--threads",
                str(BUILD / "threads.yaml"),
                "--now",
                NOW,
            ],
            check=False,
            capture_output=True,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        snapshot = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(snapshot["sessions"][0]["title"], "Build the CLI pars\u00e9r")

    def test_missing_required_option_exit_2(self) -> None:
        result = self._lrh("build", "--threads", str(BUILD / "threads.yaml"))
        self.assertEqual(result.returncode, 2)

    def test_render_the_built_snapshot(self) -> None:
        snapshot = self.root / "snap.json"
        built = self._build("--now", NOW, "--out", str(snapshot))
        self.assertEqual(built.returncode, 0, built.stderr)
        page = self.root / "page.html"
        rendered = self._lrh("render", str(snapshot), "--out", str(page))
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        html = page.read_text(encoding="utf-8")
        match = re.search(
            r'<script type="application/json"[^>]*>(.*?)</script>', html, re.DOTALL
        )
        self.assertIsNotNone(match)
        self.assertEqual(
            json.loads(match.group(1)), json.loads(snapshot.read_text("utf-8"))
        )


if __name__ == "__main__":
    unittest.main()

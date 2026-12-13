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


_FAKE_GH = """\
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
argv = sys.argv[1:]
if argv[:2] == ["pr", "list"]:
    repo = argv[argv.index("--repo") + 1]
    head = argv[argv.index("--head") + 1]
    print(json.dumps([p for p in data.get(repo, []) if p["headRefName"] == head]))
    sys.exit(0)
sys.stderr.write("unexpected gh call")
sys.exit(1)
"""


class StewardEvidenceCliTest(unittest.TestCase):
    """`lrh steward evidence` with a fake gh on PATH and a local git repo."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        script = bin_dir / "fake_gh.py"
        script.write_text(_FAKE_GH)
        gh = bin_dir / "gh"
        gh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
        gh.chmod(0o755)
        self.bin_dir = bin_dir
        self.data = self.root / "gh.json"
        self.data.write_text(
            json.dumps(
                {
                    "o/lrh": [
                        {
                            "number": 7,
                            "url": "https://github.com/o/lrh/pull/7",
                            "state": "OPEN",
                            "mergedAt": None,
                            "mergeCommit": None,
                            "baseRefName": "main",
                            "headRefName": "feat",
                            "headRefOid": None,
                        }
                    ]
                }
            )
        )
        self.work = self.root / "work"
        git_env = dict(
            os.environ,
            GIT_AUTHOR_NAME="T",
            GIT_AUTHOR_EMAIL="t@example.invalid",
            GIT_COMMITTER_NAME="T",
            GIT_COMMITTER_EMAIL="t@example.invalid",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
        )
        for args in (
            ["init", "-q", "-b", "feat", str(self.work)],
            [
                "-C",
                str(self.work),
                "remote",
                "add",
                "origin",
                "git@github.com:o/lrh.git",
            ],
            ["-C", str(self.work), "commit", "-q", "--allow-empty", "-m", "base"],
        ):
            subprocess.run(
                ["git", "-c", "commit.gpgsign=false", *args],
                check=True,
                capture_output=True,
                env=git_env,
            )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _lrh(self, *args: str) -> subprocess.CompletedProcess:
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        env = os.environ.copy()
        env["PYTHONPATH"] = (
            str(repo_root / "src") + os.pathsep + env.get("PYTHONPATH", "")
        )
        env["PATH"] = str(self.bin_dir) + os.pathsep + env["PATH"]
        env["FAKE_GH_DATA"] = str(self.data)
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "steward", "evidence", *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_single_session_json(self) -> None:
        result = self._lrh(
            "--folder",
            str(self.work),
            "--branch",
            "feat",
            "--no-fetch",
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["repository"]["name"], "o/lrh")
        self.assertEqual(data["pr"]["url"], "https://github.com/o/lrh/pull/7")
        self.assertFalse(data["fetched"])
        self.assertEqual(data["worktree"]["current_branch"], "feat")

    def test_batch_mode_isolates_entries(self) -> None:
        entries = self.root / "in.json"
        entries.write_text(
            json.dumps(
                [
                    {
                        "session_id": "a",
                        "folder": str(self.root / "gone"),
                        "branch": "x",
                    },
                    {"session_id": "b", "folder": str(self.work), "branch": "feat"},
                ]
            )
        )
        result = self._lrh("--input", str(entries), "--no-fetch", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(
            [item["folder_status"] for item in data], ["folder_missing", "ok"]
        )
        self.assertEqual(data[1]["pr"]["status"], "matched")
        text = self._lrh("--input", str(entries), "--no-fetch")
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("a (x)", text.stdout)

    def test_usage_and_input_errors_exit_2(self) -> None:
        self.assertEqual(self._lrh("--folder", str(self.work)).returncode, 2)
        bad = self.root / "bad.json"
        bad.write_text("{}")
        self.assertEqual(self._lrh("--input", str(bad)).returncode, 2)
        both = self._lrh("--input", str(bad), "--folder", ".", "--branch", "b")
        self.assertEqual(both.returncode, 2)
        self.assertEqual(
            self._lrh(
                "--folder", ".", "--branch", "b", "--repository", "nope"
            ).returncode,
            2,
        )


_FAKE_GH_PR_VIEW = """\
import json, sys
argv = sys.argv[1:]
if argv[:2] == ["pr", "view"]:
    print(json.dumps({"state": "MERGED", "url": argv[2]}))
    sys.exit(0)
sys.stderr.write("unexpected gh call")
sys.exit(1)
"""


class StewardScanCliTest(unittest.TestCase):
    """`lrh steward scan` on the synthetic fixtures, with a fake gh on PATH."""

    FIXTURES = pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "steward_scan"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        script = bin_dir / "fake_gh.py"
        script.write_text(_FAKE_GH_PR_VIEW)
        gh = bin_dir / "gh"
        gh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
        gh.chmod(0o755)
        self.bin_dir = bin_dir

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _lrh(self, *args: str) -> subprocess.CompletedProcess:
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        env = os.environ.copy()
        env["PYTHONPATH"] = (
            str(repo_root / "src") + os.pathsep + env.get("PYTHONPATH", "")
        )
        env["PATH"] = str(self.bin_dir) + os.pathsep + env["PATH"]
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "steward", "scan", *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_single_transcript_json(self) -> None:
        result = self._lrh(
            "--transcript",
            str(self.FIXTURES / "open_offer_no_question_mark.jsonl"),
            "--now",
            "2026-12-12T00:00:00Z",
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual([s["code"] for s in data["hard_stops"]], ["open_offer"])
        self.assertEqual(data["review_flags"], [])

    def test_recent_activity_against_pinned_now(self) -> None:
        result = self._lrh(
            "--transcript",
            str(self.FIXTURES / "open_offer_no_question_mark.jsonl"),
            "--now",
            "2026-12-02T00:00:00Z",
            "--format",
            "json",
        )
        codes = [s["code"] for s in json.loads(result.stdout)["hard_stops"]]
        self.assertEqual(codes, ["open_offer", "recent_activity"])

    def test_batch_mode_and_text(self) -> None:
        entries = self.root / "in.json"
        entries.write_text(
            json.dumps(
                [
                    {
                        "session_id": "a",
                        "transcript": str(self.FIXTURES / "risky_and_memory.jsonl"),
                    },
                    {"session_id": "b", "transcript": str(self.root / "gone.jsonl")},
                ]
            )
        )
        result = self._lrh(
            "--input", str(entries), "--now", "2026-12-12T00:00:00Z", "--format", "json"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual([d["status"] for d in data], ["ok", "transcript_missing"])
        self.assertEqual(data[0]["prs_acted_on"][0]["state"], "MERGED")
        self.assertIn("risky_action", [f["code"] for f in data[0]["review_flags"]])
        text = self._lrh("--input", str(entries), "--now", "2026-12-12T00:00:00Z")
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("a: ok", text.stdout)
        self.assertIn("b: transcript_missing", text.stdout)

    def test_usage_errors(self) -> None:
        fixture = str(self.FIXTURES / "answered_card.jsonl")
        self.assertEqual(self._lrh().returncode, 2)
        self.assertEqual(
            self._lrh("--transcript", fixture, "--transcript-id", "x").returncode, 2
        )
        self.assertEqual(
            self._lrh("--transcript", fixture, "--input", fixture).returncode, 2
        )
        bad_now = self._lrh("--transcript", fixture, "--now", "soon")
        self.assertEqual(bad_now.returncode, 2)
        self.assertTrue(bad_now.stderr.startswith("error:"), bad_now.stderr)
        bad_repo = self._lrh("--transcript", fixture, "--repository", "nope")
        self.assertEqual(bad_repo.returncode, 2)
        bad_input = self.root / "bad.json"
        bad_input.write_text("{}")
        self.assertEqual(self._lrh("--input", str(bad_input)).returncode, 2)


if __name__ == "__main__":
    unittest.main()

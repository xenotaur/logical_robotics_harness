"""Real-git-remote smoke coverage for ``lrh steward evidence``'s fetch.

The unit suite (``tests/steward_evidence_test.py``) sets remote-tracking refs
directly and never fetches, per AGENTS.md's rule to keep Git remotes out of
the normal unit suite. These tests fetch from a bare repository on disk,
reached through a GitHub-shaped origin URL (``url.<path>.insteadOf``), so
nothing touches the network. Run via ``scripts/smoke``.
"""

import os
import pathlib
import subprocess
import tempfile
import unittest

from lrh import steward_evidence

_GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
}
_URL = "https://github.com/o/lrh.git"


def _git(cwd: pathlib.Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env=dict(os.environ, **_GIT_ENV),
    )
    return result.stdout.strip()


def _no_gh(argv):
    raise RuntimeError("gh command failed (network): offline in smoke tests")


class StewardEvidenceFetchSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.bare = self.root / "lrh.git"
        self.work = self.root / "work"
        self.other = self.root / "other"
        _git(self.root, "init", "-q", "--bare", "-b", "main", str(self.bare))
        _git(self.root, "init", "-q", "-b", "main", str(self.work))
        _git(self.work, "remote", "add", "origin", _URL)
        _git(self.work, "config", f"url.{self.bare}.insteadOf", _URL)
        (self.work / "README.md").write_text("base\n")
        _git(self.work, "add", "README.md")
        _git(self.work, "commit", "-q", "-m", "base")
        _git(self.work, "push", "-q", "-u", "origin", "main")
        _git(self.work, "checkout", "-q", "-b", "feat")
        _git(self.root, "clone", "-q", str(self.bare), str(self.other))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def upstream_commit(self, branch: str = "main") -> str:
        _git(self.other, "checkout", "-q", "-B", branch)
        (self.other / f"{branch}.txt").write_text("upstream\n")
        _git(self.other, "add", "-A")
        _git(self.other, "commit", "-q", "-m", f"upstream {branch}")
        _git(self.other, "push", "-q", "origin", branch)
        return _git(self.other, "rev-parse", "HEAD")

    def collect(self, *, fetch: bool) -> dict:
        request = steward_evidence.EvidenceRequest(folder=str(self.work), branch="feat")
        return steward_evidence.collect(request, fetch=fetch, gh=_no_gh)

    def test_fetch_refreshes_remote_tracking_refs(self) -> None:
        upstream = self.upstream_commit()
        self.assertFalse(self.collect(fetch=False)["fetched"])
        fresh = self.collect(fetch=True)
        self.assertTrue(fresh["fetched"])
        self.assertEqual(
            _git(self.work, "rev-parse", "refs/remotes/origin/main"), upstream
        )
        self.assertEqual(fresh["worktree"]["current_branch"], "feat")

    def test_fetch_moves_no_local_branch_or_tag(self) -> None:
        # A configured mapping onto a local branch, a tag, and pruning config
        # must all be ignored: only refs/remotes/origin/* may move.
        _git(self.work, "branch", "topic", "main")
        before = _git(self.work, "rev-parse", "refs/heads/topic")
        _git(
            self.work,
            "config",
            "--add",
            "remote.origin.fetch",
            "+refs/heads/topic:refs/heads/topic",
        )
        _git(self.work, "config", "fetch.prune", "true")
        _git(self.work, "update-ref", "refs/remotes/origin/stale", "main")
        upstream = self.upstream_commit("topic")
        _git(self.other, "tag", "v1")
        _git(self.other, "push", "-q", "origin", "v1")
        self.assertTrue(self.collect(fetch=True)["fetched"])
        self.assertEqual(_git(self.work, "rev-parse", "refs/heads/topic"), before)
        self.assertEqual(
            _git(self.work, "rev-parse", "refs/remotes/origin/topic"), upstream
        )
        self.assertEqual(_git(self.work, "tag", "--list"), "")
        self.assertTrue(
            _git(self.work, "rev-parse", "--verify", "-q", "refs/remotes/origin/stale")
        )
        self.assertFalse((self.work / ".git" / "FETCH_HEAD").exists())

    def test_fetch_failure_is_recorded_and_evidence_continues(self) -> None:
        _git(self.work, "config", f"url.{self.root / 'nowhere.git'}.insteadOf", _URL)
        _git(self.work, "config", "--unset", f"url.{self.bare}.insteadOf")
        result = self.collect(fetch=True)
        self.assertFalse(result["fetched"])
        self.assertEqual(result["errors"][0]["step"], "fetch")
        self.assertEqual(result["worktree"]["status"], "ok")


if __name__ == "__main__":
    unittest.main()

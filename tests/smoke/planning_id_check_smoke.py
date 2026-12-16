"""Smoke tests for `lrh.planning_id_check` against real git repositories.

A bare "origin" exposes `refs/pull/<N>/head`, and a clone of it plays the local
checkout; only the `gh pr list` call is faked. These live outside the unit
suite because they depend on the installed git executable and on git remotes.
"""

import pathlib
import subprocess
import tempfile
import unittest

from lrh import planning_id_check

_WORK_ITEM_PATH = "project/work_items/proposed/WI-SAMPLE.md"

# (kind, identifier, path of an artifact that uses it)
_CASES = (
    (planning_id_check.WORK_ITEM, "WI-SAMPLE", _WORK_ITEM_PATH),
    (
        planning_id_check.WORKSTREAM,
        "WS-SAMPLE",
        "project/workstreams/active/WS-SAMPLE.md",
    ),
    (
        planning_id_check.PROPOSAL,
        "sample-proposal",
        "project/design/proposals/proposed/sample-proposal/00_proposal.md",
    ),
)


def _git(repo: pathlib.Path, *args: str) -> str:
    result = subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _write(repo: pathlib.Path, rel_path: str) -> None:
    path = repo / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("content\n", encoding="utf-8")


def _commit(repo: pathlib.Path, rel_path: str) -> None:
    _write(repo, rel_path)
    _git(repo, "add", "--", rel_path)
    _git(repo, "commit", "--quiet", "-m", f"add {rel_path}")


def _open_prs(*numbers: int):
    def runner(argv: list[str]) -> object:
        return [{"number": number, "baseRefName": "main"} for number in numbers]

    return runner


class _RepoTestCase(unittest.TestCase):
    """A bare origin plus a clone checked out on `main`.

    `project_prefix` places the LRH project below the repository root.
    """

    project_prefix = ""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = pathlib.Path(directory.name).resolve()
        self.origin = base / "origin.git"
        self.clone = base / "clone"
        _git(base, "init", "--quiet", "--bare", "--initial-branch=main", "origin.git")
        _git(base, "clone", "--quiet", "origin.git", "clone")
        _git(self.clone, "checkout", "--quiet", "-b", "main")
        _commit(self.clone, self.project_prefix + "project/README.md")
        _git(self.clone, "push", "--quiet", "origin", "main")
        self.project_root = self.clone / self.project_prefix

    def _publish_pr(self, number: int, rel_path: str) -> None:
        """Add `rel_path` in a commit that only PR `number` contains."""

        _git(self.clone, "checkout", "--quiet", "-b", f"pr-{number}", "main")
        _commit(self.clone, self.project_prefix + rel_path)
        _git(self.clone, "push", "--quiet", "origin", f"HEAD:refs/pull/{number}/head")
        _git(self.clone, "checkout", "--quiet", "main")

    def _leftover_refs(self) -> str:
        return _git(self.clone, "for-each-ref", "refs/lrh/")


class CheckIdGitTest(_RepoTestCase):
    def test_open_pr_match_is_reported(self) -> None:
        for number, (_, _, rel_path) in enumerate(_CASES, start=1):
            self._publish_pr(number, rel_path)
        for number, (kind, artifact_id, rel_path) in enumerate(_CASES, start=1):
            with self.subTest(kind=kind.name):
                result = planning_id_check.check_id(
                    self.project_root, kind, artifact_id, gh_runner=_open_prs(1, 2, 3)
                )
                self.assertEqual(
                    result.matches,
                    [planning_id_check.IdMatch(path=rel_path, source=f"PR#{number}")],
                )
        self.assertEqual(self._leftover_refs(), "")

    def test_id_merged_after_the_checkout_was_updated_is_taken(self) -> None:
        # The default branch moves on while this checkout stays behind, and an
        # open PR inherits the new file. It is reported once, against origin.
        _commit(self.clone, _WORK_ITEM_PATH)
        _git(self.clone, "push", "--quiet", "origin", "main")
        _git(self.clone, "push", "--quiet", "origin", "HEAD:refs/pull/1/head")
        _git(self.clone, "reset", "--quiet", "--hard", "HEAD~1")
        for numbers in ((), (1,)):
            with self.subTest(open_prs=numbers):
                result = planning_id_check.check_id(
                    self.project_root,
                    planning_id_check.WORK_ITEM,
                    "WI-SAMPLE",
                    gh_runner=_open_prs(*numbers),
                )
                self.assertEqual(
                    result.matches,
                    [planning_id_check.IdMatch(path=_WORK_ITEM_PATH, source="origin")],
                )
        self.assertEqual(self._leftover_refs(), "")

    def test_unfetchable_pr_raises_instead_of_reporting_free(self) -> None:
        with self.assertRaises(planning_id_check.IdCheckError):
            planning_id_check.check_id(
                self.project_root,
                planning_id_check.WORK_ITEM,
                "WI-SAMPLE",
                gh_runner=_open_prs(99),
            )


class NestedProjectRootTest(_RepoTestCase):
    project_prefix = "packages/app/"

    def test_open_pr_match_below_the_repository_root(self) -> None:
        self._publish_pr(1, _WORK_ITEM_PATH)
        result = planning_id_check.check_id(
            self.project_root,
            planning_id_check.WORK_ITEM,
            "WI-SAMPLE",
            gh_runner=_open_prs(1),
        )
        self.assertEqual(
            result.matches,
            [planning_id_check.IdMatch(path=_WORK_ITEM_PATH, source="PR#1")],
        )


if __name__ == "__main__":
    unittest.main()

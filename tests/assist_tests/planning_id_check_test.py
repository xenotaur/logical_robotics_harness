"""Tests for `lrh.planning_id_check`.

`gh` and `git` are both faked here. The same search against real git
repositories is in `tests/smoke/planning_id_check_smoke.py`.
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


def _write(repo: pathlib.Path, rel_path: str) -> None:
    path = repo / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("content\n", encoding="utf-8")


def _open_prs(*numbers: int):
    def runner(argv: list[str]) -> object:
        return [{"number": number, "baseRefName": "main"} for number in numbers]

    return runner


class _FakeGit:
    """The git subcommands the remote search runs, over in-memory trees.

    `default` is the tree of origin's default branch, `prs` maps a PR number to
    its head tree, and `base` is what the PRs' base branch and merge-base hold.
    """

    def __init__(self, *, default=(), prs=None, base=()) -> None:
        self.base = set(base)
        self.remote = {"HEAD": set(default), "refs/heads/main": self.base}
        for number, paths in (prs or {}).items():
            self.remote[f"refs/pull/{number}/head"] = set(paths)
        self.refs: dict[str, set[str]] = {}

    def __call__(self, args: list[str]) -> "subprocess.CompletedProcess[str]":
        output = ""
        if args[0] == "fetch":
            source, _, target = args[2].removeprefix("+").partition(":")
            if source not in self.remote:
                return subprocess.CompletedProcess(args, 128, "", "no such ref")
            self.refs[target] = self.remote[source]
        elif args[:2] == ["ls-tree", "-r"]:
            root = f"{args[-1]}/"
            paths = sorted(p for p in self.refs[args[2]] if p.startswith(root))
            output = "".join(f"{path}\n" for path in paths)
        elif args[0] == "ls-tree":
            output = f"{args[-1]}\n" if args[-1] in self.base else ""
        elif args[0] == "merge-base":
            output = "merge-base-sha\n"
        elif args[0] == "update-ref":
            self.refs.pop(args[2], None)
        else:
            raise AssertionError(f"unexpected git call: {args}")
        return subprocess.CompletedProcess(args, 0, output, "")


class CheckIdTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name)
        (self.root / "project").mkdir()

    def _check(self, kind, artifact_id, git, *numbers: int):
        return planning_id_check.check_id(
            self.root,
            kind,
            artifact_id,
            gh_runner=_open_prs(*numbers),
            git_runner=git,
        )

    def test_unused_id_is_free(self) -> None:
        for kind, artifact_id, _ in _CASES:
            with self.subTest(kind=kind.name):
                git = _FakeGit(prs={1: ["project/work_items/proposed/WI-OTHER.md"]})
                result = self._check(kind, artifact_id, git, 1)
                self.assertEqual(result.matches, [])
                self.assertEqual(result.exit_code, 0)
                self.assertEqual(git.refs, {})

    def test_local_match_is_reported(self) -> None:
        for kind, artifact_id, rel_path in _CASES:
            with self.subTest(kind=kind.name):
                _write(self.root, rel_path)
                result = self._check(kind, artifact_id, _FakeGit())
                self.assertEqual(
                    result.matches,
                    [planning_id_check.IdMatch(path=rel_path, source="local")],
                )
                self.assertEqual(result.exit_code, 1)

    def test_open_pr_match_is_reported(self) -> None:
        for kind, artifact_id, rel_path in _CASES:
            with self.subTest(kind=kind.name):
                git = _FakeGit(prs={7: [rel_path]})
                result = self._check(kind, artifact_id, git, 7)
                self.assertEqual(
                    result.matches,
                    [planning_id_check.IdMatch(path=rel_path, source="PR#7")],
                )
                self.assertEqual(git.refs, {})

    def test_match_ignores_case(self) -> None:
        git = _FakeGit(prs={1: [_WORK_ITEM_PATH]})
        result = self._check(planning_id_check.WORK_ITEM, "WI-sample", git, 1)
        self.assertEqual([match.source for match in result.matches], ["PR#1"])

    def test_default_branch_match_is_reported_once_against_origin(self) -> None:
        git = _FakeGit(
            default=[_WORK_ITEM_PATH],
            prs={1: [_WORK_ITEM_PATH]},
            base=[_WORK_ITEM_PATH],
        )
        result = self._check(planning_id_check.WORK_ITEM, "WI-SAMPLE", git, 1)
        self.assertEqual(
            result.matches,
            [planning_id_check.IdMatch(path=_WORK_ITEM_PATH, source="origin")],
        )

    def test_path_inherited_from_a_pr_base_is_not_attributed_to_the_pr(self) -> None:
        git = _FakeGit(prs={1: [_WORK_ITEM_PATH]}, base=[_WORK_ITEM_PATH])
        result = self._check(planning_id_check.WORK_ITEM, "WI-SAMPLE", git, 1)
        self.assertEqual(result.matches, [])

    def test_no_remote_skips_github_and_git(self) -> None:
        def _unexpected(*_args: object) -> object:
            raise AssertionError("no remote call expected")

        result = planning_id_check.check_id(
            self.root,
            planning_id_check.WORK_ITEM,
            "WI-SAMPLE",
            include_remote=False,
            gh_runner=_unexpected,
            git_runner=_unexpected,
        )
        self.assertEqual(result.exit_code, 0)
        self.assertFalse(result.searched_remote)

    def test_gh_failure_raises_instead_of_reporting_free(self) -> None:
        def _failing(argv: list[str]) -> object:
            raise RuntimeError("network unreachable")

        with self.assertRaises(planning_id_check.IdCheckError):
            planning_id_check.check_id(
                self.root,
                planning_id_check.WORK_ITEM,
                "WI-SAMPLE",
                gh_runner=_failing,
                git_runner=_FakeGit(),
            )

    def test_unfetchable_pr_raises_instead_of_reporting_free(self) -> None:
        with self.assertRaises(planning_id_check.IdCheckError):
            self._check(planning_id_check.WORK_ITEM, "WI-SAMPLE", _FakeGit(), 99)


class LocalSearchTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name)

    def test_flat_proposal_file_is_a_match(self) -> None:
        _write(self.root, "project/design/proposals/adopted/flat-idea.md")
        matches = planning_id_check.find_local_matches(
            self.root, planning_id_check.PROPOSAL, "flat-idea"
        )
        self.assertEqual(len(matches), 1)

    def test_other_files_inside_a_proposal_directory_do_not_match(self) -> None:
        _write(self.root, "project/design/proposals/proposed/real/00_proposal.md")
        _write(self.root, "project/design/proposals/proposed/real/notes.md")
        matches = planning_id_check.find_local_matches(
            self.root, planning_id_check.PROPOSAL, "notes"
        )
        self.assertEqual(matches, [])

    def test_declared_proposal_id_under_another_slug_is_a_match(self) -> None:
        path = self.root / "project/design/proposals/adopted/long-name/00_proposal.md"
        path.parent.mkdir(parents=True)
        path.write_text("---\nid: PROP-SHORT-NAME\n---\n", encoding="utf-8")
        matches = planning_id_check.find_local_matches(
            self.root, planning_id_check.PROPOSAL, "short-name"
        )
        self.assertEqual(
            [match.path for match in matches],
            ["project/design/proposals/adopted/long-name/00_proposal.md"],
        )

    def test_proposal_filenames_match_regardless_of_case(self) -> None:
        for rel_path in (
            "proposed/sample/00_PROPOSAL.md",
            "proposed/sample/00_proposal.MD",
            "proposed/sample.MD",
        ):
            with self.subTest(rel_path=rel_path):
                self.assertTrue(
                    planning_id_check.PROPOSAL.matches_path(
                        f"project/design/proposals/{rel_path}", "sample"
                    )
                )
        self.assertFalse(
            planning_id_check.PROPOSAL.matches_path(
                "project/design/proposals/proposed/README.MD", "readme"
            )
        )

    def test_partial_slug_does_not_match(self) -> None:
        _write(
            self.root, "project/design/proposals/proposed/multi-focus/00_proposal.md"
        )
        matches = planning_id_check.find_local_matches(
            self.root, planning_id_check.PROPOSAL, "focus"
        )
        self.assertEqual(matches, [])

    def test_missing_project_directory_raises(self) -> None:
        with self.assertRaises(planning_id_check.IdCheckError):
            planning_id_check.find_local_matches(
                self.root, planning_id_check.WORK_ITEM, "WI-SAMPLE"
            )


class ValidateIdTest(unittest.TestCase):
    def test_rejects_ids_that_could_not_name_an_artifact(self) -> None:
        for kind, bad in (
            (planning_id_check.WORK_ITEM, "SAMPLE"),
            (planning_id_check.WORK_ITEM, "WI-../escape"),
            (planning_id_check.WORK_ITEM, "wi-sample"),
            (planning_id_check.WORK_ITEM, "WI-EXAMPLE-"),
            (planning_id_check.WORK_ITEM, "WI-EXAMPLE--TASK"),
            (planning_id_check.WORKSTREAM, "WI-SAMPLE"),
            (planning_id_check.WORKSTREAM, "ws-sample"),
            (planning_id_check.PROPOSAL, "nested/slug"),
            (planning_id_check.PROPOSAL, "a--b"),
            (planning_id_check.PROPOSAL, "a-"),
            (planning_id_check.PROPOSAL, ""),
        ):
            with self.subTest(kind=kind.name, artifact_id=bad):
                with self.assertRaises(ValueError):
                    planning_id_check.validate_id(kind, bad)


if __name__ == "__main__":
    unittest.main()

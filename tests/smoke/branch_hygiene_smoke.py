"""Real-git smoke coverage for the local branch hygiene survey.

Exercises `lrh.branch_hygiene` against actual `git` subprocesses, real
worktrees, and a local bare repository standing in for `origin` -- the
parts the hermetic unit suite (`tests/branch_hygiene_test.py`) must not
depend on, per AGENTS.md's testing policy note and STYLE.md's "Unit tests
should not call ... Git remotes". Run via `scripts/smoke`. The
classification, quoting, rendering and error-handling logic itself is
unit-tested with fake `git_runner`/`gh_runner` callables.
"""

import pathlib
import subprocess
import tempfile
import unittest

from lrh import branch_hygiene


def _run(args: list[str], cwd: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def _init_repo_with_origin(
    parent: pathlib.Path, *, default_branch: str = "main"
) -> pathlib.Path:
    """Init a repo with a local bare 'origin' remote and origin/HEAD set.

    The bare remote is a *sibling* of the working tree, not nested inside
    it -- a bare repo has no `.git` marker of its own, so git cannot tell
    it apart from an ordinary directory of files. Nesting it inside the
    working tree let an in-test `git add -A` track its raw contents as
    plain tracked files on one branch; a later `git checkout` to a branch
    that never had those files then deleted them from disk -- including
    the remote's own `HEAD` -- as an ordinary "remove files not in the
    target tree" side effect, corrupting the fixture out from under the
    test with no error at add- or checkout-time.
    """
    root = parent / "work"
    root.mkdir()
    remote = parent / "remote_bare.git"
    remote.mkdir()
    _run(["git", "init", "-q", "--bare"], remote)

    _run(["git", "init", "-q", "-b", default_branch], root)
    _run(["git", "config", "user.email", "test@example.com"], root)
    _run(["git", "config", "user.name", "Test"], root)
    (root / "a.txt").write_text("a\n")
    _run(["git", "add", "-A"], root)
    _run(["git", "commit", "-q", "-m", "init"], root)
    _run(["git", "remote", "add", "origin", str(remote)], root)
    _run(["git", "push", "-q", "-u", "origin", default_branch], root)
    _run(["git", "remote", "set-head", "origin", default_branch], root)
    return root


def _make_branch(
    root: pathlib.Path, name: str, *, push: bool = False, from_ref: str = "main"
) -> str:
    _run(["git", "branch", name, from_ref], root)
    if push:
        _run(["git", "push", "-q", "-u", "origin", f"{name}:{name}"], root)
    result = _run(["git", "rev-parse", name], root)
    return result.stdout.strip()


class RealGitDiscoveryTest(unittest.TestCase):
    def test_discover_default_branch_is_not_hardcoded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            git_runner = branch_hygiene.default_git_runner(str(root))
            self.assertEqual(branch_hygiene.discover_default_branch(git_runner), "main")

    def test_discover_default_branch_works_for_non_main_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp), default_branch="trunk")
            git_runner = branch_hygiene.default_git_runner(str(root))
            self.assertEqual(
                branch_hygiene.discover_default_branch(git_runner), "trunk"
            )

    def test_discover_default_branch_raises_without_origin_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _run(["git", "init", "-q", "-b", "main"], root)
            git_runner = branch_hygiene.default_git_runner(str(root))
            with self.assertRaises(branch_hygiene.BranchHygieneError):
                branch_hygiene.discover_default_branch(git_runner)

    def test_discover_worktree_branches_finds_every_checked_out_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            _make_branch(root, "wt-branch")
            _make_branch(root, "untouched-branch")
            with tempfile.TemporaryDirectory() as wt_tmp:
                wt_path = pathlib.Path(wt_tmp) / "wt"
                _run(["git", "worktree", "add", str(wt_path), "wt-branch"], root)
                git_runner = branch_hygiene.default_git_runner(str(root))
                branches = branch_hygiene.discover_worktree_branches(git_runner)
                # The added worktree's branch, and "main" itself (the
                # primary checkout is a worktree too, in git's own
                # model) are both checked-out branches. A branch that
                # was merely created, never checked out anywhere, is not.
                self.assertIn("wt-branch", branches)
                self.assertIn("main", branches)
                self.assertNotIn("untouched-branch", branches)

    def test_list_local_branches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            _make_branch(root, "second")
            git_runner = branch_hygiene.default_git_runner(str(root))
            branches = {b.name for b in branch_hygiene.list_local_branches(git_runner)}
            self.assertEqual(branches, {"main", "second"})

    def test_list_local_branches_not_confused_by_a_same_named_tag(self) -> None:
        # `%(refname:short)` computes the shortest *unambiguous* form
        # across every ref in the repo, not just the ones being
        # iterated -- a tag named "release" makes a branch of the same
        # name print as "heads/release" even though the query is
        # already scoped to refs/heads. `%(refname:lstrip=2)` must not
        # have this problem.
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            _make_branch(root, "release")
            _run(["git", "tag", "release"], root)
            git_runner = branch_hygiene.default_git_runner(str(root))
            branches = {b.name for b in branch_hygiene.list_local_branches(git_runner)}
            self.assertIn("release", branches)
            self.assertNotIn("heads/release", branches)


class SurveyLocalBranchesEndToEndTest(unittest.TestCase):
    """Exercises the full survey with a real repo and a stubbed gh runner."""

    def _stub_gh_runner(self, prs: list[dict[str, object]]) -> branch_hygiene.GhRunner:
        def runner(argv: list[str]) -> object:
            self.assertEqual(argv[0], "pr")
            self.assertEqual(argv[1], "list")
            return prs

        return runner

    def test_full_survey_classifies_every_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))

            # merged_or_empty: an ancestor of main with nothing unique.
            _make_branch(root, "stale-merged")

            # squash_merged: unrelated tip, but a stubbed merged PR
            # record's headRefOid matches this branch's own tip exactly.
            squash_tip = _make_branch(root, "squash-landed")
            _run(["git", "checkout", "-q", "squash-landed"], root)
            (root / "b.txt").write_text("b\n")
            _run(["git", "add", "-A"], root)
            _run(["git", "commit", "-q", "-m", "unique change"], root)
            squash_tip = _run(
                ["git", "rev-parse", "squash-landed"], root
            ).stdout.strip()
            _run(["git", "checkout", "-q", "main"], root)

            # open_pr: pushed, has an open PR.
            open_pr_tip = _make_branch(root, "open-feature", push=True)

            # unique_work: pushed, ahead, no PR at all.
            _run(["git", "checkout", "-q", "-b", "unclaimed-work"], root)
            (root / "c.txt").write_text("c\n")
            _run(["git", "add", "-A"], root)
            _run(["git", "commit", "-q", "-m", "unclaimed"], root)
            _run(["git", "push", "-q", "-u", "origin", "unclaimed-work"], root)
            _run(["git", "checkout", "-q", "main"], root)

            # review_first: never pushed, no PR. Needs a commit of its own
            # -- otherwise it is identical to main and correctly (not a
            # bug) classifies as merged_or_empty instead.
            _make_branch(root, "never-pushed")
            _run(["git", "checkout", "-q", "never-pushed"], root)
            (root / "d.txt").write_text("d\n")
            _run(["git", "add", "-A"], root)
            _run(["git", "commit", "-q", "-m", "unpushed work"], root)
            _run(["git", "checkout", "-q", "main"], root)

            # in_worktree: overlaps with merged_or_empty's own ancestry
            # condition to prove precedence, not just class membership.
            _make_branch(root, "worktree-and-merged")
            with tempfile.TemporaryDirectory() as wt_tmp:
                wt_path = pathlib.Path(wt_tmp) / "wt"
                _run(
                    ["git", "worktree", "add", str(wt_path), "worktree-and-merged"],
                    root,
                )

                prs = [
                    {
                        "number": 10,
                        "headRefName": "squash-landed",
                        "state": "MERGED",
                        "baseRefName": "main",
                        "headRefOid": squash_tip,
                    },
                    {
                        "number": 11,
                        "headRefName": "open-feature",
                        "state": "OPEN",
                        "baseRefName": "main",
                        "headRefOid": open_pr_tip,
                    },
                ]
                git_runner = branch_hygiene.default_git_runner(str(root))
                gh_runner = self._stub_gh_runner(prs)

                infos = branch_hygiene.survey_local_branches(
                    git_runner=git_runner, gh_runner=gh_runner, project_root=str(root)
                )

                by_name = {info.name: info for info in infos}
                self.assertEqual(
                    by_name["main"].branch_class, branch_hygiene.BranchClass.DEFAULT
                )
                self.assertEqual(
                    by_name["stale-merged"].branch_class,
                    branch_hygiene.BranchClass.MERGED_OR_EMPTY,
                )
                self.assertEqual(
                    by_name["squash-landed"].branch_class,
                    branch_hygiene.BranchClass.SQUASH_MERGED,
                )
                self.assertEqual(
                    by_name["open-feature"].branch_class,
                    branch_hygiene.BranchClass.OPEN_PR,
                )
                self.assertEqual(
                    by_name["unclaimed-work"].branch_class,
                    branch_hygiene.BranchClass.UNIQUE_WORK,
                )
                self.assertEqual(
                    by_name["never-pushed"].branch_class,
                    branch_hygiene.BranchClass.REVIEW_FIRST,
                )
                # The precedence case: an ancestor of main AND checked
                # out in a worktree must land in_worktree, not
                # merged_or_empty -- proving worktree status is checked
                # before mergedness, not merely that it *could* also be
                # merged_or_empty.
                self.assertEqual(
                    by_name["worktree-and-merged"].branch_class,
                    branch_hygiene.BranchClass.IN_WORKTREE,
                )

                # None of the delete-eligible-in-principle branches
                # that are also protected classes ever carry a delete
                # flag.
                for name in ("main", "open-feature", "worktree-and-merged"):
                    self.assertIsNone(by_name[name].delete_flag)

    def test_survey_excludes_default_branch_from_delete_output_even_when_checked_out(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            # Check out a feature branch, making "main" an ancestor of
            # HEAD -- the exact scenario the review comments flagged.
            _run(["git", "checkout", "-q", "-b", "feature"], root)

            git_runner = branch_hygiene.default_git_runner(str(root))
            gh_runner = self._stub_gh_runner([])
            infos = branch_hygiene.survey_local_branches(
                git_runner=git_runner, gh_runner=gh_runner, project_root=str(root)
            )
            by_name = {info.name: info for info in infos}
            self.assertEqual(
                by_name["main"].branch_class, branch_hygiene.BranchClass.DEFAULT
            )
            content = branch_hygiene.render_delete_commands_file(infos)
            self.assertNotIn("main", content)

    def test_survey_handles_hostile_refname_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            hostile = "weird/$(touch-PWN)"
            _make_branch(root, hostile)

            git_runner = branch_hygiene.default_git_runner(str(root))
            gh_runner = self._stub_gh_runner([])
            infos = branch_hygiene.survey_local_branches(
                git_runner=git_runner, gh_runner=gh_runner, project_root=str(root)
            )
            by_name = {info.name: info for info in infos}
            self.assertIn(hostile, by_name)
            self.assertEqual(
                by_name[hostile].branch_class,
                branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            )
            content = branch_hygiene.render_delete_commands_file(infos)
            quoted = branch_hygiene.quote_branch_name(hostile)
            self.assertIn(quoted, content)
            # The unquoted literal must never appear unescaped as a bare
            # shell word -- only inside its quoted form.
            for line in content.splitlines():
                if hostile in line:
                    self.assertIn(quoted, line)


class OnRemoteAndTipGuardRealGitTest(unittest.TestCase):
    def _commit(self, root: pathlib.Path, branch: str, name: str) -> str:
        _run(["git", "checkout", "-q", branch], root)
        (root / name).write_text(name)
        _run(["git", "add", "-A"], root)
        _run(["git", "commit", "-q", "-m", name], root)
        tip = _run(["git", "rev-parse", "HEAD"], root).stdout.strip()
        _run(["git", "checkout", "-q", "main"], root)
        return tip

    def test_tracking_main_is_not_evidence_of_a_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            _run(["git", "branch", "--track", "tracks", "origin/main"], root)
            local_tip = self._commit(root, "tracks", "t.txt")
            git_runner = branch_hygiene.default_git_runner(str(root))
            self.assertFalse(branch_hygiene._is_on_a_remote(git_runner, local_tip))
            _run(["git", "push", "-q", "origin", "tracks"], root)
            self.assertTrue(branch_hygiene._is_on_a_remote(git_runner, local_tip))

    def test_generated_capital_d_line_runs_only_for_an_unmoved_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            name = "weird/$(touch-PWN);x"
            _make_branch(root, name)
            surveyed = self._commit(root, name, "a.log")
            info = branch_hygiene.BranchInfo(
                name=name,
                branch_class=branch_hygiene.BranchClass.SQUASH_MERGED,
                reason="r",
                on_remote=False,
                tip=surveyed,
            )
            line = branch_hygiene.render_delete_command(info)
            assert line is not None
            self._commit(root, name, "b.log")
            # A shell function stands in for `git branch`, so the line's
            # guard runs for real but nothing is ever deleted.
            intercept = (
                'git() { if [ "$1" = branch ]; then echo "would run: $*"; '
                'else command git "$@"; fi; }; '
            )
            skipped = _run(["sh", "-c", intercept + line], root)
            self.assertIn("moved since the survey", skipped.stderr)
            self.assertNotIn("would run", skipped.stdout)
            _run(["git", "update-ref", f"refs/heads/{name}", surveyed], root)
            unmoved = _run(["sh", "-c", intercept + line], root)
            self.assertEqual(unmoved.stdout, f"would run: branch -D -- {name}\n")
            _run(["git", "rev-parse", "--verify", f"refs/heads/{name}"], root)
            self.assertFalse((root / "touch-PWN").exists())

    def test_same_named_tag_does_not_change_the_tip_lookup(self) -> None:
        # A bare "release" resolves to the tag when both exist; the
        # survey must read the branch's own tip.
        with tempfile.TemporaryDirectory() as tmp:
            root = _init_repo_with_origin(pathlib.Path(tmp))
            _make_branch(root, "release")
            _run(["git", "checkout", "-q", "release"], root)
            (root / "r.txt").write_text("r\n")
            _run(["git", "add", "-A"], root)
            _run(["git", "commit", "-q", "-m", "branch work"], root)
            branch_tip = _run(
                ["git", "rev-parse", "refs/heads/release"], root
            ).stdout.strip()
            _run(["git", "checkout", "-q", "main"], root)
            _run(["git", "tag", "release", "main"], root)
            git_runner = branch_hygiene.default_git_runner(str(root))
            by_name = {
                b.name: b for b in branch_hygiene.list_local_branches(git_runner)
            }
            self.assertEqual(by_name["release"].tip, branch_tip)
            self.assertFalse(
                branch_hygiene._is_ancestor_of_default(git_runner, "release", "main")
            )


if __name__ == "__main__":
    unittest.main()

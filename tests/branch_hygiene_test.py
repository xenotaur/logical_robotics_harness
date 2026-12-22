import shlex
import subprocess
import unittest

from lrh import branch_hygiene


class QuoteAndRenderTest(unittest.TestCase):
    def test_quote_round_trips_a_plain_name(self) -> None:
        quoted = branch_hygiene.quote_branch_name("feature/thing")
        self.assertEqual(shlex.split(quoted), ["feature/thing"])

    def test_quote_neutralizes_shell_metacharacters(self) -> None:
        hostile = "$(touch PWN)"
        quoted = branch_hygiene.quote_branch_name(hostile)
        # Round-tripping through shlex.split must reproduce the exact
        # original string as a single argument -- proof the shell cannot
        # execute the substitution when this text is interpolated into a
        # command line and run by a POSIX shell.
        self.assertEqual(shlex.split(quoted), [hostile])
        self.assertNotEqual(quoted, hostile)

    def test_quote_neutralizes_semicolon_injection(self) -> None:
        hostile = "foo;echo PWN"
        quoted = branch_hygiene.quote_branch_name(hostile)
        self.assertEqual(shlex.split(quoted), [hostile])

    def test_render_delete_command_uses_option_terminator(self) -> None:
        info = branch_hygiene.BranchInfo(
            name="-rf",
            branch_class=branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            reason="ancestor",
            on_remote=True,
        )
        command = branch_hygiene.render_delete_command(info)
        self.assertIsNotNone(command)
        assert command is not None
        self.assertIn(" -- ", command)
        self.assertTrue(command.startswith("git branch -d -- "))

    def test_render_delete_command_none_for_report_only_class(self) -> None:
        info = branch_hygiene.BranchInfo(
            name="wip",
            branch_class=branch_hygiene.BranchClass.REVIEW_FIRST,
            reason="ambiguous",
            on_remote=False,
        )
        self.assertIsNone(branch_hygiene.render_delete_command(info))

    def test_squash_merged_uses_capital_d(self) -> None:
        info = branch_hygiene.BranchInfo(
            name="squashed",
            branch_class=branch_hygiene.BranchClass.SQUASH_MERGED,
            reason="tip matches merged PR head",
            on_remote=True,
            merged_pr_number=42,
        )
        command = branch_hygiene.render_delete_command(info)
        assert command is not None
        self.assertIn("then git branch -D -- ", command)


class ClassifyBranchPrecedenceTest(unittest.TestCase):
    def _classify(self, **overrides: object) -> branch_hygiene.BranchInfo:
        defaults: dict[str, object] = dict(
            name="b",
            is_default=False,
            in_worktree=False,
            is_ancestor_of_default=False,
            on_remote=True,
            tip="deadbeef",
            prs=(),
            default_branch="main",
        )
        defaults.update(overrides)
        return branch_hygiene.classify_branch(**defaults)  # type: ignore[arg-type]

    def test_default_branch_always_wins(self) -> None:
        # Even when every other signal says "delete me," is_default wins.
        info = self._classify(
            is_default=True,
            in_worktree=True,
            is_ancestor_of_default=True,
        )
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.DEFAULT)
        self.assertIsNone(info.delete_flag)

    def test_in_worktree_beats_merged_or_empty(self) -> None:
        info = self._classify(in_worktree=True, is_ancestor_of_default=True)
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.IN_WORKTREE)
        self.assertIsNone(info.delete_flag)

    def test_in_worktree_beats_squash_merged(self) -> None:
        pr = branch_hygiene._PrRecord(
            number=1, state="MERGED", head_ref_oid="deadbeef", base_ref_name="main"
        )
        info = self._classify(in_worktree=True, prs=(pr,))
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.IN_WORKTREE)

    def test_open_pr_beats_merged_or_empty(self) -> None:
        pr = branch_hygiene._PrRecord(
            number=2, state="OPEN", head_ref_oid="other", base_ref_name="main"
        )
        info = self._classify(is_ancestor_of_default=True, prs=(pr,))
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.OPEN_PR)
        self.assertEqual(info.open_pr_numbers, (2,))

    def test_merged_or_empty(self) -> None:
        info = self._classify(is_ancestor_of_default=True)
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.MERGED_OR_EMPTY)
        self.assertEqual(info.delete_flag, "-d")

    def test_squash_merged_requires_tip_match(self) -> None:
        pr = branch_hygiene._PrRecord(
            number=3, state="MERGED", head_ref_oid="deadbeef", base_ref_name="main"
        )
        info = self._classify(tip="deadbeef", prs=(pr,))
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.SQUASH_MERGED)
        self.assertEqual(info.delete_flag, "-D")
        self.assertEqual(info.merged_pr_number, 3)

    def test_merged_pr_with_different_tip_does_not_match(self) -> None:
        pr = branch_hygiene._PrRecord(
            number=3, state="MERGED", head_ref_oid="unrelated", base_ref_name="main"
        )
        info = self._classify(tip="deadbeef", prs=(pr,), on_remote=True)
        # No ancestor, no tip match, has upstream, has PR history (closed
        # analog via non-matching merged record) -> review-first, not a
        # guessed delete.
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.REVIEW_FIRST)
        self.assertIsNone(info.delete_flag)

    def test_never_pushed_no_pr_is_review_first(self) -> None:
        info = self._classify(on_remote=False)
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.REVIEW_FIRST)
        self.assertIsNone(info.delete_flag)

    def test_pushed_no_pr_history_is_unique_work(self) -> None:
        info = self._classify(on_remote=True, prs=())
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.UNIQUE_WORK)
        self.assertIsNone(info.delete_flag)


class RenderDeleteCommandsFileTest(unittest.TestCase):
    def test_default_branch_never_appears_at_all(self) -> None:
        default_info = branch_hygiene.BranchInfo(
            name="main",
            branch_class=branch_hygiene.BranchClass.DEFAULT,
            reason="default",
            on_remote=True,
        )
        other = branch_hygiene.BranchInfo(
            name="stale",
            branch_class=branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            reason="ancestor",
            on_remote=True,
        )
        content = branch_hygiene.render_delete_commands_file([default_info, other])
        self.assertNotIn("main", content)
        self.assertIn("git branch -d -- stale", content)

    def test_default_branch_excluded_even_when_checked_out(self) -> None:
        # Simulates the exact scenario the review comments flagged: a
        # feature branch is checked out, so the default branch is an
        # ancestor of HEAD -- but classify_branch already assigns it
        # BranchClass.DEFAULT (is_default short-circuits everything
        # else), so it can never reach this renderer as merged_or_empty
        # in the first place. This test locks that contract at the
        # rendering layer too.
        default_info = branch_hygiene.BranchInfo(
            name="main",
            branch_class=branch_hygiene.BranchClass.DEFAULT,
            reason="discovered repository default branch; never delete-eligible",
            on_remote=True,
        )
        content = branch_hygiene.render_delete_commands_file([default_info])
        self.assertNotIn("git branch -d", content)
        self.assertNotIn("git branch -D", content)
        self.assertNotIn("main", content)

    def test_review_first_is_commented_out(self) -> None:
        info = branch_hygiene.BranchInfo(
            name="wip",
            branch_class=branch_hygiene.BranchClass.REVIEW_FIRST,
            reason="ambiguous",
            on_remote=False,
        )
        content = branch_hygiene.render_delete_commands_file([info])
        self.assertIn("# git branch -d -- wip", content)

    def test_hostile_refname_is_quoted_in_generated_file(self) -> None:
        hostile = "$(touch PWN)"
        info = branch_hygiene.BranchInfo(
            name=hostile,
            branch_class=branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            reason="ancestor",
            on_remote=True,
        )
        content = branch_hygiene.render_delete_commands_file([info])
        self.assertNotIn(f" {hostile} ", content)
        quoted = branch_hygiene.quote_branch_name(hostile)
        self.assertIn(quoted, content)


class AncestorCheckErrorHandlingTest(unittest.TestCase):
    def test_real_ancestor_check_failure_raises_not_silently_false(self) -> None:
        # A stale/missing origin/<default> ref (or any other real git
        # failure) must not be silently treated as "not an ancestor" --
        # that would let the survey fall through into a delete-eligible
        # classification instead of the module's own documented
        # fail-loudly contract.
        def failing_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(
                args=args, returncode=128, stdout="", stderr="fatal: bad revision"
            )

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene._is_ancestor_of_default(failing_runner, "feature", "main")

    def test_exit_1_is_a_legitimate_not_ancestor_result(self) -> None:
        def not_ancestor_runner(
            args: list[str],
        ) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(
                args=args, returncode=1, stdout="", stderr=""
            )

        self.assertFalse(
            branch_hygiene._is_ancestor_of_default(
                not_ancestor_runner, "feature", "main"
            )
        )

    def test_exit_0_is_a_legitimate_ancestor_result(self) -> None:
        def ancestor_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(
                args=args, returncode=0, stdout="", stderr=""
            )

        self.assertTrue(
            branch_hygiene._is_ancestor_of_default(ancestor_runner, "feature", "main")
        )


def _completed(
    returncode: int = 0, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=[], returncode=returncode, stdout=stdout, stderr=stderr
    )


class ListLocalBranchesParsingTest(unittest.TestCase):
    """Fake-runner coverage; no real repository or remote involved."""

    def test_reports_tip_and_upstream_presence_per_branch(self) -> None:
        calls: list[list[str]] = []

        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return _completed(stdout=("main\taaaa\n" "local-only\tbbbb\n"))

        branches = branch_hygiene.list_local_branches(runner)
        self.assertEqual(
            branches,
            (
                branch_hygiene.LocalBranch("main", "aaaa"),
                branch_hygiene.LocalBranch("local-only", "bbbb"),
            ),
        )
        # One call supplies both fields, scoped to local branches.
        self.assertEqual(len(calls), 1)
        self.assertIn("refs/heads", calls[0])
        self.assertTrue(any("%(refname:lstrip=2)" in arg for arg in calls[0]))
        self.assertFalse(any("%(refname:short)" in arg for arg in calls[0]))

    def test_malformed_line_raises_instead_of_guessing(self) -> None:
        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return _completed(stdout="a\tb\tc\n")

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.list_local_branches(runner)

    def test_git_failure_raises(self) -> None:
        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return _completed(returncode=128, stderr="fatal: not a git repository")

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.list_local_branches(runner)


class LineSeparatorInBranchNameTest(unittest.TestCase):
    def test_u2028_stays_part_of_the_name(self) -> None:
        name = "odd\u2028name\u2028"
        fake = _FakeGit(branches=((name, "t", ""),), worktree_branches=(name,))
        self.assertEqual(
            [b.name for b in branch_hygiene.list_local_branches(fake)], [name]
        )
        self.assertEqual(
            branch_hygiene.discover_worktree_branches(fake), frozenset({name})
        )


class AncestorCheckUsesQualifiedRefsTest(unittest.TestCase):
    def test_refs_are_fully_qualified(self) -> None:
        # A bare "release" is ambiguous when a tag has the same name, and
        # a bare "origin/main" can name a local branch of that name.
        seen: list[list[str]] = []

        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            seen.append(args)
            return _completed(returncode=0)

        self.assertTrue(
            branch_hygiene._is_ancestor_of_default(runner, "release", "main")
        )
        self.assertEqual(
            seen[0],
            [
                "merge-base",
                "--is-ancestor",
                "refs/heads/release",
                "refs/remotes/origin/main",
            ],
        )


class MarkdownEscapingTest(unittest.TestCase):
    def test_pipe_in_branch_name_does_not_break_the_table(self) -> None:
        info = branch_hygiene.BranchInfo(
            name="weird|name",
            branch_class=branch_hygiene.BranchClass.REVIEW_FIRST,
            reason="ambiguous",
            on_remote=False,
        )
        report = branch_hygiene.render_report_markdown([info])
        # Exactly one data row: 4 columns means 5 unescaped pipes
        # (leading + 4 separators). A raw "|" from the branch name
        # would add a spurious 6th, corrupting the column count.
        data_row = [
            line for line in report.splitlines() if line.startswith("| review_first")
        ][0]
        self.assertEqual(data_row.count("|") - data_row.count("\\|"), 5)
        self.assertIn("weird\\|name", report)

    def test_backtick_in_branch_name_does_not_break_the_code_span(self) -> None:
        for name, cell in (
            ("weird`name", "``weird`name``"),
            ("a``b", "```a``b```"),
            ("`edge", "`` `edge ``"),
        ):
            with self.subTest(name=name):
                info = branch_hygiene.BranchInfo(
                    name=name,
                    branch_class=branch_hygiene.BranchClass.REVIEW_FIRST,
                    reason="ambiguous",
                    on_remote=False,
                )
                report = branch_hygiene.render_report_markdown([info])
                self.assertIn(f"| review_first | {cell} |", report)


class _FakeGit:
    """Scripted stand-in for the injectable git runner.

    Only the four read-only verbs the survey is allowed to use are
    scripted; any other call raises, so a test that completes also proves
    the survey issued nothing that could modify a branch or ref.
    """

    READ_ONLY_VERBS = frozenset(
        {"symbolic-ref", "worktree", "for-each-ref", "merge-base"}
    )

    def __init__(
        self,
        *,
        default: str = "main",
        branches: tuple[tuple[str, str, str], ...] = (),
        worktree_branches: tuple[str, ...] = (),
        ancestors: frozenset[str] = frozenset(),
    ) -> None:
        self.default = default
        self.branches = branches  # (name, tip, remote-ref-or-empty)
        self.worktree_branches = worktree_branches
        self.ancestors = ancestors
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(args))
        verb = args[0]
        if verb not in self.READ_ONLY_VERBS:
            raise AssertionError(f"unexpected git call: {args}")
        if verb == "symbolic-ref":
            return _completed(stdout=f"refs/remotes/origin/{self.default}\n")
        if verb == "worktree":
            blocks = ["worktree /w/detached\nHEAD cccc\ndetached\n"]
            blocks += [
                f"worktree /w/{i}\nHEAD aaaa\nbranch refs/heads/{name}\n"
                for i, name in enumerate(self.worktree_branches)
            ]
            return _completed(stdout="\n".join(blocks))
        if verb == "for-each-ref":
            if "--contains" in args:
                tip = args[args.index("--contains") + 1]
                refs = [r for _, t, r in self.branches if t == tip and r]
                return _completed(stdout="".join(f"{r}\n" for r in refs))
            return _completed(
                stdout="".join(f"{n}\t{t}\n" for n, t, _ in self.branches)
            )
        # merge-base --is-ancestor refs/heads/<name> refs/remotes/origin/<default>
        branch_ref = args[2]
        name = branch_ref[len("refs/heads/") :]
        return _completed(returncode=0 if name in self.ancestors else 1)


def _gh_returning(payload: object) -> branch_hygiene.GhRunner:
    def runner(argv: list[str]) -> object:
        assert argv[:2] == ["pr", "list"], argv
        return payload

    return runner


class DiscoveryParsingTest(unittest.TestCase):
    def test_default_branch_is_read_from_origin_head(self) -> None:
        for default in ("main", "trunk", "release/1.x"):
            with self.subTest(default=default):
                fake = _FakeGit(default=default)
                self.assertEqual(branch_hygiene.discover_default_branch(fake), default)

    def test_unexpected_symbolic_ref_target_raises(self) -> None:
        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return _completed(stdout="refs/heads/main\n")

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.discover_default_branch(runner)

    def test_missing_origin_head_raises_instead_of_guessing(self) -> None:
        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return _completed(
                returncode=128,
                stderr="fatal: ref refs/remotes/origin/HEAD is not a symbolic ref",
            )

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.discover_default_branch(runner)

    def test_git_not_installed_is_reported_not_a_traceback(self) -> None:
        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            raise FileNotFoundError("git")

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.discover_default_branch(runner)

    def test_worktree_branches_ignore_detached_and_include_nested_names(self) -> None:
        fake = _FakeGit(worktree_branches=("main", "feature/nested/name"))
        self.assertEqual(
            branch_hygiene.discover_worktree_branches(fake),
            frozenset({"main", "feature/nested/name"}),
        )


class SurveyWithFakeGitTest(unittest.TestCase):
    def _survey(
        self, fake: _FakeGit, prs: object = ()
    ) -> dict[str, branch_hygiene.BranchInfo]:
        infos = branch_hygiene.survey_local_branches(
            git_runner=fake, gh_runner=_gh_returning(list(prs))  # type: ignore[arg-type]
        )
        return {info.name: info for info in infos}

    def _pr(
        self, number: int, branch: str, state: str, oid: str, base: str = "main"
    ) -> dict[str, object]:
        return {
            "baseRefName": base,
            "number": number,
            "headRefName": branch,
            "state": state,
            "headRefOid": oid,
        }

    def _scenario(self) -> tuple[_FakeGit, list[dict[str, object]]]:
        fake = _FakeGit(
            branches=(
                ("main", "t-main", "refs/remotes/origin/main"),
                ("stale-merged", "t-stale", "refs/remotes/origin/stale-merged"),
                ("squash-landed", "t-squash", "refs/remotes/origin/squash-landed"),
                ("open-feature", "t-open", "refs/remotes/origin/open-feature"),
                ("unclaimed-work", "t-unclaimed", "refs/remotes/origin/unclaimed-work"),
                ("never-pushed", "t-never", ""),
                ("worktree-and-merged", "t-wt", ""),
            ),
            worktree_branches=("main", "worktree-and-merged"),
            ancestors=frozenset({"stale-merged", "worktree-and-merged", "main"}),
        )
        prs = [
            self._pr(10, "squash-landed", "MERGED", "t-squash"),
            self._pr(11, "open-feature", "OPEN", "t-open"),
        ]
        return fake, prs

    def test_every_class_is_assigned_by_documented_precedence(self) -> None:
        fake, prs = self._scenario()
        by_name = self._survey(fake, prs)
        expected = {
            "main": branch_hygiene.BranchClass.DEFAULT,
            "stale-merged": branch_hygiene.BranchClass.MERGED_OR_EMPTY,
            "squash-landed": branch_hygiene.BranchClass.SQUASH_MERGED,
            "open-feature": branch_hygiene.BranchClass.OPEN_PR,
            "unclaimed-work": branch_hygiene.BranchClass.UNIQUE_WORK,
            "never-pushed": branch_hygiene.BranchClass.REVIEW_FIRST,
            # An ancestor of main AND checked out in a worktree: the
            # worktree check must win over mergedness.
            "worktree-and-merged": branch_hygiene.BranchClass.IN_WORKTREE,
        }
        self.assertEqual({n: i.branch_class for n, i in by_name.items()}, expected)
        for name in ("main", "open-feature", "worktree-and-merged"):
            self.assertIsNone(by_name[name].delete_flag)

    def test_merge_into_a_non_default_branch_is_not_delete_eligible(self) -> None:
        fake, _ = self._scenario()
        prs = [self._pr(12, "squash-landed", "MERGED", "t-squash", "parent")]
        info = self._survey(fake, prs)["squash-landed"]
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.REVIEW_FIRST)
        self.assertIsNone(info.delete_flag)
        self.assertIn("merged into parent", info.reason)

    def test_configured_upstream_without_the_commits_is_not_pushed(self) -> None:
        # Tracks origin/main but its own commit is on no remote ref.
        fake = _FakeGit(branches=(("tracks-main", "t-local", ""),))
        info = self._survey(fake)["tracks-main"]
        self.assertEqual(info.branch_class, branch_hygiene.BranchClass.REVIEW_FIRST)
        self.assertNotIn("pushed, ahead", info.reason)

    def test_capital_d_line_is_guarded_by_the_surveyed_tip(self) -> None:
        fake, prs = self._scenario()
        infos = branch_hygiene.survey_local_branches(
            git_runner=fake, gh_runner=_gh_returning(prs)
        )
        line = next(
            x
            for x in branch_hygiene.render_delete_commands_file(infos).splitlines()
            if "git branch -D" in x
        )
        self.assertIn('refs/heads/squash-landed)" = t-squash ]; then', line)

    def test_survey_issues_only_read_only_git_calls(self) -> None:
        fake, prs = self._scenario()
        self._survey(fake, prs)
        self.assertTrue(fake.calls)
        self.assertLessEqual({call[0] for call in fake.calls}, _FakeGit.READ_ONLY_VERBS)

    def test_default_branch_never_gets_an_ancestry_check_or_a_delete_line(self) -> None:
        # The default branch is an ancestor of itself and of any feature
        # branch checked out at survey time -- the exact situation that
        # made an unguarded "merged or empty" test recommend deleting it.
        fake, prs = self._scenario()
        infos = branch_hygiene.survey_local_branches(
            git_runner=fake, gh_runner=_gh_returning(prs)
        )
        checked = [c[2] for c in fake.calls if c[0] == "merge-base"]
        self.assertNotIn("refs/heads/main", checked)
        content = branch_hygiene.render_delete_commands_file(infos)
        self.assertNotIn("main", content)
        self.assertIn("git branch -d -- stale-merged", content)
        self.assertIn("git branch -D -- squash-landed", content)

    def test_hostile_refname_reaches_git_unquoted_and_the_file_quoted(self) -> None:
        hostile = "weird/$(touch-PWN);x"
        fake = _FakeGit(
            branches=(
                ("main", "t-main", "refs/remotes/origin/main"),
                (hostile, "t-h", "refs/remotes/origin/x"),
            ),
            ancestors=frozenset({hostile}),
        )
        infos = branch_hygiene.survey_local_branches(
            git_runner=fake, gh_runner=_gh_returning([])
        )
        by_name = {i.name: i for i in infos}
        self.assertEqual(
            by_name[hostile].branch_class, branch_hygiene.BranchClass.MERGED_OR_EMPTY
        )
        # argv elements are passed to git as-is: no shell is involved.
        self.assertIn(
            f"refs/heads/{hostile}", [c[2] for c in fake.calls if c[0] == "merge-base"]
        )
        content = branch_hygiene.render_delete_commands_file(infos)
        quoted = branch_hygiene.quote_branch_name(hostile)
        self.assertEqual(
            [line for line in content.splitlines() if hostile in line],
            [
                f"git branch -d -- {quoted}"
                "  # an ancestor of the default branch; nothing unique"
            ],
        )

    def test_gh_failure_raises_instead_of_classifying_without_pr_data(self) -> None:
        def failing_gh(argv: list[str]) -> object:
            raise RuntimeError("gh: authentication required")

        with self.assertRaises(branch_hygiene.BranchHygieneError):
            branch_hygiene.survey_local_branches(
                git_runner=_FakeGit(branches=()), gh_runner=failing_gh
            )

    def test_malformed_gh_payload_raises(self) -> None:
        for payload in ({"not": "a list"}, ["not-an-object"], [{"number": 1}]):
            with self.subTest(payload=payload):
                with self.assertRaises(branch_hygiene.BranchHygieneError):
                    branch_hygiene.survey_local_branches(
                        git_runner=_FakeGit(branches=()),
                        gh_runner=_gh_returning(payload),
                    )


if __name__ == "__main__":
    unittest.main()

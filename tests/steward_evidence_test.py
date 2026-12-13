import json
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


def _git(cwd: pathlib.Path, *args: str) -> str:
    env = dict(os.environ, **_GIT_ENV)
    result = subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout.strip()


def _pr(repo, number, head, *, state="MERGED", merge=None, head_oid=None):
    return {
        "number": number,
        "url": f"https://github.com/{repo}/pull/{number}",
        "state": state,
        "mergedAt": "2026-12-11T00:00:00Z" if state == "MERGED" else None,
        "mergeCommit": {"oid": merge} if merge else None,
        "baseRefName": "main",
        "headRefName": head,
        "headRefOid": head_oid,
    }


class FakeGh:
    """Stands in for gh: PRs keyed by repository, calls recorded."""

    def __init__(self, prs=None, *, ignore_repo=False, error=None):
        self.prs = prs or {}
        self.ignore_repo = ignore_repo
        self.error = error
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        if self.error:
            raise RuntimeError(self.error)
        if argv[:2] == ["pr", "list"]:
            repo = argv[argv.index("--repo") + 1]
            head = argv[argv.index("--head") + 1]
            pool = (
                [p for prs in self.prs.values() for p in prs]
                if self.ignore_repo
                else self.prs.get(repo, [])
            )
            return [p for p in pool if p["headRefName"] == head]
        if argv[:2] == ["pr", "view"]:
            for prs in self.prs.values():
                for pr in prs:
                    if pr["url"] == argv[2]:
                        return pr
            raise RuntimeError("gh command failed (command): no pull request found")
        raise AssertionError(f"unexpected gh call {argv}")


class RepoFixture:
    """A local repository whose origin URL is GitHub-shaped but never contacted.

    Unit tests do not use a Git remote (AGENTS.md testing policy): "publishing"
    a branch writes its ``refs/remotes/origin/*`` ref directly. Real fetches
    are covered in ``tests/smoke/steward_evidence_smoke.py``.
    """

    def __init__(self, root: pathlib.Path, repo: str, *, lrh_project=True):
        self.repo = repo
        self.work = root / repo.replace("/", "_")
        _git(root, "init", "-q", "-b", "main", str(self.work))
        _git(self.work, "remote", "add", "origin", f"https://github.com/{repo}.git")
        (self.work / "README.md").write_text("base\n")
        if lrh_project:
            records = self.work / "project" / "executions" / "AD_HOC"
            records.mkdir(parents=True)
            (records / "a_seven.md").write_text(
                f"---\nstatus: landed\npr: https://github.com/{repo}/pull/7\n---\n"
            )
            (records / "b_seventy.md").write_text(
                f"---\nstatus: in_progress\npr: https://github.com/{repo}/pull/70\n---\n"
            )
            (records / "c_seven_review.md").write_text(
                f"---\nstatus: 'in_progress'\npr: \"https://github.com/{repo}/pull/7\"\n---\n"
            )
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-q", "-m", "base")
        self.publish("main")
        _git(
            self.work,
            "symbolic-ref",
            "refs/remotes/origin/HEAD",
            "refs/remotes/origin/main",
        )

    def publish(self, branch: str, source: str | None = None) -> None:
        """Point origin/<branch> at a local commit, as if origin had it."""
        _git(
            self.work,
            "update-ref",
            f"refs/remotes/origin/{branch}",
            source or f"refs/heads/{branch}",
        )

    def commit(self, name: str, text: str) -> str:
        (self.work / name).write_text(text)
        _git(self.work, "add", name)
        _git(self.work, "commit", "-q", "-m", name)
        return _git(self.work, "rev-parse", "HEAD")

    def feature_branch(self, branch="feat", commits=2) -> str:
        _git(self.work, "checkout", "-q", "-b", branch, "main")
        for index in range(commits):
            self.commit(f"{branch}{index}.txt", f"{branch} {index}\n")
        self.publish(branch)
        return _git(self.work, "rev-parse", "HEAD")

    def squash_into(self, target: str, branch="feat") -> str:
        _git(self.work, "checkout", "-q", target)
        _git(self.work, "merge", "-q", "--squash", branch)
        _git(self.work, "commit", "-q", "-m", f"squash {branch}")
        self.publish(target)
        oid = _git(self.work, "rev-parse", "HEAD")
        _git(self.work, "checkout", "-q", branch)
        return oid


class EvidenceTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.lrh = RepoFixture(self.root, "o/lrh")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def collect(self, gh, *, branch="feat", folder=None, fetch=False, **kwargs):
        request = steward_evidence.EvidenceRequest(
            folder=str(folder or self.lrh.work), branch=branch, **kwargs
        )
        return steward_evidence.collect(request, fetch=fetch, gh=gh)


class ParsingTest(unittest.TestCase):
    def test_parse_github_remote(self) -> None:
        for url in (
            "https://github.com/o/r.git",
            "https://github.com/o/r",
            "https://user@github.com/o/r.git",
            "git@github.com:o/r.git",
            "ssh://git@github.com/o/r.git",
        ):
            self.assertEqual(steward_evidence.parse_github_remote(url), "o/r", url)
        self.assertIsNone(steward_evidence.parse_github_remote("/srv/r.git"))
        self.assertIsNone(
            steward_evidence.parse_github_remote("https://gitlab.com/o/r.git")
        )

    def test_load_requests_validates_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "in.json"
            path.write_text(
                json.dumps([{"session_id": "s1", "folder": "/x", "branch": "b"}])
            )
            requests = steward_evidence.load_requests(path)
            self.assertEqual(requests[0].session_id, "s1")
            for bad in (
                "{}",
                "[1]",
                '[{"folder": "/x"}]',
                '[{"folder": "/x", "branch": "b", "repository": "nope"}]',
                "not json",
            ):
                path.write_text(bad)
                with self.assertRaises(steward_evidence.EvidenceError, msg=bad):
                    steward_evidence.load_requests(path)
            with self.assertRaises(steward_evidence.EvidenceError):
                steward_evidence.load_requests(pathlib.Path(tmp) / "missing.json")
            with self.assertRaises(steward_evidence.EvidenceError):
                steward_evidence.load_requests("~nosuchuser_x/in.json")


class FolderAndRepositoryTest(EvidenceTestBase):
    def test_missing_folder_and_non_git_folder_are_statuses(self) -> None:
        missing = self.collect(FakeGh(), folder=self.root / "gone")
        self.assertEqual(missing["folder_status"], "folder_missing")
        self.assertEqual(missing["pr"]["status"], "not_checked")
        self.assertEqual(missing["worktree"]["status"], "not_checked")
        plain = self.root / "plain"
        plain.mkdir()
        result = self.collect(FakeGh(), folder=plain)
        self.assertEqual(result["folder_status"], "not_a_git_repo")
        self.assertEqual(result["errors"], [])

    def test_repository_override_supplies_repo_for_missing_folder(self) -> None:
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        result = self.collect(gh, folder=self.root / "gone", repository="o/lrh")
        self.assertEqual(result["repository"]["name"], "o/lrh")
        self.assertEqual(result["pr"]["status"], "matched")

    def test_repository_override_mismatch_is_reported(self) -> None:
        self.lrh.feature_branch()
        result = self.collect(FakeGh(), repository="o/other")
        repository = result["repository"]
        self.assertEqual(repository["name"], "o/other")
        self.assertEqual(repository["folder_repository"], "o/lrh")
        self.assertTrue(repository["mismatch"])

    def test_non_github_origin_is_not_guessed(self) -> None:
        _git(self.lrh.work, "remote", "set-url", "origin", "/srv/git/lrh.git")
        self.lrh.feature_branch()
        gh = FakeGh()
        result = self.collect(gh)
        self.assertEqual(result["repository"]["origin_status"], "non_github_remote")
        self.assertEqual(result["pr"]["status"], "not_checked")
        self.assertEqual(gh.calls, [])


class PrMatchingTest(EvidenceTestBase):
    def test_same_number_in_another_repository_never_matches(self) -> None:
        self.lrh.feature_branch()
        lcats_pr = _pr("o/lcats", 502, "feat", state="MERGED", merge="a" * 40)
        gh = FakeGh({"o/lcats": [lcats_pr]})
        result = self.collect(gh)
        self.assertEqual(result["pr"]["status"], "no_pr")
        self.assertEqual(result["pr"]["searched_repository"], "o/lrh")
        self.assertIn("o/lrh", gh.calls[0])
        # Even if gh ignored --repo, a PR from another repository is dropped.
        leaky = FakeGh({"o/lcats": [lcats_pr]}, ignore_repo=True)
        result = self.collect(leaky)
        self.assertEqual(result["pr"]["status"], "no_pr")
        self.assertEqual(result["errors"][0]["category"], "repository_redirect")

    def test_explicit_pr_from_another_repository_is_refused(self) -> None:
        self.lrh.feature_branch()
        gh = FakeGh({"o/lcats": [_pr("o/lcats", 502, "feat")]})
        result = self.collect(gh, pr="https://github.com/o/lcats/pull/502")
        self.assertEqual(result["pr"]["status"], "refused")
        self.assertEqual(result["pr"]["reason"], "pr_repository_mismatch")
        self.assertEqual(gh.calls, [])

    def test_explicit_pr_redirected_to_another_repository_is_refused(self) -> None:
        self.lrh.feature_branch()
        moved = _pr("o/renamed", 7, "feat", state="OPEN")
        requested = "https://github.com/o/lrh/pull/7"

        def redirecting(argv):
            self.assertEqual(argv[:3], ["pr", "view", requested])
            return moved

        result = self.collect(redirecting, pr=requested)
        self.assertEqual(result["pr"]["status"], "refused")
        self.assertEqual(result["pr"]["reason"], "pr_repository_mismatch")
        self.assertEqual(result["errors"][0]["category"], "repository_redirect")
        self.assertEqual(result["records"]["status"], "no_pr")
        self.assertEqual(result["branch_content"]["coverage_reason"], "no_unique_pr")

    def test_explicit_pr_flags_head_mismatch(self) -> None:
        self.lrh.feature_branch()
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "other", state="OPEN")]})
        result = self.collect(gh, pr="https://github.com/o/lrh/pull/7")
        self.assertEqual(result["pr"]["status"], "matched")
        self.assertTrue(result["pr"]["head_mismatch"])

    def test_zero_and_multiple_matches_are_flagged(self) -> None:
        self.lrh.feature_branch()
        none = self.collect(FakeGh())
        self.assertEqual(none["pr"]["status"], "no_pr")
        self.assertEqual(none["records"]["status"], "no_pr")
        self.assertEqual(none["branch_content"]["coverage_reason"], "no_unique_pr")
        prs = [_pr("o/lrh", 7, "feat", state="CLOSED"), _pr("o/lrh", 9, "feat")]
        many = self.collect(FakeGh({"o/lrh": prs}))
        self.assertEqual(many["pr"]["status"], "ambiguous_pr")
        self.assertEqual(len(many["pr"]["candidates"]), 2)
        self.assertEqual(many["branch_content"]["coverage_reason"], "no_unique_pr")
        self.assertFalse(many["branch_content"]["covered_by_merged_pr"])

    def test_gh_failure_is_recorded_with_its_category(self) -> None:
        self.lrh.feature_branch()
        gh = FakeGh(error="gh command failed (authentication): not logged in")
        result = self.collect(gh)
        self.assertEqual(result["pr"]["status"], "error")
        self.assertEqual(result["errors"][0]["step"], "pr")
        self.assertEqual(result["errors"][0]["category"], "authentication")
        self.assertEqual(result["worktree"]["status"], "ok")


class RecordsTest(EvidenceTestBase):
    def test_records_match_the_exact_pr_url_on_the_default_branch(self) -> None:
        self.lrh.feature_branch()
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        records = self.collect(gh)["records"]
        self.assertEqual(records["status"], "ok")
        self.assertEqual(
            records["items"],
            [
                {
                    "path": "project/executions/AD_HOC/a_seven.md",
                    "status": "landed",
                },
                {
                    "path": "project/executions/AD_HOC/c_seven_review.md",
                    "status": "in_progress",
                },
            ],
        )

    def test_records_from_a_subdirectory_folder(self) -> None:
        self.lrh.feature_branch()
        sub = self.lrh.work / "project"
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        records = self.collect(gh, folder=sub)["records"]
        self.assertEqual(records["status"], "ok")
        self.assertEqual(len(records["items"]), 2)

    def test_undecodable_record_does_not_abort_the_batch(self) -> None:
        self.lrh.feature_branch()
        bad = self.lrh.work / "project/executions/AD_HOC/d_bad.md"
        bad.write_bytes(
            b"---\nstatus: caf\xe9\npr: https://github.com/o/lrh/pull/7\n---\n"
        )
        _git(self.lrh.work, "add", "-A")
        _git(self.lrh.work, "commit", "-q", "-m", "bad record")
        self.lrh.publish("main", "feat")
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        requests = [
            steward_evidence.EvidenceRequest(folder=str(self.lrh.work), branch="feat"),
            steward_evidence.EvidenceRequest(folder="~nosuchuser_x/y", branch="feat"),
        ]
        results = steward_evidence.collect_batch(requests, fetch=False, gh=gh)
        self.assertEqual(results[0]["records"]["status"], "ok")
        self.assertEqual(len(results[0]["records"]["items"]), 3)
        self.assertEqual(results[1]["folder_status"], "folder_missing")

    def test_internal_failure_is_recorded(self) -> None:
        self.lrh.feature_branch()

        def broken(argv):
            raise ValueError("boom")

        result = self.collect(broken)
        self.assertEqual(result["pr"]["status"], "error")
        self.assertEqual(result["errors"][0]["category"], "internal")
        self.assertEqual(result["worktree"]["status"], "ok")

    def test_records_ignore_the_working_tree(self) -> None:
        self.lrh.feature_branch()
        (self.lrh.work / "project/executions/AD_HOC/a_seven.md").unlink()
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        self.assertEqual(len(self.collect(gh)["records"]["items"]), 2)

    def test_not_lrh_project(self) -> None:
        other = RepoFixture(self.root, "o/plain", lrh_project=False)
        other.feature_branch()
        gh = FakeGh({"o/plain": [_pr("o/plain", 1, "feat", state="OPEN")]})
        result = self.collect(gh, folder=other.work)
        self.assertEqual(result["records"]["status"], "not_lrh_project")


class WorktreeTest(EvidenceTestBase):
    def test_dirt_counts_and_branch(self) -> None:
        self.lrh.feature_branch()
        (self.lrh.work / "README.md").write_text("changed\n")
        (self.lrh.work / "new.txt").write_text("new\n")
        worktree = self.collect(FakeGh())["worktree"]
        self.assertEqual((worktree["modified"], worktree["untracked"]), (1, 1))
        self.assertTrue(worktree["on_branch"])
        _git(self.lrh.work, "checkout", "-q", "--detach")
        worktree = self.collect(FakeGh())["worktree"]
        self.assertIsNone(worktree["current_branch"])
        self.assertFalse(worktree["on_branch"])

    def test_status_does_not_rewrite_the_index(self) -> None:
        self.lrh.feature_branch()
        readme = self.lrh.work / "README.md"
        stat = readme.stat()
        os.utime(readme, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
        index = self.lrh.work / ".git" / "index"
        before = (index.stat().st_mtime_ns, index.read_bytes())
        self.collect(FakeGh())
        self.assertEqual((index.stat().st_mtime_ns, index.read_bytes()), before)


class BranchContentTest(EvidenceTestBase):
    def merged(self, merge, head_oid, number=7):
        return FakeGh(
            {"o/lrh": [_pr("o/lrh", number, "feat", merge=merge, head_oid=head_oid)]}
        )

    def test_squash_merged_branch_is_covered(self) -> None:
        head = self.lrh.feature_branch(commits=2)
        squash = self.lrh.squash_into("main")
        content = self.collect(self.merged(squash, head))["branch_content"]
        self.assertEqual(content["unique_commits"], 2)
        self.assertTrue(content["covered_by_merged_pr"])
        self.assertIsNone(content["coverage_reason"])
        self.assertTrue(content["on_default_branch"])

    def test_branch_advanced_after_squash_merge_is_not_covered(self) -> None:
        head = self.lrh.feature_branch(commits=2)
        squash = self.lrh.squash_into("main")
        self.lrh.commit("later.txt", "after the merge\n")
        content = self.collect(self.merged(squash, head))["branch_content"]
        self.assertFalse(content["covered_by_merged_pr"])
        self.assertEqual(content["coverage_reason"], "commits_after_merged_head")
        self.assertFalse(content["on_default_branch"])

    def test_pr_merged_into_another_branch_is_not_covered(self) -> None:
        head = self.lrh.feature_branch(commits=2)
        _git(self.lrh.work, "branch", "release", "main")
        self.lrh.publish("release")
        squash = self.lrh.squash_into("release")
        content = self.collect(self.merged(squash, head))["branch_content"]
        self.assertEqual(content["coverage_reason"], "merged_into_other_branch")
        self.assertFalse(content["on_default_branch"])

    def test_missing_merge_commit_and_missing_head(self) -> None:
        head = self.lrh.feature_branch()
        squash = self.lrh.squash_into("main")
        content = self.collect(self.merged("f" * 40, head))["branch_content"]
        self.assertEqual(content["coverage_reason"], "merge_commit_missing_locally")
        content = self.collect(self.merged(squash, "e" * 40))["branch_content"]
        self.assertEqual(content["coverage_reason"], "merged_head_missing_locally")

    def test_open_pr_and_plain_merge(self) -> None:
        self.lrh.feature_branch()
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", state="OPEN")]})
        content = self.collect(gh)["branch_content"]
        self.assertEqual(content["coverage_reason"], "not_merged")
        self.assertFalse(content["on_default_branch"])
        _git(self.lrh.work, "checkout", "-q", "main")
        _git(self.lrh.work, "merge", "-q", "--ff-only", "feat")
        self.lrh.publish("main")
        content = self.collect(gh)["branch_content"]
        self.assertEqual(content["unique_commits"], 0)
        self.assertTrue(content["on_default_branch"])

    def back_merge_main(self, extra: str | None = None) -> None:
        """Merge main into feat; with ``extra``, add a file in the merge."""
        _git(self.lrh.work, "merge", "-q", "--no-ff", "--no-commit", "main")
        if extra:
            (self.lrh.work / extra).write_text("only in the merge\n")
            _git(self.lrh.work, "add", extra)
        _git(self.lrh.work, "commit", "-q", "-m", "merge main")
        self.lrh.publish("feat")

    def land_and_advance_main(self) -> None:
        self.lrh.feature_branch(commits=2)
        _git(self.lrh.work, "checkout", "-q", "main")
        # Land by fast-forward: the feature commits become ancestors of main
        # (a cherry-pick's OIDs would depend on the clock's second).
        _git(self.lrh.work, "merge", "-q", "--ff-only", "feat")
        self.lrh.commit("main_later.txt", "main moved on\n")
        self.lrh.publish("main")
        _git(self.lrh.work, "checkout", "-q", "feat")

    def test_change_only_in_a_merge_commit_is_not_on_the_default_branch(self) -> None:
        self.land_and_advance_main()
        self.back_merge_main(extra="merge_only.txt")
        objects = self.lrh.work / ".git" / "objects"
        before = sorted(str(path) for path in objects.rglob("*") if path.is_file())
        content = self.collect(FakeGh())["branch_content"]
        self.assertEqual(content["unique_commits"], 0)
        self.assertEqual(content["merge_check"], "unverified")
        self.assertEqual(len(content["unverified_merges"]), 1)
        self.assertIsNone(content["on_default_branch"])
        text = steward_evidence.format_text([self.collect(FakeGh())])
        self.assertIn("on main: unknown", text)
        self.assertIn("merge(s) not reproduced", text)
        after = sorted(str(path) for path in objects.rglob("*") if path.is_file())
        self.assertEqual(after, before)  # the re-merge wrote nothing here

    def test_clean_back_merge_is_on_the_default_branch(self) -> None:
        self.land_and_advance_main()
        self.back_merge_main()
        content = self.collect(FakeGh())["branch_content"]
        self.assertEqual(content["unique_commits"], 0)
        self.assertEqual(content["merge_check"], "clean")
        self.assertTrue(content["on_default_branch"])

    def test_merge_check_is_skipped_when_a_merged_pr_covers_the_branch(self) -> None:
        head = self.lrh.feature_branch(commits=2)
        squash = self.lrh.squash_into("main")
        content = self.collect(self.merged(squash, head))["branch_content"]
        self.assertEqual(content["merge_check"], "not_needed")

    def test_missing_branch_and_default_branch_fallback(self) -> None:
        content = self.collect(FakeGh(), branch="gone")["branch_content"]
        self.assertEqual(content["status"], "branch_missing")
        self.assertIsNone(content["on_default_branch"])
        self.lrh.feature_branch()
        _git(self.lrh.work, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
        result = self.collect(FakeGh())
        self.assertEqual(result["default_branch"], "main")


class BatchAndFormatTest(EvidenceTestBase):
    def test_batch_isolates_failures_and_text_renders(self) -> None:
        head = self.lrh.feature_branch()
        squash = self.lrh.squash_into("main")
        gh = FakeGh({"o/lrh": [_pr("o/lrh", 7, "feat", merge=squash, head_oid=head)]})
        requests = [
            steward_evidence.EvidenceRequest(
                folder=str(self.root / "gone"), branch="x", session_id="s0"
            ),
            steward_evidence.EvidenceRequest(
                folder=str(self.lrh.work), branch="feat", session_id="s1"
            ),
        ]
        results = steward_evidence.collect_batch(requests, fetch=False, gh=gh)
        self.assertEqual([r["session_id"] for r in results], ["s0", "s1"])
        self.assertEqual(results[0]["folder_status"], "folder_missing")
        self.assertTrue(results[1]["branch_content"]["on_default_branch"])
        json.loads(steward_evidence.format_json(results))
        text = steward_evidence.format_text(results)
        self.assertIn("s1 (feat)", text)
        self.assertIn("covered by merged PR", text)
        self.assertIn("records: 2 (landed, in_progress)", text)


if __name__ == "__main__":
    unittest.main()

import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from lrh.integrations.github import formatters, gh_client, pr_ref, pull_reviews


class GithubIntegrationTest(unittest.TestCase):
    def test_parse_repo_ref(self) -> None:
        ref = pr_ref.parse_pull_request_ref("octo/repo", 7)
        self.assertEqual(ref.owner, "octo")
        self.assertEqual(ref.repo, "repo")
        self.assertEqual(ref.number, 7)

    def test_parse_pr_url(self) -> None:
        ref = pr_ref.parse_pull_request_url("https://github.com/octo/repo/pull/11")
        self.assertEqual(ref.owner, "octo")
        self.assertEqual(ref.repo, "repo")
        self.assertEqual(ref.number, 11)

    def test_get_pull_comments_uses_paginate(self) -> None:
        ref = pr_ref.PullRequestRef("o", "r", 1)
        with mock.patch(
            "lrh.integrations.github.pull_reviews.gh_client.run_gh_json",
            side_effect=[
                [[{"id": "r"}]],
                [[{"id": "i"}]],
                {
                    "data": {
                        "repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}
                    }
                },
            ],
        ) as run_json:
            data = pull_reviews.get_pull_comments(ref)
        self.assertIn("review_comments", data)
        review_call = run_json.call_args_list[0].args[0]
        issue_call = run_json.call_args_list[1].args[0]
        self.assertIn("--paginate", review_call)
        self.assertIn("--slurp", review_call)
        self.assertIn("--paginate", issue_call)
        self.assertIn("--slurp", issue_call)

    def test_get_pull_issue_comments_uses_paginate_and_slurp(self) -> None:
        # --slurp wraps each paginated page in an outer array, so the raw
        # gh CLI payload is a list of pages (each page itself a list of
        # comments) -- a single-page PR still returns [[...]], not [...].
        ref = pr_ref.PullRequestRef("o", "r", 1)
        with mock.patch(
            "lrh.integrations.github.pull_reviews.gh_client.run_gh_json",
            return_value=[[{"id": 1, "body": "clean pass"}]],
        ) as run_json:
            comments = pull_reviews.get_pull_issue_comments(ref)
        self.assertEqual(comments, [{"id": 1, "body": "clean pass"}])
        call_args = run_json.call_args_list[0].args[0]
        self.assertIn("--paginate", call_args)
        self.assertIn("--slurp", call_args)
        self.assertIn("repos/o/r/issues/1/comments", call_args)

    def test_get_pull_issue_comments_flattens_multiple_pages(self) -> None:
        ref = pr_ref.PullRequestRef("o", "r", 1)
        with mock.patch(
            "lrh.integrations.github.pull_reviews.gh_client.run_gh_json",
            return_value=[
                [{"id": 1, "body": "first page"}],
                [{"id": 2, "body": "second page"}],
            ],
        ):
            comments = pull_reviews.get_pull_issue_comments(ref)
        self.assertEqual(
            comments,
            [{"id": 1, "body": "first page"}, {"id": 2, "body": "second page"}],
        )

    def test_get_pull_issue_comments_tolerates_non_list_payload(self) -> None:
        ref = pr_ref.PullRequestRef("o", "r", 1)
        with mock.patch(
            "lrh.integrations.github.pull_reviews.gh_client.run_gh_json",
            return_value={"unexpected": "shape"},
        ):
            comments = pull_reviews.get_pull_issue_comments(ref)
        self.assertEqual(comments, [])

    def test_has_issue_comments_true_and_false(self) -> None:
        self.assertFalse(formatters.has_issue_comments([]))
        self.assertFalse(formatters.has_issue_comments(None))
        self.assertTrue(formatters.has_issue_comments([{"body": "hi"}]))

    def test_format_issue_comments_includes_body_author_and_url(self) -> None:
        data = [
            {
                "body": "Clean pass, no findings.",
                "user": {"login": "chatgpt-codex-connector"},
                "html_url": "https://github.com/octo/repo/pull/7#issuecomment-1",
            }
        ]
        rendered = formatters.format_issue_comments(
            data, include_author=True, include_url=True
        )
        self.assertIn("## Top-level PR comments", rendered)
        self.assertNotIn("PR: ", rendered)
        self.assertIn("Clean pass, no findings.", rendered)
        self.assertIn("author: chatgpt-codex-connector", rendered)
        self.assertIn(
            "url: https://github.com/octo/repo/pull/7#issuecomment-1", rendered
        )

    def test_format_issue_comments_empty_returns_empty_string(self) -> None:
        rendered = formatters.format_issue_comments(
            [], include_author=True, include_url=True
        )
        self.assertEqual(rendered, "")

    def test_issue_comments_skip_codex_summary_and_bare_review_commands(
        self,
    ) -> None:
        noise = [
            {"body": "<!-- codex-pull-request-review-summary -->\n| Review |"},
            {"body": "@codex review"},
            {"body": "  @Copilot review\n"},
            {"body": "@codex security review"},
        ]
        self.assertFalse(formatters.has_issue_comments(noise))
        self.assertEqual(
            formatters.format_issue_comments(
                noise, include_author=True, include_url=True
            ),
            "",
        )

    def test_issue_comments_skip_other_bot_status_comments(self) -> None:
        noise = [
            "👋 Jules, reporting for duty! I'm here to lend a hand with this pull",
            "You have reached your Codex usage limits for code reviews. You can see",
            "To use Codex here, [create a Codex account and connect to github](http",
            "@copilot resolve the merge conflicts in this pull request\r\n",
            "@copilot apply changes based on the comments in "
            "[this thread](https://github.com/o/r/pull/1#discussion_r1)",
            "\n> @copilot resolve the merge conflicts in this pull request\n\nResolved "
            "by merging `origin/main` into the branch.",
        ]
        for body in noise:
            with self.subTest(body=body[:40]):
                self.assertFalse(formatters.has_issue_comments([{"body": body}]))

    def test_issue_comments_keep_copilot_replies_that_can_carry_findings(
        self,
    ) -> None:
        for body in (
            "> @copilot review\n\nFound a bug: the null check is missing.",
            "> @copilot looks like a merge error broke lint\n\nFixed in abc1234.",
            "> @copilot resolve the merge conflicts in this pull request\n\n"
            + "Resolved, but the merge changed behavior: " * 20,
        ):
            with self.subTest(body=body[:40]):
                self.assertTrue(formatters.has_issue_comments([{"body": body}]))

    def test_issue_comments_keep_human_instructions_to_copilot(self) -> None:
        for body in (
            "@copilot looks like a merge error broke lint and unit tests",
            "@copilot resolve the merge conflicts in this pull request, then "
            "re-run lint",
        ):
            with self.subTest(body=body[:40]):
                self.assertTrue(formatters.has_issue_comments([{"body": body}]))

    def test_issue_comments_keep_codex_clean_pass_and_failed_summary_dropped(
        self,
    ) -> None:
        self.assertTrue(
            formatters.has_issue_comments(
                [{"body": "Codex Review: Didn't find any major issues. Hooray!"}]
            )
        )
        failed_summary = (
            "<!-- codex-pull-request-review-summary -->\n"
            '<!-- codex-review-state:v1 {"code_review":{"status":"failed"}} -->'
        )
        self.assertFalse(formatters.has_issue_comments([{"body": failed_summary}]))

    def test_issue_comments_keep_findings_that_mention_review_commands(
        self,
    ) -> None:
        for body in (
            "@codex review this: the null check is still missing.",
            "Codex Review: Didn't find any major issues.",
        ):
            with self.subTest(body=body):
                self.assertTrue(formatters.has_issue_comments([{"body": body}]))

    def test_get_pull_comments_flattens_paginated_pages(self) -> None:
        """`--paginate --slurp` returns a list of pages, each page a list of
        comments -- get_pull_comments must flatten before counting, not
        report the page count as the comment count."""
        ref = pr_ref.PullRequestRef("o", "r", 1)
        with mock.patch(
            "lrh.integrations.github.pull_reviews.gh_client.run_gh_json",
            side_effect=[
                [[{"id": "r1"}, {"id": "r2"}], [{"id": "r3"}]],
                [[{"id": "i1"}], [{"id": "i2"}, {"id": "i3"}]],
                {
                    "data": {
                        "repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}
                    }
                },
            ],
        ):
            data = pull_reviews.get_pull_comments(ref)
        self.assertEqual(
            data["review_comments"],
            [{"id": "r1"}, {"id": "r2"}, {"id": "r3"}],
        )
        self.assertEqual(
            data["issue_comments"],
            [{"id": "i1"}, {"id": "i2"}, {"id": "i3"}],
        )
        self.assertEqual(
            formatters.format_comments(data), "review_comments=3\nissue_comments=3"
        )

    def test_format_review_mode_and_state_filter(self) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "path": "x.py",
                                    "line": 2,
                                    "isResolved": False,
                                    "isOutdated": False,
                                    "comments": {
                                        "nodes": [
                                            {
                                                "body": "fix",
                                                "author": {"login": "a"},
                                                "url": "u",
                                            }
                                        ]
                                    },
                                },
                                {
                                    "isResolved": True,
                                    "isOutdated": False,
                                    "comments": {"nodes": []},
                                },
                            ]
                        }
                    }
                }
            }
        }
        out = formatters.format_threads_review(
            data,
            state="unresolved",
            show_pr=True,
            include_author=True,
            include_url=True,
            ref=pr_ref.PullRequestRef("o", "r", 1),
        )
        self.assertIn("PR: o/r#1", out)
        self.assertIn("x.py:L2", out)
        self.assertIn("author: a", out)

    def test_collect_thread_ids_returns_all_ids(self) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {"id": "T1", "isResolved": False},
                                {"id": "T2", "isResolved": True},
                                {"isResolved": False},
                            ]
                        }
                    }
                }
            }
        }
        self.assertEqual(formatters.collect_thread_ids(data), {"T1", "T2"})

    def test_resolved_thread_ids_returns_only_resolved(self) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {"id": "T1", "isResolved": False},
                                {"id": "T2", "isResolved": True},
                            ]
                        }
                    }
                }
            }
        }
        self.assertEqual(formatters.resolved_thread_ids(data), {"T2"})

    def test_format_review_extra_ids_includes_outdated_unresolved_thread(
        self,
    ) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "id": "T1",
                                    "path": "x.py",
                                    "line": 2,
                                    "isResolved": False,
                                    "isOutdated": True,
                                    "comments": {
                                        "nodes": [
                                            {
                                                "body": "still needs a fix",
                                                "author": {"login": "a"},
                                                "url": "u",
                                            }
                                        ]
                                    },
                                },
                            ]
                        }
                    }
                }
            }
        }
        out = formatters.format_threads_review(
            data,
            state="unresolved",
            show_pr=True,
            include_author=True,
            include_url=True,
            ref=pr_ref.PullRequestRef("o", "r", 1),
            extra_ids={"T1"},
        )
        self.assertIn("still needs a fix", out)

    def test_format_review_extra_ids_excludes_already_resolved_thread(
        self,
    ) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "id": "T1",
                                    "path": "x.py",
                                    "line": 2,
                                    "isResolved": True,
                                    "isOutdated": True,
                                    "comments": {
                                        "nodes": [
                                            {
                                                "body": "already resolved",
                                                "author": {"login": "a"},
                                                "url": "u",
                                            }
                                        ]
                                    },
                                },
                            ]
                        }
                    }
                }
            }
        }
        out = formatters.format_threads_review(
            data,
            state="unresolved",
            show_pr=True,
            include_author=True,
            include_url=True,
            ref=pr_ref.PullRequestRef("o", "r", 1),
            extra_ids={"T1"},
        )
        self.assertNotIn("already resolved", out)
        self.assertNotIn("x.py:L2", out)

    def test_matches_state_extra_ids_does_not_leak_into_other_states(self) -> None:
        # A thread named in extra_ids is genuinely unresolved and not
        # outdated -- extra_ids must not cause it to match "resolved" or
        # "outdated" queries it doesn't actually satisfy.
        thread = {"id": "T1", "isResolved": False, "isOutdated": False}
        self.assertFalse(
            formatters._matches_state(thread, "resolved", extra_ids={"T1"})
        )
        self.assertFalse(
            formatters._matches_state(thread, "outdated", extra_ids={"T1"})
        )
        # "all" already matches everything regardless of extra_ids, so this
        # just confirms extra_ids doesn't break that either.
        self.assertTrue(formatters._matches_state(thread, "all", extra_ids={"T1"}))
        # The actual intended effect: still widens the "unresolved" branch.
        self.assertTrue(
            formatters._matches_state(
                {"id": "T1", "isResolved": False, "isOutdated": True},
                "unresolved",
                extra_ids={"T1"},
            )
        )

    def test_matches_state_extra_ids_ignores_non_string_id(self) -> None:
        # A malformed/mocked payload with a non-string id must not raise
        # TypeError from an unhashable-type membership check against
        # extra_ids. Outdated so the normal "unresolved" rule alone would
        # exclude it -- isolates whether extra_ids handling itself crashes
        # or wrongly includes it.
        thread = {
            "id": {"unexpected": "dict"},
            "isResolved": False,
            "isOutdated": True,
        }
        self.assertFalse(
            formatters._matches_state(thread, "unresolved", extra_ids={"T1"})
        )

    def test_format_raw_mode(self) -> None:
        data = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "isResolved": False,
                                    "isOutdated": False,
                                    "comments": {"nodes": []},
                                }
                            ]
                        }
                    }
                }
            }
        }
        out = formatters.format_threads_raw(
            data,
            state="unresolved",
            show_pr=False,
            ref=pr_ref.PullRequestRef("o", "r", 1),
        )
        parsed = json.loads(out)
        self.assertEqual(len(parsed["threads"]), 1)
        self.assertNotIn("pull_request", parsed)

    def test_run_gh_json_rejects_invalid_project_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_root = pathlib.Path(temp_dir) / "missing"
            with self.assertRaisesRegex(RuntimeError, "invalid project root"):
                gh_client.run_gh_json(["api"], cwd=missing_root)
            with self.assertRaisesRegex(RuntimeError, "invalid project root"):
                gh_client.run_gh_json(["api"], cwd="")

    def test_run_gh_json_distinguishes_missing_gh(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch("subprocess.run", side_effect=FileNotFoundError()):
                with self.assertRaisesRegex(RuntimeError, "gh CLI not found"):
                    gh_client.run_gh_json(["api"], cwd=temp_dir)

    def test_run_gh_json_classifies_command_failures(self) -> None:
        for stderr, category in (
            ("dial tcp: lookup api.github.com: no such host", "network"),
            ("authentication required", "authentication"),
            ("GraphQL: API error", "api"),
            ("HTTP 500: Internal Server Error", "api"),
            ("API rate limit exceeded", "api"),
            ("warning " * 100 + "HTTP 500: Internal Server Error", "api"),
            ("unexpected option", "command"),
        ):
            with self.subTest(stderr=stderr):
                completed = subprocess.CompletedProcess(
                    ["gh", "api"], 1, stdout="", stderr=stderr
                )
                with mock.patch("subprocess.run", return_value=completed):
                    with self.assertRaisesRegex(
                        RuntimeError, rf"gh command failed \({category}\)"
                    ):
                        gh_client.run_gh_json(["api"])

    def test_run_gh_json_sanitizes_command_diagnostics(self) -> None:
        completed = subprocess.CompletedProcess(
            ["gh", "api"],
            1,
            stdout="",
            stderr="Authorization: Bearer github_pat_secretvalue",
        )
        with mock.patch("subprocess.run", return_value=completed):
            with self.assertRaisesRegex(
                RuntimeError, r"Authorization: Bearer \[redacted\]"
            ):
                gh_client.run_gh_json(["api"])

        for stderr in (
            "Authorization: Basic secretvalue",
            "https://user:secret@example.com/api",
        ):
            completed = subprocess.CompletedProcess(
                ["gh", "api"], 1, stdout="", stderr=stderr
            )
            with mock.patch("subprocess.run", return_value=completed):
                with self.assertRaises(RuntimeError) as context:
                    gh_client.run_gh_json(["api"])
            self.assertNotIn("secretvalue", str(context.exception))

    def test_run_gh_json_distinguishes_invalid_json(self) -> None:
        completed = subprocess.CompletedProcess(
            ["gh", "api"], 0, stdout="not-json", stderr=""
        )
        with mock.patch("subprocess.run", return_value=completed):
            with self.assertRaisesRegex(RuntimeError, "gh returned invalid JSON"):
                gh_client.run_gh_json(["api"])

    def test_run_gh_returns_stdout_and_binds_cwd(self) -> None:
        completed = mock.Mock(returncode=0, stdout="done\n", stderr="")
        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch("subprocess.run", return_value=completed) as run:
                output = gh_client.run_gh(["pr", "merge"], cwd=temp_dir)
        self.assertEqual("done\n", output)
        self.assertEqual(["gh", "pr", "merge"], run.call_args.args[0])
        self.assertEqual(temp_dir, run.call_args.kwargs["cwd"])

    def test_run_gh_turns_other_launch_failures_into_clean_errors(self) -> None:
        with mock.patch("subprocess.run", side_effect=PermissionError("denied")):
            with self.assertRaisesRegex(RuntimeError, "gh CLI could not be run"):
                gh_client.run_gh(["pr", "merge"])

    def test_run_gh_raises_stderr_on_nonzero_exit(self) -> None:
        completed = mock.Mock(returncode=1, stdout="", stderr="head was modified\n")
        with mock.patch("subprocess.run", return_value=completed):
            with self.assertRaisesRegex(
                RuntimeError, r"^gh command failed \(command\): head was modified$"
            ):
                gh_client.run_gh(["pr", "merge"])


if __name__ == "__main__":
    unittest.main()

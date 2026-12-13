"""Tests for lrh.steward_scan (synthetic transcripts only)."""

import datetime as dt
import json
import pathlib
import tempfile
import unittest

from lrh import steward_scan

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "steward_scan"
NOW = dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc)
CWD = "/nonexistent/example/project"


def user(ts, content, **extra):
    return {
        "type": "user",
        "timestamp": ts,
        "cwd": CWD,
        "message": {"role": "user", "content": content},
        **extra,
    }


def assistant(ts, *parts):
    return {
        "type": "assistant",
        "timestamp": ts,
        "cwd": CWD,
        "message": {"role": "assistant", "content": list(parts)},
    }


def text(value):
    return {"type": "text", "text": value}


def tool(tool_id, name, **tool_input):
    return {"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}


def result(ts, tool_id, content):
    return user(
        ts, [{"type": "tool_result", "tool_use_id": tool_id, "content": content}]
    )


def bash(tool_id, command):
    return tool(tool_id, "Bash", command=command)


class _NoGh:
    def __init__(self):
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        raise AssertionError("gh should not be called")


class _FakeGh:
    def __init__(self, states=None, url_override=None, error=None):
        self.states = states or {}
        self.url_override = url_override
        self.error = error
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        if self.error:
            raise self.error
        url = argv[2]
        return {
            "state": self.states.get(url, "MERGED"),
            "url": self.url_override or url,
        }


class ScanTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, entries, name="t.jsonl", extra_lines=()):
        path = self.root / name
        lines = [json.dumps(entry) for entry in entries] + list(extra_lines)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def scan(self, entries, gh=None, **kwargs):
        path = self.write(entries)
        request = steward_scan.ScanRequest(
            transcript=str(path), repository=kwargs.pop("repository", None)
        )
        return steward_scan.scan(
            request, now=kwargs.pop("now", NOW), gh=gh or _NoGh(), **kwargs
        )

    def codes(self, data, kind=None):
        items = data[kind] if kind else data["hard_stops"] + data["review_flags"]
        return [item["code"] for item in items]


class LastTurnTest(ScanTestCase):
    def test_offer_without_question_mark(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "open_offer_no_question_mark.jsonl")
            ),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])
        self.assertIn("waiting on your", data["hard_stops"][0]["detail"])
        self.assertEqual(data["hard_stops"][0]["evidence"]["index"], 2)

    def test_offer_phrases(self):
        for phrase in ("Just say so.", "Ready when you are.", "Your call."):
            with self.subTest(phrase=phrase):
                data = self.scan(
                    [
                        user("2026-12-01T10:00:00Z", "Do it."),
                        assistant("2026-12-01T10:01:00Z", text(f"Done. {phrase}")),
                    ]
                )
                self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_closing_question_mark(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done. Open the PR next?")),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_finished_turn_has_no_stop(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done and merged.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])
        self.assertEqual(data["status"], "ok")

    def test_offer_answered_by_user_is_not_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Shall I merge?")),
                user("2026-12-01T10:02:00Z", "Yes."),
                assistant("2026-12-01T10:03:00Z", text("Merged.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_wrap_up_ask_is_open_question(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "open_question_wrap_up.jsonl")
            ),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_question"])
        self.assertIn("Open a PR", data["hard_stops"][0]["detail"])

    def test_later_wrap_up_without_ask_clears_it(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    tool("w1", "mcp__ccd_turn__wrap_up", recap="r", ask="Merge?"),
                ),
                result("2026-12-01T10:01:01Z", "w1", "shown"),
                assistant(
                    "2026-12-01T10:02:00Z",
                    tool("w2", "mcp__ccd_turn__wrap_up", recap="All done."),
                ),
                result("2026-12-01T10:02:01Z", "w2", "shown"),
                assistant("2026-12-01T10:02:05Z", text("All done.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_answered_card_is_not_open(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(FIXTURES / "answered_card.jsonl")),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(data["hard_stops"], [])

    def test_pending_cards_are_open(self):
        for name in ("AskUserQuestion", "ExitPlanMode"):
            with self.subTest(name=name):
                part = tool(
                    "c1", name, questions=[{"question": "Which one?"}], plan="p"
                )
                data = self.scan(
                    [
                        user("2026-12-01T10:00:00Z", "Plan it."),
                        assistant("2026-12-01T10:01:00Z", part),
                    ]
                )
                self.assertEqual(self.codes(data, "hard_stops"), ["open_question"])

    def test_card_whose_result_was_interrupted_stays_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Plan it."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    tool("c1", "AskUserQuestion", questions=[{"question": "Which?"}]),
                ),
                result(
                    "2026-12-01T10:02:00Z",
                    "c1",
                    "[Request interrupted by user for tool use]",
                ),
            ]
        )
        self.assertIn("open_question", self.codes(data, "hard_stops"))

    def test_card_reply_with_reminder_block_counts_as_answer(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Shall I merge?")),
                user(
                    "2026-12-01T10:02:00Z",
                    "<system-reminder>context</system-reminder>\nYes, merge it",
                ),
                assistant("2026-12-01T10:03:00Z", text("Merged.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_user_interrupt(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "user_interrupted.jsonl")
            ),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["user_interrupted"])
        self.assertIn("Approve as-is?", data["hard_stops"][0]["detail"])
        # The Write under project/audits/docs/memory/ is not a Claude memory write.
        self.assertNotIn("memory_write", self.codes(data, "review_flags"))

    def test_peer_message_is_not_a_reply(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(FIXTURES / "peer_message.jsonl")),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])
        # Prompt days count only the real user prompt, not the peer message.
        self.assertEqual(data["prompt_days"], ["2026-12-01"])

    def test_harness_events_are_not_prompts(self):
        for content in (
            "<task-notification>done</task-notification>",
            "<side-sessions-event>x</side-sessions-event>",
            "This session is being continued from a previous conversation.",
        ):
            with self.subTest(content=content[:20]):
                data = self.scan(
                    [
                        user("2026-12-01T10:00:00Z", "Do it."),
                        assistant("2026-12-01T10:01:00Z", text("Want me to merge?")),
                        user("2026-12-01T10:02:00Z", content),
                    ]
                )
                self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_sidechain_entries_are_ignored(self):
        side = assistant("2026-12-01T10:02:00Z", text("Shall I continue?"))
        side["isSidechain"] = True
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
                side,
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_unreadable_last_turn_is_uncertain(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(FIXTURES / "malformed_tail.jsonl")),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(data["malformed_lines"], 1)
        stop = data["hard_stops"][0]
        self.assertEqual(stop["code"], "open_question")
        self.assertTrue(stop["detail"].startswith("uncertain"))


class RecencyTest(ScanTestCase):
    def entries(self):
        return [
            user("2026-12-10T10:00:00Z", "Do it."),
            assistant("2026-12-11T10:00:00Z", text("Done.")),
        ]

    def test_recent_activity_uses_entry_timestamps(self):
        path = self.write(self.entries())
        # The file was just written, so its mtime is "now"; timestamps are older.
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(path)),
            now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc),
            gh=_NoGh(),
        )
        self.assertNotIn("recent_activity", self.codes(data))
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(path)), now=NOW, gh=_NoGh()
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["recent_activity"])
        self.assertEqual(data["last_activity_at"], "2026-12-11T10:00:00Z")

    def test_recent_days_is_configurable(self):
        data = self.scan(self.entries(), recent_days=0.5)
        self.assertEqual(data["hard_stops"], [])

    def test_parse_timestamp(self):
        self.assertEqual(
            steward_scan.parse_timestamp("2026-12-12T00:00:00").tzinfo,
            dt.timezone.utc,
        )
        with self.assertRaises(steward_scan.ScanError):
            steward_scan.parse_timestamp("yesterday")


class ReviewFlagTest(ScanTestCase):
    def fixture(self):
        return steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "risky_and_memory.jsonl")
            ),
            now=NOW,
            gh=_FakeGh(),
        )

    def test_multi_day_prompts(self):
        data = self.fixture()
        flag = next(f for f in data["review_flags"] if f["code"] == "multi_day_prompts")
        self.assertEqual(flag["days"], ["2026-11-28", "2026-11-29", "2026-12-01"])
        two_days = self.scan(
            [
                user("2026-11-30T10:00:00Z", "a"),
                user("2026-12-01T10:00:00Z", "b"),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ]
        )
        self.assertNotIn("multi_day_prompts", self.codes(two_days))

    def test_risky_actions_with_preceding_prompt(self):
        data = self.fixture()
        risky = [f for f in data["review_flags"] if f["code"] == "risky_action"]
        self.assertEqual(
            [f["action"] for f in risky],
            ["gh pr merge", "push to main", "git branch -D"],
        )
        self.assertEqual(risky[0]["preceding_prompt"]["excerpt"], "Merge it.")
        self.assertEqual(risky[0]["preceding_prompt"]["index"], 2)

    def test_memory_writes(self):
        data = self.fixture()
        memory = [f for f in data["review_flags"] if f["code"] == "memory_write"]
        self.assertEqual(len(memory), 2)
        self.assertIn("memory write command", memory[0]["detail"])
        self.assertIn("/memory/example.md", memory[1]["detail"])

    def test_session_archive_tool_is_risky(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Tidy up."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    tool("a1", "mcp__ccd_session_mgmt__archive_session", id="x"),
                ),
                assistant("2026-12-01T10:02:00Z", text("Archived.")),
            ]
        )
        self.assertEqual(data["review_flags"][0]["action"], "archive session")


class ShellParsingTest(unittest.TestCase):
    def test_heredoc_bodies_are_data(self):
        command = "cat > f <<'EOF'\ngit push origin HEAD:main\nrm -rf x\nEOF\necho ok"
        self.assertEqual(steward_scan.risky_commands(command), [])
        self.assertEqual(
            steward_scan.shell_segments(command), ["cat > f <<'EOF'", "echo ok"]
        )

    def test_push_destinations(self):
        cases = {
            "git push origin HEAD:main": ["push to main"],
            "git push origin tmp:refs/heads/main": ["push to main"],
            "git push origin +fix:main": ["push to main"],
            "git push origin main": ["push to main"],
            "git -C /x push -u origin feature": [],
            "git push origin main-fix": [],
            "git push": [],
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                self.assertEqual(steward_scan.risky_commands(command), expected)

    def test_merges(self):
        self.assertEqual(
            steward_scan.risky_commands("cd /x && gh pr merge 5 --merge"),
            ["gh pr merge"],
        )
        self.assertEqual(
            steward_scan.risky_commands("L vcs merge https://github.com/o/r/pull/1"),
            ["lrh vcs merge"],
        )
        self.assertEqual(steward_scan.risky_commands("gh pr view 5"), [])
        self.assertEqual(steward_scan.risky_commands('echo "gh pr merge"'), [])

    def test_destructive(self):
        self.assertEqual(
            steward_scan.risky_commands("git reset --hard origin/main"),
            ["git reset --hard"],
        )
        self.assertEqual(steward_scan.risky_commands("rm -f a b"), ["rm"])
        self.assertEqual(steward_scan.risky_commands("git branch -d merged"), [])
        self.assertEqual(
            steward_scan.risky_commands("git branch --delete --force x"),
            ["git branch -D"],
        )

    def test_quoted_separators_do_not_split(self):
        self.assertEqual(
            steward_scan.shell_segments('echo "a && rm x"; ls'),
            ['echo "a && rm x"', "ls"],
        )

    def test_memory_shell_writes(self):
        writes = {
            "lrh memory write rule --type feedback": True,
            "L memory write rule": True,
            "python -m lrh.cli.main memory write rule": True,
            'python -c "import x" memory write rule': True,
            "lrh memory write --help": False,
            'grep "lrh memory write" notes': False,
            'echo "where lrh memory write wrote"': False,
            "echo x >> ~/.claude/projects/p/memory/MEMORY.md": True,
            "cat ~/.claude/projects/p/memory/MEMORY.md": False,
            "echo x > project/audits/docs/memory/notes.md": False,
        }
        for command, expected in writes.items():
            with self.subTest(command=command):
                self.assertEqual(
                    steward_scan.memory_shell_write(command) is not None, expected
                )

    def test_memory_path_pattern(self):
        self.assertTrue(
            steward_scan.MEMORY_PATH_RE.search("/h/.claude/projects/p/memory/a.md")
        )
        self.assertTrue(steward_scan.MEMORY_PATH_RE.search("/h/.claude/memory/a.md"))
        self.assertFalse(
            steward_scan.MEMORY_PATH_RE.search("/repo/project/audits/docs/memory/a.md")
        )


class PullRequestTest(ScanTestCase):
    def test_pr_link_entry_and_open_state(self):
        url = "https://github.com/o/r/pull/9"
        gh = _FakeGh(states={url: "OPEN"})
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": 9, "prRepository": "o/r", "prUrl": url},
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ],
            gh=gh,
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_pr_acted_on"])
        self.assertEqual(data["hard_stops"][0]["pr"], url)
        self.assertEqual(gh.calls[0][:3], ["pr", "view", url])

    def test_merged_pr_is_not_a_stop(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Review it."),
                assistant(
                    "2026-12-01T10:01:00Z", bash("b1", "gh pr review 4 --repo o/r -c")
                ),
                assistant("2026-12-01T10:02:00Z", text("Reviewed.")),
            ],
            gh=_FakeGh(),
        )
        self.assertEqual(data["hard_stops"], [])
        self.assertEqual(data["prs_acted_on"][0]["state"], "MERGED")
        self.assertEqual(data["prs_acted_on"][0]["repository"], "o/r")

    def test_bare_number_uses_given_repository(self):
        gh = _FakeGh(states={"https://github.com/o/r/pull/3": "OPEN"})
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Comment."),
                assistant("2026-12-01T10:01:00Z", bash("b1", "gh pr comment 3 -b x")),
                assistant("2026-12-01T10:02:00Z", text("Done.")),
            ],
            gh=gh,
            repository="o/r",
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_pr_acted_on"])

    def test_unresolved_repository_is_uncertain(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Comment."),
                assistant("2026-12-01T10:01:00Z", bash("b1", "gh pr comment 3 -b x")),
                assistant("2026-12-01T10:02:00Z", text("Done.")),
            ]
        )
        stop = data["hard_stops"][0]
        self.assertTrue(stop["detail"].startswith("uncertain"))
        self.assertIsNone(stop["pr"])

    def test_created_pr_from_tool_result(self):
        url = "https://github.com/o/r/pull/12"
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Open a PR."),
                assistant("2026-12-01T10:01:00Z", bash("b1", "gh pr create --fill")),
                result("2026-12-01T10:01:30Z", "b1", url + "\n"),
                assistant("2026-12-01T10:02:00Z", text("Opened.")),
            ],
            gh=_FakeGh(states={url: "OPEN"}),
        )
        self.assertEqual(data["prs_acted_on"][0]["how"], "created")
        self.assertEqual(self.codes(data, "hard_stops"), ["open_pr_acted_on"])

    def test_gh_failure_is_uncertain_and_recorded(self):
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": 9, "prRepository": "o/r"},
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ],
            gh=_FakeGh(error=RuntimeError("gh command failed (auth): nope")),
        )
        self.assertTrue(data["hard_stops"][0]["detail"].startswith("uncertain"))
        self.assertEqual(data["errors"][0]["category"], "auth")

    def test_repository_redirect_is_not_trusted(self):
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": 9, "prRepository": "o/r"},
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ],
            gh=_FakeGh(url_override="https://github.com/other/r/pull/9"),
        )
        self.assertEqual(data["errors"][0]["category"], "repository_redirect")
        self.assertTrue(data["hard_stops"][0]["detail"].startswith("uncertain"))


class InputTest(ScanTestCase):
    def test_missing_transcript(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(self.root / "gone.jsonl")),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(data["status"], "transcript_missing")
        self.assertEqual(data["errors"][0]["step"], "transcript")

    def test_transcript_id_resolution(self):
        project = self.root / "app" / "projects" / "-example"
        project.mkdir(parents=True)
        (project / "abc.jsonl").write_text(
            json.dumps(user("2026-12-01T10:00:00Z", "Hi")) + "\n"
        )
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript_id="abc"),
            now=NOW,
            gh=_NoGh(),
            app_data_dir=str(self.root / "app"),
        )
        self.assertEqual(data["status"], "ok")
        missing = steward_scan.scan(
            steward_scan.ScanRequest(transcript_id="nope"),
            now=NOW,
            gh=_NoGh(),
            app_data_dir=str(self.root / "app"),
        )
        self.assertEqual(missing["status"], "transcript_missing")

    def test_load_requests(self):
        path = self.root / "in.json"
        path.write_text(
            json.dumps(
                [
                    {"session_id": "a", "transcript": "/x.jsonl"},
                    {"transcript_id": "b", "repository": " o/r "},
                ]
            )
        )
        requests = steward_scan.load_requests(path)
        self.assertEqual(requests[1].repository, "o/r")
        for bad in (
            {},
            [{"session_id": "a"}],
            [{"transcript": "/x", "transcript_id": "y"}],
            [{"transcript": 3}],
            [{"transcript": "/x", "repository": "nope"}],
        ):
            with self.subTest(bad=bad):
                path.write_text(json.dumps(bad))
                with self.assertRaises(steward_scan.ScanError):
                    steward_scan.load_requests(path)
        with self.assertRaises(steward_scan.ScanError):
            steward_scan.load_requests(self.root / "missing.json")

    def test_batch_isolates_entries(self):
        good = self.write([user("2026-12-01T10:00:00Z", "Hi")], name="good.jsonl")
        results = steward_scan.scan_batch(
            [
                steward_scan.ScanRequest(transcript=str(self.root / "gone.jsonl")),
                steward_scan.ScanRequest(transcript=str(good)),
            ],
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(
            [item["status"] for item in results], ["transcript_missing", "ok"]
        )

    def test_format_text(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "open_offer_no_question_mark.jsonl"),
                session_id="s1",
            ),
            now=NOW,
            gh=_NoGh(),
        )
        rendered = steward_scan.format_text([data])
        self.assertIn("s1: ok", rendered)
        self.assertIn("HARD STOP open_offer", rendered)


if __name__ == "__main__":
    unittest.main()

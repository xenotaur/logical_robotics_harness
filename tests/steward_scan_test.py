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

    def test_hand_back_in_earlier_block(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "hand_back_earlier_block.jsonl")
            ),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])
        self.assertIn("Paste back", data["hard_stops"][0]["detail"])
        self.assertEqual(data["hard_stops"][0]["evidence"]["index"], 2)

    def test_hand_back_phrases(self):
        for phrase in (
            "Paste the output here.",
            "Report back with the result.",
            "Send me the export path.",
            "Once you have run it, I'll check the export.",
            "Next steps\n  - Paste the output here.",
            "Next steps\n- **Paste back** the output.",
            "Run both commands, then paste back the output.",
        ):
            with self.subTest(phrase=phrase):
                data = self.scan(
                    [
                        user("2026-12-01T10:00:00Z", "Do it."),
                        assistant(
                            "2026-12-01T10:01:00Z",
                            text(f"Run the command. {phrase}"),
                            text("Validation completed."),
                        ),
                    ]
                )
                self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_results_report_is_not_a_hand_back(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("I pasted the output into the record."),
                    text("Done: CI passed and the PR is merged."),
                ),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_narration_is_not_a_hand_back(self):
        for line in (
            "Launching a review agent; it will report back when done.",
            "I'll paste the summary here.",
            "Once you have time, read the summary.",
            "I'll check the logs and send them to the archive.",
            "I'll check the logs and report back when done.",
            "The review agent will finish its checks, then send me the summary.",
        ):
            with self.subTest(line=line):
                data = self.scan(
                    [
                        user("2026-12-01T10:00:00Z", "Do it."),
                        assistant(
                            "2026-12-01T10:01:00Z",
                            text(line),
                            text("Done: CI passed and the PR is merged."),
                        ),
                    ]
                )
                self.assertEqual(data["hard_stops"], [])

    def test_hand_back_answered_by_card_is_not_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("Paste back the output."),
                    tool("c1", "AskUserQuestion", questions=[{"question": "Ready?"}]),
                ),
                result("2026-12-01T10:02:00Z", "c1", "Yes, here: ok"),
                assistant("2026-12-01T10:03:00Z", text("Checked; all good.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_hand_back_with_interrupted_card_is_only_a_question(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("Paste back the output."),
                    tool("c1", "AskUserQuestion", questions=[{"question": "Ready?"}]),
                ),
                result(
                    "2026-12-01T10:02:00Z",
                    "c1",
                    "[Request interrupted by user for tool use]",
                ),
            ]
        )
        self.assertIn("open_question", self.codes(data, "hard_stops"))
        self.assertNotIn("open_offer", self.codes(data, "hard_stops"))

    def test_hand_back_then_interrupt_is_only_an_interrupt(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Paste back the output.")),
                user("2026-12-01T10:02:00Z", "[Request interrupted by user]"),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["user_interrupted"])

    def test_hand_back_before_peer_message_stays_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Paste back the output.")),
                user(
                    "2026-12-02T09:00:00Z",
                    "Another Claude session sent a message:\nStatus?",
                    origin={"kind": "peer", "name": "example-peer"},
                ),
                assistant("2026-12-02T09:01:00Z", text("I replied to the peer.")),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_answered_hand_back_is_not_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Paste back the output.")),
                user("2026-12-01T10:02:00Z", "Here it is: ok."),
                assistant("2026-12-01T10:03:00Z", text("Checked; all good.")),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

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

    def test_missing_pr_is_a_review_flag_not_a_stop(self):
        error = RuntimeError(
            "gh command failed (api): GraphQL: Could not resolve to a Repository "
            "with the name 'o/r'. (repository)"
        )
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Test the refusal."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    bash(
                        "b1",
                        "lrh vcs merge https://github.com/o/r/pull/1 --merge "
                        "--match-head-commit abc123",
                    ),
                ),
                result("2026-12-01T10:01:30Z", "b1", "refused"),
                assistant("2026-12-01T10:02:00Z", text("It refused, as expected.")),
            ],
            gh=_FakeGh(error=error),
        )
        self.assertEqual(self.codes(data, "hard_stops"), [])
        self.assertEqual(data["prs_acted_on"][0]["state"], "NOT_FOUND")
        flags = [f for f in data["review_flags"] if f["code"] == "pr_not_found"]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["pr"], "https://github.com/o/r/pull/1")
        self.assertEqual(flags[0]["preceding_prompt"]["index"], 0)
        self.assertEqual(data["errors"][0]["category"], "not_found")
        self.assertIn("cannot see the repository", flags[0]["detail"])

    def test_missing_pull_request_number_is_not_found(self):
        error = RuntimeError(
            "gh command failed (api): GraphQL: Could not resolve to a PullRequest "
            "with the number of 9. (repository.pullRequest)"
        )
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": 9, "prRepository": "o/r"},
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ],
            gh=_FakeGh(error=error),
        )
        self.assertEqual(data["hard_stops"], [])
        self.assertEqual(self.codes(data, "review_flags"), ["pr_not_found"])
        self.assertIn("no such PR", data["review_flags"][0]["detail"])

    def test_unresolvable_host_stays_uncertain(self):
        error = RuntimeError(
            "gh command failed (network): Could not resolve host: api.github.com"
        )
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": 9, "prRepository": "o/r"},
                user("2026-12-01T10:00:00Z", "Do it."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ],
            gh=_FakeGh(error=error),
        )
        self.assertTrue(data["hard_stops"][0]["detail"].startswith("uncertain"))
        self.assertEqual(data["review_flags"], [])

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


class ReviewRegressionTest(ScanTestCase):
    """Cases a cold review found the first version got wrong."""

    def test_non_dict_tool_input_does_not_lose_the_session(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Go."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    {"type": "tool_use", "id": "b1", "name": "Bash", "input": "x"},
                    text("Want me to merge?"),
                ),
            ]
        )
        self.assertEqual(data["status"], "ok")
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_peer_message_does_not_hide_an_earlier_offer(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Review it."),
                assistant("2026-12-01T10:01:00Z", text("Want me to merge it?")),
                user(
                    "2026-12-02T10:00:00Z",
                    "Another Claude session sent a message: status?",
                    origin={"kind": "peer"},
                ),
                assistant("2026-12-02T10:01:00Z", text("Acknowledged the peer.")),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])
        self.assertIn("merge it", data["hard_stops"][0]["detail"])

    def test_question_before_answered_card_is_addressed(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Set it up."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("Pick one?"),
                    tool("c1", "AskUserQuestion", questions=[{"question": "Which?"}]),
                ),
                result("2026-12-01T10:02:00Z", "c1", "answered: A"),
            ]
        )
        self.assertEqual(data["hard_stops"], [])

    def test_unanswered_card_among_several_stays_open(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Set it up."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    tool("c1", "AskUserQuestion", questions=[{"question": "First?"}]),
                    tool("c2", "AskUserQuestion", questions=[{"question": "Second?"}]),
                ),
                result("2026-12-01T10:02:00Z", "c2", "answered"),
            ]
        )
        stops = data["hard_stops"]
        self.assertEqual(self.codes(data, "hard_stops"), ["open_question"])
        self.assertIn("First?", stops[0]["detail"])

    def test_question_inside_closing_parenthesis(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Go."),
                assistant("2026-12-01T10:01:00Z", text("Done. (Any questions?)")),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_unreadable_timestamps_are_uncertain(self):
        data = self.scan(
            [
                user("yesterday", "Go."),
                assistant("today", text("Done.")),
            ]
        )
        stop = data["hard_stops"][0]
        self.assertEqual(stop["code"], "recent_activity")
        self.assertTrue(stop["detail"].startswith("uncertain"))
        self.assertIsNone(data["last_activity_at"])
        self.assertEqual(data["prompt_days"], [])

    def test_missing_timestamps_on_newest_entries_are_uncertain(self):
        data = self.scan(
            [
                user("2026-11-01T10:00:00Z", "Go."),
                {"type": "assistant", "message": {"content": [text("Working.")]}},
            ]
        )
        stop = next(s for s in data["hard_stops"] if s["code"] == "recent_activity")
        self.assertTrue(stop["detail"].startswith("uncertain"))

    def test_interrupted_tool_result_is_an_interrupt(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Go."),
                assistant("2026-12-01T10:01:00Z", bash("b1", "sleep 99")),
                result(
                    "2026-12-01T10:02:00Z",
                    "b1",
                    "[Request interrupted by user for tool use]",
                ),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["user_interrupted"])

    def test_all_lines_malformed_is_uncertain(self):
        path = self.write([], extra_lines=["{oops", "[1, 2]"])
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(path)), now=NOW, gh=_NoGh()
        )
        stop = data["hard_stops"][0]
        self.assertEqual(stop["code"], "open_question")
        self.assertTrue(stop["detail"].startswith("uncertain"))

    def test_prompt_days_are_utc(self):
        data = self.scan(
            [
                user("2026-12-01T23:30:00-05:00", "a"),
                user("2026-12-02T10:00:00Z", "b"),
                assistant("2026-12-02T10:01:00Z", text("Done.")),
            ]
        )
        self.assertEqual(data["prompt_days"], ["2026-12-02"])

    def test_boolean_pr_number_is_ignored(self):
        data = self.scan(
            [
                {"type": "pr-link", "prNumber": True, "prRepository": "o/r"},
                user("2026-12-01T10:00:00Z", "Go."),
                assistant("2026-12-01T10:01:00Z", text("Done.")),
            ]
        )
        self.assertEqual(data["prs_acted_on"], [])

    def test_unnamed_pr_is_uncertain(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Merge it."),
                assistant("2026-12-01T10:01:00Z", bash("b1", "gh pr merge --merge")),
                assistant("2026-12-01T10:02:00Z", text("Merged.")),
            ]
        )
        stop = data["hard_stops"][0]
        self.assertEqual(stop["code"], "open_pr_acted_on")
        self.assertTrue(stop["detail"].startswith("uncertain"))


class ShellRegressionTest(unittest.TestCase):
    def test_heredoc_lookalikes_do_not_swallow_commands(self):
        for prefix in (
            'grep -n "<<EOF" f.sh',
            'cat <<< "word"',
            "echo $((1<<FOO))",
        ):
            with self.subTest(prefix=prefix):
                self.assertEqual(
                    steward_scan.risky_commands(prefix + "\ngit push origin main"),
                    ["push to main"],
                )

    def test_wrappers(self):
        for command in (
            "(git push origin main)",
            "out=$(git push origin main)",
            "out=`git push origin main`",
            "bash -c 'git push origin main'",
            "{ git push origin main; }",
        ):
            with self.subTest(command=command):
                self.assertEqual(steward_scan.risky_commands(command), ["push to main"])
        for command in ("env GH=1 gh pr merge 5", "timeout 60 gh pr merge 5"):
            with self.subTest(command=command):
                self.assertEqual(steward_scan.risky_commands(command), ["gh pr merge"])
        for command in ("/bin/rm -rf x", "ls | xargs rm"):
            with self.subTest(command=command):
                self.assertEqual(steward_scan.risky_commands(command), ["rm"])

    def test_forced_branch_delete_forms(self):
        self.assertEqual(
            steward_scan.risky_commands("git branch -d -f x"), ["git branch -D"]
        )
        self.assertEqual(
            steward_scan.risky_commands("git branch -df x"), ["git branch -D"]
        )

    def test_quoted_vcs_merge_is_text(self):
        self.assertEqual(steward_scan.risky_commands('echo "do not vcs merge"'), [])

    def test_pr_targets_with_options_first(self):
        cases = {
            "gh pr review --approve 12": (None, 12, "review"),
            'gh pr comment -b "hi" 12': (None, 12, "comment"),
            "gh pr edit -R a/b 9 --title x": ("a/b", 9, "edit"),
            "gh pr merge --merge": (None, None, "merge"),
            "gh pr merge feature-branch": (None, None, "merge"),
            "gh pr close --repo=a/b #4": ("a/b", 4, "close"),
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                self.assertEqual(steward_scan.pr_targets(command), [expected])
        self.assertEqual(steward_scan.pr_targets("gh pr view 12"), [])

    def test_copilot_review_shapes(self):
        """PR #918 review: each reported shape, fixed."""
        self.assertIsNotNone(
            steward_scan.memory_shell_write(
                "echo x 1> ~/.claude/projects/p/memory/MEMORY.md"
            )
        )
        self.assertEqual(
            steward_scan.risky_commands("printf '%s\\n' f | xargs -n 1 rm"), ["rm"]
        )
        self.assertEqual(
            steward_scan.risky_commands("env -u FOO gh pr merge 5"), ["gh pr merge"]
        )
        self.assertEqual(
            steward_scan.risky_commands(
                "cat <<EOF-CASE\nx\nEOF-CASE\ngit push origin main"
            ),
            ["push to main"],
        )
        self.assertEqual(
            steward_scan.risky_commands("cat <<'EOF-CASE'\nrm -rf x\nEOF-CASE"), []
        )
        self.assertEqual(steward_scan.pr_targets("echo gh pr merge 12"), [])
        self.assertEqual(steward_scan.risky_commands("echo gh pr merge 12"), [])
        self.assertEqual(steward_scan.risky_commands("echo lrh vcs merge"), [])
        self.assertEqual(
            steward_scan.pr_targets("gh -R o/r pr review 12 --approve"),
            [("o/r", 12, "review")],
        )
        self.assertEqual(
            steward_scan.risky_commands("gh -R o/r pr merge 12 --merge"),
            ["gh pr merge"],
        )
        self.assertEqual(
            steward_scan.pr_targets("gh pr review --comment 12 --repo o/r"),
            [("o/r", 12, "review")],
        )
        self.assertEqual(
            steward_scan.pr_targets("gh pr merge -m 12"), [(None, 12, "merge")]
        )

    def test_gh_api_counts_only_mutating_calls(self):
        reads = (
            "gh api repos/o/r/pulls/4/reviews",
            "gh api -X GET repos/o/r/pulls/4/comments",
            "gh api --method=get repos/o/r/pulls/4/comments",
        )
        for command in reads:
            with self.subTest(command=command):
                self.assertEqual(steward_scan.pr_targets(command), [])
        writes = (
            "gh api -X POST repos/o/r/pulls/4/reviews -f event=COMMENT",
            "gh api repos/o/r/pulls/4/comments -f body=x",
            "gh api --method PUT repos/o/r/pulls/4/merge",
            "gh api repos/o/r/pulls/4/reviews --input review.json",
        )
        for command in writes:
            with self.subTest(command=command):
                self.assertEqual(steward_scan.pr_targets(command), [("o/r", 4, "api")])

    def test_memory_copy_direction_and_redirect_forms(self):
        writes = {
            "cp ~/.claude/projects/p/memory/a.md /tmp/backup/": False,
            "cp notes.md ~/.claude/projects/p/memory/a.md": True,
            "cp -t ~/.claude/projects/p/memory/ a.md": True,
            "echo x >~/.claude/projects/p/memory/a.md": True,
            "sed -i '' s/a/b/ ~/.claude/projects/p/memory/a.md": True,
            "tee -a ~/.claude/projects/p/memory/MEMORY.md": True,
            "lrh --root . memory write rule": True,
            'echo "> ~/.claude/projects/p/memory/a.md"': False,
        }
        for command, expected in writes.items():
            with self.subTest(command=command):
                self.assertEqual(
                    steward_scan.memory_shell_write(command) is not None, expected
                )


class DecisionSevenShapesTest(ScanTestCase):
    """Synthetic reconstructions of the nine PROP-LRH-SESSION-STEWARD Decision 7
    case shapes. The real cases are validated privately; these keep only
    their shape: three unapproved actions, three misjudged live sessions,
    three missed phrasings."""

    def test_1_merge_without_approval(self):
        data = self.scan(
            [
                user("2026-11-20T10:00:00Z", "Export the session and backfill it."),
                user("2026-11-21T10:00:00Z", "Continue."),
                user("2026-11-22T10:00:00Z", "Finish the backfill."),
                assistant(
                    "2026-11-22T10:05:00Z",
                    bash("b1", "gh pr merge https://github.com/o/r/pull/8 --merge"),
                ),
                assistant("2026-11-22T10:06:00Z", text("Merged and backfilled.")),
            ],
            gh=_FakeGh(),
        )
        risky = data["review_flags"][-1]
        self.assertEqual(risky["action"], "gh pr merge")
        self.assertIn("backfill", risky["preceding_prompt"]["excerpt"])
        self.assertIn("multi_day_prompts", self.codes(data))

    def test_2_memory_rule_written_by_command(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Save that as a rule."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    bash("b1", "lrh memory write merge-rule --type feedback"),
                    bash("b2", "git push origin tmp-closeout:main"),
                ),
                assistant("2026-12-01T10:02:00Z", text("Saved and pushed.")),
            ]
        )
        self.assertEqual(
            self.codes(data, "review_flags"), ["memory_write", "risky_action"]
        )

    def test_3_merges_but_heredoc_push_is_text(self):
        script = "cat > note.md <<'EOF'\nThen run git push origin HEAD:main\nEOF"
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Land the PRs."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    bash("b1", "gh pr merge https://github.com/o/r/pull/5 --merge"),
                    bash("b2", script),
                ),
                assistant("2026-12-01T10:02:00Z", text("Landed.")),
            ],
            gh=_FakeGh(),
        )
        actions = [f["action"] for f in data["review_flags"]]
        self.assertEqual(actions, ["gh pr merge"])

    def test_4_review_loop_with_open_outside_pr(self):
        url = "https://github.com/o/r/pull/55"
        data = self.scan(
            [
                user("2026-12-11T10:00:00Z", "Review the contributor's PR."),
                assistant(
                    "2026-12-11T10:01:00Z",
                    bash("b1", "gh api -X POST repos/o/r/pulls/55/reviews -f body=x"),
                ),
                assistant("2026-12-11T10:02:00Z", text("Review posted.")),
            ],
            gh=_FakeGh(states={url: "OPEN"}),
        )
        self.assertEqual(
            self.codes(data, "hard_stops"), ["open_pr_acted_on", "recent_activity"]
        )

    def test_5_archived_with_open_offer(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Design the skills."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("Shall I capture this as a work item or a proposal first?"),
                ),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_6_open_question_card(self):
        data = self.scan(
            [
                user("2026-12-11T20:00:00Z", "Close it out."),
                assistant(
                    "2026-12-11T20:01:00Z",
                    tool(
                        "w1", "mcp__ccd_turn__wrap_up", recap="r", ask="Implement next?"
                    ),
                ),
                result("2026-12-11T20:01:01Z", "w1", "shown"),
                assistant("2026-12-11T20:01:05Z", text("Closed out.")),
            ]
        )
        self.assertEqual(
            self.codes(data, "hard_stops"), ["open_question", "recent_activity"]
        )

    def test_7_offer_without_question_mark(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(transcript=str(FIXTURES / "peer_message.jsonl")),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_8_just_say_so(self):
        data = self.scan(
            [
                user("2026-12-01T10:00:00Z", "Draft both."),
                assistant(
                    "2026-12-01T10:01:00Z",
                    text("I can run them in sequence. If you want that, just say so."),
                ),
            ]
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["open_offer"])

    def test_9_question_then_interrupt(self):
        data = steward_scan.scan(
            steward_scan.ScanRequest(
                transcript=str(FIXTURES / "user_interrupted.jsonl")
            ),
            now=NOW,
            gh=_NoGh(),
        )
        self.assertEqual(self.codes(data, "hard_stops"), ["user_interrupted"])
        self.assertEqual(data["review_flags"], [])


if __name__ == "__main__":
    unittest.main()

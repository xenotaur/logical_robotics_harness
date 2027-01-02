import copy
import datetime
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile
import unittest

from lrh.approval import question_record

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
NOW = datetime.datetime(2026, 12, 22, 20, 52, 25, 999, tzinfo=datetime.timezone.utc)
HEAD = "a" * 40
MERGE = (
    "lrh vcs merge https://github.com/example-org/alpha/pull/12 --merge "
    f"--match-head-commit {HEAD}"
)


def _request(*, workstream: bool = False) -> dict:
    text = (
        f"Merge:\n\n    {MERGE}\n\n"
        "| Record | Transcript |\n|---|---|\n"
        "| 2026_12_22_ALPHA | claude-app:1234 |\n\n"
        "WI-ALPHA: resolved, 'Implemented in\nPR #12 (a\\|b) – done'\n"
        "Then `lrh sessions closeout-sync`.\n"
    )
    plan = {
        "text": text,
        "merge_command": MERGE,
        "deferred_threads": [],
        "execution_records": [
            {
                "execution_id": "2026_12_22_ALPHA",
                "action": "land",
                "session_transcript": "claude-app:1234",
            }
        ],
        "work_items": [
            {"id": "WI-ALPHA", "resolution": "Implemented in PR #12 (a|b) – done"}
        ],
        "blocked_updates": [],
        "workstreams": [],
        "proposals": [],
        "commands": ["lrh sessions closeout-sync"],
    }
    if workstream:
        plan["text"] += "WS-ALPHA exit criteria:\n1. First works.\n2. Second works.\n"
        plan["workstreams"] = [
            {"id": "WS-ALPHA", "exit_criteria": ["First works.", "Second works."]}
        ]
    return {
        "repository": "example-org/alpha",
        "pr": 12,
        "head_sha": HEAD,
        "gate": "lrh-land-step-6",
        "session_id": "local_1234",
        "question": "Merge PR #12 and run the closeout?",
        "plan": plan,
        "unsettled": [],
    }


class PlanHashTest(unittest.TestCase):
    def test_canonical_form_is_pinned(self) -> None:
        plan = {"b": [2, True, None], "a": "é\n\U0001f600"}
        expected = b'{"a":"\\u00e9\\n\\ud83d\\ude00","b":[2,true,null]}'
        self.assertEqual(question_record.canonical_plan(plan), expected)
        self.assertEqual(
            question_record.plan_hash(plan),
            "sha256:" + hashlib.sha256(expected).hexdigest(),
        )

    def test_key_order_does_not_change_the_hash(self) -> None:
        plan = _request(workstream=True)["plan"]
        reordered = dict(reversed(list(plan.items())))
        self.assertNotEqual(list(plan), list(reordered))
        self.assertEqual(
            question_record.plan_hash(plan), question_record.plan_hash(reordered)
        )

    def test_any_changed_value_changes_the_hash(self) -> None:
        plan = _request(workstream=True)["plan"]
        plan["deferred_threads"] = ["T1"]
        plan["blocked_updates"] = [{"id": "WI-B", "blocked_reason": "waits"}]
        plan["proposals"] = ["PROP-A"]
        original = question_record.plan_hash(plan)

        def leaves(value, path=()):
            if isinstance(value, dict):
                for key, item in value.items():
                    yield from leaves(item, (*path, key))
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    yield from leaves(item, (*path, index))
            else:
                yield path

        paths = list(leaves(plan))
        self.assertEqual({path[0] for path in paths}, set(question_record.PLAN_FIELDS))
        for path in paths:
            with self.subTest(path=path):
                changed = copy.deepcopy(plan)
                target = changed
                for step in path[:-1]:
                    target = target[step]
                target[path[-1]] += "x"
                self.assertNotEqual(question_record.plan_hash(changed), original)

    def test_list_order_changes_the_hash(self) -> None:
        self.assertNotEqual(
            question_record.plan_hash(["a", "b"]), question_record.plan_hash(["b", "a"])
        )

    def test_floats_are_refused(self) -> None:
        for value in (1.0, float("nan")):
            with self.assertRaises(question_record.RecordError):
                question_record.plan_hash({"a": [value]})


class BuildRecordTest(unittest.TestCase):
    def setUp(self) -> None:
        self.request = _request()

    def build(self, **kwargs) -> dict:
        return question_record.build_record(self.request, now=NOW, **kwargs)

    def assertRefused(self, pattern: str) -> None:
        with self.assertRaisesRegex(question_record.RecordError, pattern) as caught:
            self.build()
        self.assertNotIsInstance(caught.exception, question_record.UnsettledInputError)

    def test_record_fields(self) -> None:
        record = self.build(nonce="0123456789abcdef" * 2)
        self.assertEqual(tuple(record), question_record.RECORD_FIELDS)
        self.assertEqual(record["id"], "gq-20261222T205225Z-0123456789ab")
        self.assertTrue(question_record.is_record_id(record["id"]))
        self.assertEqual(record["created_at"], "2026-12-22T20:52:25Z")
        self.assertEqual(record["expires_at"], "2026-12-22T22:52:25Z")
        self.assertEqual(record["plan"], self.request["plan"])

    def test_nonces_differ(self) -> None:
        self.assertNotEqual(self.build()["nonce"], self.build()["nonce"])

    def test_reply_sets(self) -> None:
        self.assertEqual(
            self.build()["valid_replies"], ["Merge it", "I'll merge", "Not now"]
        )
        self.request = _request(workstream=True)
        self.assertEqual(
            self.build()["valid_replies"],
            ["Merge, criteria met", "Merge only", "I'll merge", "Not now"],
        )

    def test_reply_sets_match_the_skill(self) -> None:
        skill = REPO_ROOT / "src/lrh/skills/lrh-land/SKILL.md"
        line = re.search(
            r"\*\*Valid replies\*\* \(Step 6 gate;[^\n]*\n([^\n]*)", skill.read_text()
        ).group(1)
        without, with_workstream = line.split("When a workstream closeout is offered:")
        self.assertEqual(
            tuple(re.findall(r'"([^"]+)"', without)),
            question_record.LAND_MERGE_REPLIES,
        )
        self.assertEqual(
            tuple(re.findall(r'"([^"]+)"', with_workstream.split(";")[0])),
            question_record.LAND_MERGE_REPLIES_WITH_WORKSTREAM,
        )

    def test_unsettled_inputs_are_refused(self) -> None:
        for resolution in (None, "", "  "):
            with self.subTest(resolution=resolution):
                self.request["plan"]["work_items"][0]["resolution"] = resolution
                with self.assertRaises(question_record.UnsettledInputError):
                    self.build()
        self.request = _request()
        self.request["unsettled"] = ["which proposal to adopt"]
        with self.assertRaisesRegex(
            question_record.UnsettledInputError, "which proposal"
        ):
            self.build()

    def test_unsettled_must_be_stated(self) -> None:
        del self.request["unsettled"]
        self.assertRefused("missing unsettled")

    def test_bad_request_fields(self) -> None:
        cases = {
            "repository": ("alpha", "a/b/c", "a/b\n", None),
            "pr": (0, True, "12", 12.0),
            "head_sha": ("a" * 7, "A" * 40, None),
            "gate": ("merge", None, ["x"]),
            "session_id": ("", "a b", "../x", None),
            "question": ("", " ", None),
            "plan": (None, [], {}),
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.request = _request()
                    self.request[field] = value
                    self.assertRefused(f"^{field}")

    def test_unknown_fields_are_refused(self) -> None:
        self.request["plan"]["extra"] = "hidden"
        self.assertRefused("plan: unknown field 'extra'")
        self.request = _request()
        self.request["valid_replies"] = ["Merge it"]
        self.assertRefused("request: unknown field 'valid_replies'")

    def test_merge_command_is_locked_to_this_pr_and_head(self) -> None:
        for command in (
            MERGE.replace("pull/12", "pull/13"),
            MERGE.replace(HEAD, "b" * 40),
            MERGE.split(" --match")[0],
            MERGE + " && true",
        ):
            with self.subTest(command=command):
                self.request["plan"]["merge_command"] = command
                self.assertRefused("plan.merge_command")

    def test_text_must_show_every_structured_value(self) -> None:
        def merge_command(plan):
            plan["text"] = plan["text"].replace(HEAD, HEAD[:7])

        def execution_id(plan):  # shown only as part of a longer id
            plan["execution_records"][0]["execution_id"] = "2026_12_22"

        def resolution(plan):
            plan["work_items"][0]["resolution"] = "Abandoned"

        def command(plan):
            plan["commands"] = ["true"]

        def thread(plan):
            plan["deferred_threads"] = ["T1"]

        def record(plan):
            plan["execution_records"][0]["session_transcript"] = "claude-app:9"

        def partial_id(plan):  # WI-ALPHA is shown, WI is only part of it
            plan["work_items"][0]["id"] = "WI"

        def workstream(plan):
            plan["workstreams"] = [{"id": "WS-X", "exit_criteria": ["a"]}]
            plan["text"] += "a"

        def criterion(plan):
            plan["workstreams"] = [{"id": "WI-ALPHA", "exit_criteria": ["Done."]}]

        def blocked(plan):
            plan["blocked_updates"] = [{"id": "WI-ALPHA", "blocked_reason": "waits"}]

        def proposal(plan):
            plan["workstreams"] = [{"id": "WI-ALPHA", "exit_criteria": ["Merge"]}]
            plan["proposals"] = ["PROP-X"]

        for change in (
            merge_command,
            execution_id,
            resolution,
            command,
            thread,
            record,
            partial_id,
            workstream,
            criterion,
            blocked,
            proposal,
        ):
            with self.subTest(change=change.__name__):
                self.request = _request()
                change(self.request["plan"])
                self.assertRefused("plan.text does not show")

    def test_quoted_and_emphasized_values_count_as_shown(self) -> None:
        plan = self.request["plan"]
        plan["text"] += "> long\n> criterion\n\n_Works._ __x\n"
        plan["text"] += "WS-A\n"
        plan["workstreams"] = [
            {"id": "WS-A", "exit_criteria": ["long criterion", "Works."]}
        ]
        self.build()

    def test_values_with_a_leading_greater_than_count_as_shown(self) -> None:
        values = (">= 90% covered", "coverage >= 80%", "> 5 runs")
        for prefix in ("", "> "):
            with self.subTest(prefix=prefix):
                self.request = _request()
                plan = self.request["plan"]
                plan["text"] += f"WS-A\n{prefix}>= 90% covered\n\n"
                plan["text"] += f"{prefix}coverage\n{prefix}>= 80%\n\n> 5 runs\n"
                plan["workstreams"] = [{"id": "WS-A", "exit_criteria": list(values)}]
                self.build()

    def test_bold_values_count_as_shown_but_name_parts_do_not(self) -> None:
        plan = self.request["plan"]
        plan["workstreams"] = [{"id": "WS-A", "exit_criteria": ["All done."]}]
        shown = plan["text"]
        for text in (
            "__WS-A__ __All done.__",
            "WS-A.md. All\ndone.",
            "(work_items/WS-A.md): 'All done.'",
            "| `WS-A` | **All done.** |",
            "|WS-A|All done.|",
            "(“WS-A”), <WS-A>; ‘All done.’!",
            "**[`WS-A`]**: (*'All done.'*)?",
            "[WS-A](https://example.com/x) — All done.",
        ):
            with self.subTest(text=text):
                plan["text"] = shown + text
                self.build()
        for name in (
            "x__WS-A__",
            "WS-A__x",
            "`WS-A__`",
            "`__WS-A`",
            "_WS-A",
            "WS-A_",
            "__WS-A__.py",
            "`_x` WS-A_",
            "WS-A.2",
            "WS-A/b",
            "WS-A:2",
            "WS-A+b",
            "WS-A.md.bak",
            "WS-A.md/x",
            "WS-A\\_2",
            "WS-A\u2011b",
            "x.WS-A",
            "2:WS-A",
            "x,WS-A",
            "WS-A,WS-B",
            "WS-A–2",
            "x–WS-A",
            "| _x | WS-A_ |",
            "WS-A\u0338",
        ):
            text = name + " All done."
            with self.subTest(text=text):
                plan["text"] = shown + text
                self.assertRefused("does not show 'WS-A'")

    def test_values_do_not_run_across_paragraphs(self) -> None:
        plan = self.request["plan"]
        plan["workstreams"] = [{"id": "WS-A", "exit_criteria": ["coverage 80%"]}]
        shown = plan["text"] + "WS-A\n\n"
        for text in ("coverage\n\n80%", "coverage\n> 80%"):
            with self.subTest(text=text):
                plan["text"] = shown + text
                self.assertRefused("does not show 'coverage 80%'")

    def test_commands_are_shown_only_as_written(self) -> None:
        plan = self.request["plan"]
        shown = plan["text"]
        plan["commands"] = ["rm a_b | wc"]
        for text in (
            "    rm a_b | wc",
            "> ```\n> rm a_b | wc\n> ```",
            "Run `rm a_b | wc`.",
            "Run ``rm a_b | wc``, then `x`",
            "| 1 | `rm a_b \\| wc` |",
        ):
            with self.subTest(text=text):
                plan["text"] = shown + text
                self.build()
        for text in (
            "rm a_b | wc -l",
            "sudo rm a_b | wc",
            "sudo \\\nrm a_b | wc",
            "rm a_b | wc \\",
            "Run rm a_b | wc now",
            "rm a_b |\nwc",
            "rm _a_b_ | wc",
            "`rm a_b | wc -l`",
            "`rm a_b \\| wc`",
            "`x`rm a_b | wc`y`",
            "`x``rm a_b | wc`",
            "sudo \\\n`rm a_b | wc`",
        ):
            with self.subTest(text=text):
                plan["text"] = shown + text
                self.assertRefused("as a whole line or code span")

    def test_a_proposal_needs_a_workstream_closeout(self) -> None:
        self.request["plan"]["proposals"] = ["PROP-X"]
        self.request["plan"]["text"] += "PROP-X"
        self.assertRefused("plan.proposals: needs a workstream")

    def test_record_action_is_checked(self) -> None:
        self.request["plan"]["execution_records"][0]["action"] = "delete"
        self.assertRefused("action: must be one of")

    def test_messages_escape_and_cut_untrusted_input(self) -> None:
        for field, value in (("\x1b[2J\nrow", 1), ("gate", "\x1b" * 5000)):
            self.request = _request()
            self.request[field] = value
            with self.assertRaises(question_record.RecordError) as caught:
                self.build()
            self.assertTrue(str(caught.exception).isprintable())
            self.assertLess(len(str(caught.exception)), 200)

    def test_clearing_a_blocker_needs_no_reason(self) -> None:
        self.request["plan"]["blocked_updates"] = [
            {"id": "WI-ALPHA", "blocked_reason": None}
        ]
        self.build()

    def test_workstream_needs_exit_criteria(self) -> None:
        self.request = _request(workstream=True)
        self.request["plan"]["workstreams"][0]["exit_criteria"] = []
        self.assertRefused("exit_criteria: must not be empty")

    def test_hidden_characters_are_refused(self) -> None:
        hidden = (
            "\x1b\r\x7f\x9b\u202e\u2066\ud800\u200b\u200d\ufeff\u00ad\u2028\u3164"
            "\u034f\u1160\u17b4\u180b\u2800\ufe00\ufe0e\uffa0\ue000\u0378\U000e0100\U000e0041\ufffc\U0001d159"
        )
        for char in hidden:
            with self.subTest(char=ascii(char)):
                self.request = _request()
                self.request["plan"]["text"] += char
                self.assertRefused("hidden character")

    def test_emoji_selector_is_allowed_only_after_a_symbol(self) -> None:
        text = self.request["plan"]["text"]
        self.request["plan"]["text"] = (
            text + "\u26a0\ufe0f \u2705 \u2194\ufe0f 1\ufe0f\u20e3"
            " \u2139\ufe0f \u303d\ufe0f \u2934\ufe0f"
        )
        self.build()
        for ending in ("a\ufe0f", "+\ufe0f", " \ufe0f", "\u26a0\ufe0f\ufe0f"):
            with self.subTest(ending=ascii(ending)):
                self.request["plan"]["text"] = text + ending
                self.assertRefused(r"hidden character U\+FE0F")

    def test_ttl_is_bounded(self) -> None:
        self.build(ttl=question_record.MAX_TTL)
        for ttl in (
            datetime.timedelta(0),
            question_record.MAX_TTL + datetime.timedelta(seconds=1),
        ):
            with self.assertRaisesRegex(question_record.RecordError, "expires_at"):
                self.build(ttl=ttl)


class StoreTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = pathlib.Path(temporary.name) / "state" / "gates"

    def publish(self, **kwargs) -> question_record.Published:
        kwargs = {"now": NOW, **kwargs}
        return question_record.publish(_request(), directory=self.directory, **kwargs)

    def test_round_trip(self) -> None:
        published = self.publish()
        self.assertEqual(question_record.load_record(published.path), published.record)
        self.assertEqual(
            [path.name for path in self.directory.iterdir()],
            [f"{published.record['id']}.json"],
        )

    @unittest.skipIf(os.name == "nt", "POSIX file modes")
    def test_files_are_private(self) -> None:
        published = self.publish()
        self.assertEqual(stat.S_IMODE(published.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)

    def test_edited_record_is_refused(self) -> None:
        def text(record):
            record["plan"]["text"] += "more"

        def replies(record):
            record["valid_replies"].append("Anything")

        def nonce(record):
            record["nonce"] = "f" * 32

        def expiry(record):
            record["expires_at"] = "2027-12-22T22:52:25Z"

        def version(record):
            record["schema_version"] = True

        for change, reason in (
            (text, "plan_hash"),
            (replies, "valid_replies"),
            (nonce, "id"),
            (expiry, "expires_at"),
            (version, "schema_version"),
        ):
            with self.subTest(change=change.__name__):
                published = self.publish()
                record = copy.deepcopy(published.record)
                change(record)
                published.path.write_text(json.dumps(record))
                with self.assertRaisesRegex(question_record.RecordError, reason):
                    question_record.load_record(published.path)

    def test_renamed_record_is_refused(self) -> None:
        published = self.publish()
        renamed = published.path.with_name("gq-20261222T205225Z-000000000000.json")
        published.path.rename(renamed)
        with self.assertRaisesRegex(question_record.RecordError, "file name"):
            question_record.load_record(renamed)

    def test_duplicate_keys_are_refused(self) -> None:
        with self.assertRaisesRegex(question_record.RecordError, "duplicate"):
            question_record.parse_json('{"a": 1, "a": 2}')

    def test_list_pending(self) -> None:
        old = self.publish(now=NOW - datetime.timedelta(hours=2))
        first = self.publish(now=NOW - datetime.timedelta(minutes=5))
        second = self.publish()
        (self.directory / f"{first.record['id']}.answer.json").write_text("{}")
        (self.directory / "notes.json").write_text("{}")
        broken = self.directory / "gq-20261222T205225Z-000000000000.json"
        broken.write_text("{}")
        future = self.publish(now=NOW + datetime.timedelta(minutes=1))
        before = sorted(self.directory.iterdir())

        listing = question_record.list_pending(self.directory, now=NOW)

        self.assertEqual(listing.pending, [first.record, second.record])
        self.assertEqual(listing.expired, 1)
        self.assertEqual({path for path, _ in listing.invalid}, {broken, future.path})
        self.assertEqual(sorted(self.directory.iterdir()), before)
        self.assertTrue(old.path.exists())

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs named pipes")
    def test_a_named_pipe_is_invalid_and_does_not_block(self) -> None:
        self.directory.mkdir(parents=True)
        pipe = self.directory / "gq-20261222T205225Z-000000000000.json"
        os.mkfifo(pipe)
        # In a child process, so that a regression times out instead of hanging.
        code = (
            "import datetime, pathlib, sys\n"
            "from lrh.approval import question_record\n"
            "now = datetime.datetime.now(datetime.timezone.utc)\n"
            "found = question_record.list_pending(pathlib.Path(sys.argv[1]), now=now)\n"
            "print(found.invalid[0][1])\n"
        )
        env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
        result = subprocess.run(
            [sys.executable, "-c", code, str(self.directory)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not a regular file", result.stdout)

    def test_list_does_not_create_the_directory(self) -> None:
        listing = question_record.list_pending(self.directory, now=NOW)
        self.assertEqual(listing.pending, [])
        self.assertFalse(self.directory.exists())

    def test_gates_dir_follows_xdg(self) -> None:
        self.assertEqual(
            question_record.gates_dir({"XDG_STATE_HOME": "/state"}),
            pathlib.Path("/state/lrh/gates"),
        )
        self.assertEqual(
            question_record.gates_dir({}),
            pathlib.Path("~/.local/state/lrh/gates").expanduser(),
        )


class ApprovalCliTest(unittest.TestCase):
    """`lrh approval` run as a subprocess against a temporary state root."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = pathlib.Path(temporary.name)
        self.gates = self.root / "lrh" / "gates"

    def _lrh(self, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = (
            str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
        )
        env["XDG_STATE_HOME"] = str(self.root)
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", "approval", *args],
            check=False,
            capture_output=True,
            text=True,
            input=stdin,
            env=env,
        )

    def test_publish_then_list(self) -> None:
        source = self.root / "request.json"
        source.write_text(json.dumps(_request()))
        published = self._lrh("publish", "--input", str(source))
        self.assertEqual(published.returncode, 0, published.stderr)
        record_id = published.stdout.strip()
        self.assertTrue((self.gates / f"{record_id}.json").is_file())

        listed = self._lrh("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        for shown in (record_id, "example-org/alpha#12", "lrh-land-step-6", "expires"):
            self.assertIn(shown, listed.stdout)
        data = json.loads(self._lrh("list", "--format", "json").stdout)
        self.assertEqual(
            set(data["pending"][0]),
            {"id", "repository", "pr", "gate", "created_at", "expires_at"},
        )
        self.assertEqual((data["expired"], data["invalid"]), (0, []))

    def test_publish_json_from_stdin(self) -> None:
        result = self._lrh(
            "publish",
            "--input",
            "-",
            "--ttl-minutes",
            "5",
            "--format",
            "json",
            stdin=json.dumps(_request()),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        record = question_record.load_record(pathlib.Path(data.pop("path")))
        self.assertEqual(data, {key: record[key] for key in data})

    def test_unsettled_input_exits_one_and_writes_nothing(self) -> None:
        request = _request()
        request["plan"]["work_items"][0]["resolution"] = None
        result = self._lrh("publish", "--input", "-", stdin=json.dumps(request))
        self.assertEqual(result.returncode, 1)
        self.assertIn("ask live", result.stderr)
        self.assertFalse(self.gates.exists())

    def test_bad_input_exits_two(self) -> None:
        good = json.dumps(_request())
        for args, stdin in (
            (("--input", "-"), "not json"),
            (("--input", str(self.root / "missing.json")), ""),
            (("--input", "-", "--ttl-minutes", "0"), good),
            (("--input", "-", "--ttl-minutes", "1441"), good),
        ):
            with self.subTest(args=args):
                result = self._lrh("publish", *args, stdin=stdin)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith("error: "), result.stderr)
                self.assertFalse(self.gates.exists())

    def test_empty_list(self) -> None:
        result = self._lrh("list")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "No pending gate questions.\n")
        self.assertFalse(self.gates.exists())


if __name__ == "__main__":
    unittest.main()

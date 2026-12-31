import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from lrh import closing_question_hook as hook


def _git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def _work_item(
    work_item_id: str,
    *,
    status: str = "proposed",
    blocked: str | None = "false",
    blocked_reason: str = "null",
    depends_on: str = "[]",
) -> str:
    lines = ["---", f"id: {work_item_id}", f"status: {status}"]
    if blocked is not None:
        lines.append(f"blocked: {blocked}")
    lines += [f"blocked_reason: {blocked_reason}", f"depends_on: {depends_on}", "---"]
    return "\n".join(lines) + f"\n\n# {work_item_id}\n"


def _wrap_up(ask: str | None = None, labels: tuple[str, ...] = (), **extra) -> dict:
    tool_input: dict = {"recap": "Done."}
    if ask is not None:
        tool_input["ask"] = ask
    if labels:
        tool_input["actions"] = [{"label": label} for label in labels]
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": hook.WRAP_UP_TOOL,
        "tool_input": tool_input,
        **extra,
    }


class FindOffersTest(unittest.TestCase):
    def ids(self, ask=None, labels=()):
        return [
            o.work_item_id
            for o in hook.find_offers(_wrap_up(ask, labels)["tool_input"])
        ]

    def test_id_directly_after_command(self):
        self.assertEqual(self.ids("Implement now with /lrh-execute WI-A?"), ["WI-A"])
        self.assertEqual(self.ids("Run `/lrh-implement WI-B-2`?"), ["WI-B-2"])
        self.assertEqual(self.ids("Run /lrh-execute `WI-C`?"), ["WI-C"])

    def test_id_grammar_matches_work_item_validation(self):
        self.assertEqual(self.ids("Run /lrh-execute WI-demo?"), ["WI-demo"])
        self.assertEqual(self.ids("Run /lrh-execute WI-DEMO_TASK?"), ["WI-DEMO_TASK"])

    def test_plugin_forms(self):
        self.assertEqual(self.ids("Run /lrh:lrh-execute WI-A?"), ["WI-A"])
        offers = hook.find_offers({"ask": "Run /lrh:lrh-implement WI-B?"})
        self.assertEqual(offers[0].text, "/lrh:lrh-implement WI-B")

    def test_other_mentions_are_ignored(self):
        self.assertEqual(
            self.ids("Run /lrh-execute WI-READY instead of WI-BLOCKED?"), ["WI-READY"]
        )
        self.assertEqual(self.ids("Run /lrh-execute WS-SKILLS?"), [])
        self.assertEqual(self.ids("See docs/lrh-execute WI-A"), [])

    def test_fallback_when_no_id_follows_a_command(self):
        self.assertEqual(self.ids("Implement WI-A now with /lrh-execute?"), ["WI-A"])
        self.assertEqual(
            self.ids("Implement WI-A or WI-B now?", ("Run /lrh-execute",)),
            ["WI-A", "WI-B"],
        )
        offers = hook.find_offers(
            {"ask": "Do WI-A?", "actions": [{"label": "/lrh:lrh-implement"}]}
        )
        self.assertEqual(
            offers, [hook.Offer("WI-A", "/lrh:lrh-implement", fallback=True)]
        )

    def test_no_fallback_without_a_command(self):
        self.assertEqual(self.ids("Implement WI-A now?", ("Yes",)), [])

    def test_workstream_offer_turns_the_fallback_off(self):
        self.assertEqual(self.ids("WI-A landed. Run /lrh-execute WS-SKILLS next?"), [])
        self.assertEqual(
            self.ids("Run /lrh-execute WS-S or /lrh-execute WI-B?"), ["WI-B"]
        )

    def test_command_boundaries(self):
        for text in (
            "See /lrh-implementation for WI-A",
            "Read /lrh-execute/SKILL.md for WI-A",
            "Open /lrh-execute.md for WI-A",
            "See docs/lrh-execute for WI-A",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.ids(text), [])
        self.assertEqual(self.ids("Do WI-A with /lrh-execute."), ["WI-A"])

    def test_placeholder_is_not_an_id(self):
        self.assertEqual(self.ids("Run /lrh-execute <WI-ID>?"), [])

    def test_labels_and_dedup(self):
        self.assertEqual(
            self.ids(
                "Run /lrh-execute WI-A?",
                ("/lrh-execute WI-A", "Then /lrh-implement WI-B"),
            ),
            ["WI-A", "WI-B"],
        )

    def test_malformed_input(self):
        self.assertEqual(hook.find_offers(None), [])
        self.assertEqual(
            hook.find_offers({"ask": 3, "actions": ["x", {"label": 4}]}), []
        )


class EvaluateTest(unittest.TestCase):
    def setUp(self) -> None:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-q", "-b", "main")
        _git(self.repo, "config", "user.email", "test@example.com")
        _git(self.repo, "config", "user.name", "Test")
        self.fetches: list[pathlib.Path] = []
        self.fetch_error: str | None = None
        self.write("proposed", "WI-READY", _work_item("WI-READY"))
        self.publish()

    def write(self, bucket: str, work_item_id: str, text: str) -> None:
        for old in (self.repo / "project" / "work_items").glob(f"*/{work_item_id}.md"):
            old.unlink()
        path = self.repo / "project" / "work_items" / bucket / f"{work_item_id}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def publish(self) -> None:
        """Commit the working tree and point origin/main at it."""
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-q", "--allow-empty", "-m", "update")
        _git(self.repo, "update-ref", hook.MAIN_REF, "HEAD")

    def fetch(self, project_root: pathlib.Path) -> None:
        self.fetches.append(project_root)
        if self.fetch_error:
            raise hook.CheckError(self.fetch_error)

    def evaluate(self, payload: dict, cwd: pathlib.Path | None = None) -> str | None:
        payload = dict(payload)
        payload.setdefault("cwd", str(cwd or self.repo))
        return hook.evaluate(payload, fetch=self.fetch)

    def test_allow_ready_item(self):
        self.assertIsNone(
            self.evaluate(_wrap_up("Implement with /lrh-execute WI-READY?"))
        )
        self.assertEqual(self.fetches, [self.repo])

    def test_deny_blocked_quotes_reason_word_for_word(self):
        reason = "Open decision: where the private list of test cases lives"
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason=f'"{reason}"'),
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED now?"))
        self.assertIsNotNone(denial)
        self.assertIn(f'"{reason}"', denial)
        self.assertIn("`/lrh-execute WI-BLOCKED`", denial)
        self.assertIn(
            "After that (not actionable yet): /lrh-execute WI-BLOCKED", denial
        )
        self.assertIn("never in `ask` or a button label", denial)
        self.assertIn("Ask the user about what WI-BLOCKED is waiting on", denial)

    def test_blocked_reason_with_quotes_is_kept_as_written(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item(
                "WI-BLOCKED", blocked="true", blocked_reason="'Decide \"X\" first'"
            ),
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED?"))
        self.assertIn('"Decide "X" first"', denial)

    def test_deny_blocked_without_reason(self):
        for reason in ("null", '""', "'   '"):
            with self.subTest(blocked_reason=reason):
                self.write(
                    "proposed",
                    "WI-BLOCKED",
                    _work_item("WI-BLOCKED", blocked="true", blocked_reason=reason),
                )
                self.publish()
                denial = self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED?"))
                self.assertIn("no blocked_reason is recorded", denial)

    def test_deny_blocked_with_non_text_reason(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason="[a, b]"),
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED?"))
        self.assertIn("blocked_reason is not text", denial)

    def test_deny_unreadable_blocked(self):
        for value in ('"false"', "null", "false pending review", None):
            with self.subTest(blocked=value):
                self.write("proposed", "WI-ODD", _work_item("WI-ODD", blocked=value))
                self.publish()
                denial = self.evaluate(_wrap_up("Run /lrh-execute WI-ODD?"))
                self.assertIsNotNone(denial)
                self.assertIn("could not be read", denial)

    def test_bare_yaml_false_spellings_allow(self):
        for value in ("false", "False", "no", "off"):
            with self.subTest(blocked=value):
                self.write("proposed", "WI-OK", _work_item("WI-OK", blocked=value))
                self.publish()
                self.assertIsNone(self.evaluate(_wrap_up("Run /lrh-execute WI-OK?")))

    def test_deny_unreadable_frontmatter(self):
        self.write("proposed", "WI-BAD", "no frontmatter here\n")
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-BAD?"))
        self.assertIn("could not be read", denial)

    def test_deny_unavailable(self):
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-ABSENT?"))
        self.assertIn("WI-ABSENT is not on origin/main", denial)
        self.write("resolved", "WI-DONE", _work_item("WI-DONE", status="resolved"))
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-DONE?"))
        self.assertIn("`status: resolved` on origin/main", denial)

    def test_reads_origin_main_not_working_tree(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason='"Open"'),
        )
        self.publish()
        # A local, unpublished change that clears the flag does not count.
        self.write("proposed", "WI-BLOCKED", _work_item("WI-BLOCKED"))
        _git(self.repo, "commit", "-q", "-am", "local unblock")
        self.assertIsNotNone(self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED?")))
        _git(self.repo, "update-ref", hook.MAIN_REF, "HEAD")
        self.assertIsNone(self.evaluate(_wrap_up("Run /lrh-execute WI-BLOCKED?")))

    def test_state_is_read_live_on_every_call(self):
        self.write(
            "proposed",
            "WI-X",
            _work_item("WI-X", blocked="true", blocked_reason='"Decide X"'),
        )
        self.publish()
        payload = _wrap_up("Run /lrh-execute WI-X?")
        self.assertIn('"Decide X"', self.evaluate(payload))
        self.write("proposed", "WI-X", _work_item("WI-X"))
        self.publish()
        self.assertIsNone(self.evaluate(payload))
        self.assertEqual(len(self.fetches), 2)

    def test_dependencies(self):
        self.write(
            "proposed", "WI-CHILD", _work_item("WI-CHILD", depends_on="[WI-PARENT]")
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-CHILD?"))
        self.assertIn("depends on WI-PARENT, which is not on origin/main", denial)

        self.write("active", "WI-PARENT", _work_item("WI-PARENT", status="active"))
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-CHILD?"))
        self.assertIn("WI-PARENT, which is `status: active`", denial)

        self.write("resolved", "WI-PARENT", _work_item("WI-PARENT", status="resolved"))
        self.publish()
        self.assertIsNone(self.evaluate(_wrap_up("Run /lrh-execute WI-CHILD?")))

    def test_deny_dependency_with_unreadable_file(self):
        self.write(
            "proposed", "WI-CHILD", _work_item("WI-CHILD", depends_on="[WI-PARENT]")
        )
        self.write("resolved", "WI-PARENT", "no frontmatter\n")
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-CHILD?"))
        self.assertIn("WI-PARENT, whose file on origin/main could not be read", denial)

    def test_deny_unreadable_depends_on(self):
        for value in ("WI-P", "null", ""):
            with self.subTest(depends_on=value):
                self.write(
                    "proposed", "WI-CHILD", _work_item("WI-CHILD", depends_on=value)
                )
                self.publish()
                denial = self.evaluate(_wrap_up("Run /lrh-execute WI-CHILD?"))
                self.assertIn("`depends_on` on origin/main is not a list", denial)

    def test_lowercase_and_underscore_ids_are_checked(self):
        self.write(
            "proposed", "WI-demo_task", _work_item("WI-demo_task", blocked="true")
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-demo_task?"))
        self.assertIn("WI-demo_task is marked blocked", denial)

    def test_deny_fetch_failed(self):
        self.fetch_error = "git fetch origin main failed: could not resolve host"
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-READY?"))
        self.assertIn("could not resolve host", denial)
        self.assertIn("origin/main could not be checked", denial)

    def test_plugin_command_form(self):
        self.write("proposed", "WI-BLOCKED", _work_item("WI-BLOCKED", blocked="true"))
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh:lrh-execute WI-BLOCKED?"))
        self.assertIn("`/lrh:lrh-execute WI-BLOCKED`", denial)
        self.assertIsNotNone(
            self.evaluate(_wrap_up("Next?", ("/lrh:lrh-implement WI-BLOCKED",)))
        )

    def test_no_work_item_named_does_not_fetch(self):
        for payload in (
            _wrap_up(),
            _wrap_up("Run /lrh-execute next?", ("Run /lrh-execute",)),
            _wrap_up("Land PR 12 first?", ("Land it",)),
        ):
            self.assertIsNone(self.evaluate(payload))
        self.assertEqual(self.fetches, [])

    def test_non_wrap_up_tool(self):
        payload = _wrap_up("Run /lrh-execute WI-ABSENT?")
        payload["tool_name"] = "mcp__ccd_turn__update_plan"
        self.assertIsNone(self.evaluate(payload))
        payload["tool_name"] = "AskUserQuestion"
        self.assertIsNone(self.evaluate(payload))
        self.assertEqual(self.fetches, [])

    def test_non_lrh_cwd(self):
        outside = self.root / "elsewhere"
        outside.mkdir()
        self.assertIsNone(
            self.evaluate(_wrap_up("Run /lrh-execute WI-ABSENT?"), outside)
        )
        self.assertEqual(self.fetches, [])

    def test_cwd_with_null_byte_makes_no_decision(self):
        payload = _wrap_up("Run /lrh-execute WI-ABSENT?", cwd="bad\x00path")
        self.assertIsNone(hook.evaluate(payload, fetch=self.fetch))

    def test_nested_project_reads_its_own_subdirectory(self):
        nested = self.repo / "sub"
        path = nested / "project" / "work_items" / "proposed" / "WI-NESTED.md"
        path.parent.mkdir(parents=True)
        path.write_text(_work_item("WI-NESTED", blocked="true", blocked_reason='"N"'))
        ready = nested / "project" / "work_items" / "proposed" / "WI-NREADY.md"
        ready.write_text(_work_item("WI-NREADY"))
        self.publish()
        denial = self.evaluate(_wrap_up("Run /lrh-execute WI-NESTED?"), nested)
        self.assertIn('marked blocked on origin/main: "N"', denial)
        self.assertIsNone(
            self.evaluate(_wrap_up("Run /lrh-execute WI-NREADY?"), nested)
        )
        # The repository root's own items are not the nested project's.
        self.assertIn(
            "WI-READY is not on origin/main",
            self.evaluate(_wrap_up("Run /lrh-execute WI-READY?"), nested),
        )

    def test_subdirectory_cwd_finds_project(self):
        sub = self.repo / "project" / "work_items"
        self.assertIsNotNone(
            self.evaluate(_wrap_up("Run /lrh-execute WI-ABSENT?"), sub)
        )

    def test_fallback_denies_blocked_item_with_its_own_wording(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason='"Decide X"'),
        )
        self.publish()
        denial = self.evaluate(_wrap_up("Implement WI-BLOCKED now with /lrh-execute?"))
        self.assertIn('"Decide X"', denial)
        self.assertIn("has a bare `/lrh-execute`", denial)
        self.assertIn("Do not offer to run it", denial)
        self.assertIn("remove the bare command", denial)

    def test_fallback_skips_resolved_but_adjacent_offer_does_not(self):
        self.write("resolved", "WI-DONE", _work_item("WI-DONE", status="resolved"))
        self.publish()
        self.assertIsNone(
            self.evaluate(_wrap_up("WI-DONE merged. Run /lrh-execute next?"))
        )
        self.assertIsNotNone(self.evaluate(_wrap_up("Run /lrh-execute WI-DONE?")))

    def test_fallback_denies_item_absent_from_origin_main(self):
        denial = self.evaluate(_wrap_up("Do WI-ABSENT with /lrh-execute?"))
        self.assertIn("WI-ABSENT is not on origin/main", denial)

    def test_fallback_fetch_failure_wording(self):
        self.fetch_error = "offline"
        denial = self.evaluate(_wrap_up("Do WI-READY with /lrh-execute?"))
        self.assertIn("names WI-READY and has a bare `/lrh-execute`", denial)
        self.assertIn("remove the bare command", denial)

    def test_workstream_offer_does_not_fetch(self):
        self.assertIsNone(
            self.evaluate(_wrap_up("WI-X landed. Run /lrh-execute WS-S next?"))
        )
        self.assertEqual(self.fetches, [])

    def test_mixed_question_offering_ready_item_allows(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason='"Open"'),
        )
        self.publish()
        ask = "Run /lrh-execute WI-READY instead of WI-BLOCKED?"
        self.assertIsNone(self.evaluate(_wrap_up(ask, ("Yes, run it", "Not now"))))
        self.assertIsNone(self.evaluate(_wrap_up(ask, ("Run /lrh-execute", "Not now"))))

    def test_after_that_wording_in_ask_still_denies(self):
        self.write(
            "proposed",
            "WI-BLOCKED",
            _work_item("WI-BLOCKED", blocked="true", blocked_reason='"Open"'),
        )
        self.publish()
        ask = (
            "Decide the open question first? "
            "After that (not actionable yet): /lrh-execute WI-BLOCKED"
        )
        self.assertIsNotNone(self.evaluate(_wrap_up(ask)))

    def test_one_fetch_for_several_ids_and_first_failure_wins(self):
        self.write("proposed", "WI-B1", _work_item("WI-B1", blocked="true"))
        self.publish()
        denial = self.evaluate(
            _wrap_up(
                "Run /lrh-execute WI-READY?",
                ("/lrh-execute WI-B1", "/lrh-execute WI-ABSENT"),
            )
        )
        self.assertIn("WI-B1 is marked blocked", denial)
        self.assertEqual(len(self.fetches), 1)

    def test_real_fetch_failure_denies(self):
        # No `origin` remote configured: the real fetch fails without network.
        payload = _wrap_up("Run /lrh-execute WI-READY?", cwd=str(self.repo))
        denial = hook.evaluate(payload)
        self.assertIn("git fetch origin main failed", denial)


class FetchCommandTest(unittest.TestCase):
    def test_fetches_only_main_into_origin_main(self):
        calls = []

        def git(args, cwd, timeout):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "", "")

        hook.fetch_origin_main(pathlib.Path("/repo"), git)
        self.assertEqual(calls[0][0], "fetch")
        self.assertEqual(calls[0][-2:], ["origin", f"+refs/heads/main:{hook.MAIN_REF}"])

    def test_failure_raises_check_error(self):
        def git(args, cwd, timeout):
            return subprocess.CompletedProcess(args, 128, "", "fatal: offline\n")

        with self.assertRaisesRegex(hook.CheckError, "fatal: offline"):
            hook.fetch_origin_main(pathlib.Path("/repo"), git)


class RunGitTest(unittest.TestCase):
    def test_undecodable_output_does_not_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            _git(repo, "init", "-q")
            blob = (
                subprocess.run(
                    ["git", "hash-object", "-w", "--stdin"],
                    cwd=repo,
                    input=b"\xff\xfe not utf-8\n",
                    capture_output=True,
                    check=True,
                )
                .stdout.decode()
                .strip()
            )
            result = hook.run_git(["cat-file", "-p", blob], repo, 10)
        self.assertEqual(result.returncode, 0)
        self.assertIn("not utf-8", result.stdout)
        self.assertIn("\ufffd", result.stdout)


class GitEnvTest(unittest.TestCase):
    def test_leaves_user_ssh_setup_alone(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            env = hook._git_env()
        self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
        self.assertNotIn("GIT_SSH_COMMAND", env)


class RunTest(unittest.TestCase):
    def test_deny_output_shape(self):
        with mock.patch.object(hook, "evaluate", return_value="why"):
            output = json.loads(hook.run(json.dumps(_wrap_up("x"))))
        self.assertEqual(
            output,
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": "why",
                }
            },
        )

    def test_no_decision_prints_nothing(self):
        self.assertEqual(hook.run(json.dumps({"tool_name": "Bash"})), "")
        self.assertEqual(hook.run("not json"), "")


if __name__ == "__main__":
    unittest.main()

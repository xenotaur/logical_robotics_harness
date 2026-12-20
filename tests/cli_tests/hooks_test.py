import io
import json
import tempfile
import unittest
from unittest import mock

from lrh import closing_question_hook
from lrh.cli import hooks, main
from tests import testing_support


class HooksCliTest(unittest.TestCase):
    def run_main(self, argv, stdin_text):
        with (
            mock.patch("sys.argv", ["lrh", *argv]),
            mock.patch("sys.stdin", io.StringIO(stdin_text)),
            testing_support.capture_output() as captured,
        ):
            with self.assertRaises(SystemExit) as raised:
                main.main()
        return raised.exception.code, captured.stdout.getvalue()

    def test_closing_question_prints_deny(self):
        with mock.patch.object(
            closing_question_hook, "evaluate", return_value="blocked"
        ):
            code, out = self.run_main(["hooks", "closing-question"], "{}")
        self.assertEqual(code, 0)
        decision = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertEqual(decision["permissionDecisionReason"], "blocked")

    def test_closing_question_no_decision_prints_nothing(self):
        with tempfile.TemporaryDirectory() as outside:
            payload = {
                "tool_name": closing_question_hook.WRAP_UP_TOOL,
                "cwd": outside,
                "tool_input": {"ask": "Run /lrh-execute WI-X?"},
            }
            code, out = self.run_main(
                ["hooks", "closing-question"], json.dumps(payload)
            )
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_requires_subcommand(self):
        with testing_support.capture_output(), self.assertRaises(SystemExit) as raised:
            hooks.run_hooks_cli([], prog="lrh hooks")
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

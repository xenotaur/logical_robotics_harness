"""CLI handler for `lrh hooks`: opt-in Claude Code hook commands."""

from __future__ import annotations

import argparse
import sys

from lrh import closing_question_hook


def _build_parser(prog: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Opt-in Claude Code hook commands. Each reads a hook payload "
        "on stdin and prints a hook decision, or nothing.",
    )
    subparsers = parser.add_subparsers(dest="hooks_command", required=True)
    subparsers.add_parser(
        "closing-question",
        help="PreToolUse hook for mcp__ccd_turn__wrap_up: deny a closing "
        "question that offers /lrh-execute or /lrh-implement for a work item "
        "/lrh-execute would stop on.",
        description=(
            "Reads a Claude Code PreToolUse payload on stdin. For "
            "mcp__ccd_turn__wrap_up only, when `ask` or a button label offers "
            "/lrh-execute WI-X or /lrh-implement WI-X (or /lrh:lrh-execute, "
            "/lrh:lrh-implement), fetches origin/main once and denies if WI-X "
            "is not proposed there, is not marked `blocked: false`, or has a "
            "depends_on entry that is not resolved. If a command is present but "
            "no WI-* or WS-* ID directly follows any command, every WI-* ID in "
            "the box is checked, skipping resolved ones. Prints the deny "
            "decision as JSON, or nothing for no decision. Outside an LRH "
            "project it makes no decision. Always exits 0."
        ),
    )
    return parser


def run_hooks_cli(argv: list[str], prog: str) -> int:
    """Run `lrh hooks` and return the process exit code."""
    args = _build_parser(prog).parse_args(argv)
    if args.hooks_command == "closing-question":
        output = closing_question_hook.run(sys.stdin.read())
        if output:
            print(output)
        return 0
    raise AssertionError(f"unhandled hooks command: {args.hooks_command}")

"""Regression coverage: a blocked work item stops /lrh-execute; skills set the flag.

`WI-EXECUTE-BLOCKED-WI-STOP`. The skills are prose, so these tests pin the
instructions in every install target: `/lrh-execute` Step 1 stops on a work
item marked `blocked: true` on `origin/main` (before readiness and before a
prompt is minted), and `/lrh-work-item`, `/lrh-closeout` and `/lrh-land`
record an open decision as `blocked: true` plus a `blocked_reason` clause
instead of leaving it in prose. They cannot exercise runtime agent behavior.
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPO_ROOT / "src" / "lrh" / "skills"
INSTALL_ROOTS = (
    SOURCE_ROOT,
    REPO_ROOT / ".claude" / "skills",
    REPO_ROOT / ".agents" / "skills",
    REPO_ROOT / ".gemini" / "plugins" / "lrh" / "skills",
)
FENCE = "```"


def _read(root: pathlib.Path, relative: str) -> str:
    return (root / relative).read_text()


def _flatten(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _example(reference: str, name: str) -> str:
    start = rf"<!-- worked-example:{name}:start -->\n"
    end = rf"<!-- worked-example:{name}:end -->"
    match = re.search(f"{start}(.*?){end}", reference, re.S)
    assert match, f"worked example {name!r} missing from the reference"
    return match.group(1)


def _split_parts(example: str) -> dict[str, str]:
    parts = re.split(r"(?m)^(Immediate next action|Why|After that): ", example)
    return {parts[i]: _flatten(parts[i + 1]) for i in range(1, len(parts), 2)}


def _blocked_snippet(skill: str) -> str:
    for block in re.findall(rf"{FENCE}bash\n(.*?){FENCE}", skill, re.S):
        if "verdict=" in block:
            return block
    raise AssertionError("blocked-check snippet missing from lrh-execute Step 1")


def _git(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def _step1(skill: str) -> str:
    start = skill.index("### Step 1 — Resolve the target work item")
    end = skill.index("### Step 1.5")
    return skill[start:end]


class ExecuteBlockedStopTest(unittest.TestCase):
    def test_blocked_check_runs_after_availability_and_before_readiness(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                step1 = _step1(_read(root, "lrh-execute/SKILL.md"))
                wi_case = step1[: step1.index("**Given `WS-ID`:**")]
                availability = wi_case.index("**Prerequisite lifecycle check**")
                blocked = wi_case.index("**Blocked check**")
                readiness = wi_case.index("lrh work-items readiness <WI-ID>")
                self.assertLess(availability, blocked)
                self.assertLess(blocked, readiness)

    def test_blocked_check_reads_origin_main_and_stops_without_minting(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                step1 = _flatten(_step1(_read(root, "lrh-execute/SKILL.md")))
                self.assertIn('git show "origin/main:./$path"', step1)
                self.assertIn("the WI is **blocked: stop**", step1)
                self.assertIn(
                    "do not run the readiness check, mint a prompt ID, or "
                    "proceed to Step 1.5",
                    step1,
                )
                self.assertIn("Do not carry it into the Step 2 gate", step1)
                self.assertIn("stop_reason: work_item_blocked", step1)

    def test_ws_path_skips_a_blocked_candidate_and_lists_its_reason(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                step1 = _flatten(_step1(_read(root, "lrh-execute/SKILL.md")))
                self.assertIn("**Blocked candidates are ineligible too.**", step1)
                self.assertIn(
                    "list each blocked candidate by name with its `blocked_reason`",
                    step1,
                )
                self.assertIn("never folded into the count line", step1)

    def test_journal_and_report_know_the_blocked_stop(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                skill = _flatten(_read(root, "lrh-execute/SKILL.md"))
                self.assertIn(
                    "stop_reason: <open_prerequisite_pr | "
                    "prerequisite_pr_not_identified | work_item_blocked |",
                    skill,
                )
                self.assertIn(
                    "while its prerequisite PR is still open or the WI is blocked",
                    skill,
                )

    def test_worked_example_puts_settling_first_and_execute_last(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                reference = _read(root, "lrh-execute/references/creation-pr-check.md")
                example = _example(reference, "blocked")
                parts = _split_parts(example)
                self.assertEqual(
                    list(parts), ["Immediate next action", "Why", "After that"]
                )
                self.assertIn("decide", parts["Immediate next action"])
                self.assertNotIn("/lrh-execute", parts["Immediate next action"])
                self.assertNotIn("/lrh-land", example)
                self.assertIn("marked blocked", parts["Why"])
                self.assertIn("Open decision:", parts["Why"])
                self.assertIn("/lrh-execute WI-EXAMPLE-SCAN", parts["After that"])
                self.assertIn("not actionable yet", parts["After that"])
                self.assertEqual(example.count("/lrh-execute"), 1)
                self.assertNotIn(FENCE, example)


class BlockedSnippetBehaviorTest(unittest.TestCase):
    """Run Step 1's own blocked-check snippet, in a fresh shell, on a temp repo."""

    FILES = {
        "WI-BLOCKED": (
            "proposed",
            "blocked: true\n"
            'blocked_reason: "Open decision: where it lives; '
            'Open decision: which first"\n',
        ),
        "WI-CAPS": ("proposed", "blocked: True\nblocked_reason: 'Open decision: x'\n"),
        "WI-CLEAR": ("proposed", "blocked: false\nblocked_reason: null\n"),
        "WI-NOFLAG": ("proposed", "blocked_reason: null\n"),
        "WI-BODY": ("proposed", "blocked: false\nblocked_reason: null\n"),
    }

    RAW = {
        "WI-QUOTED": '---\nid: WI-QUOTED\nblocked: "false"\n---\nbody\n',
        "WI-TRAILING": "---\nid: WI-TRAILING\nblocked: false pending review\n---\n",
        "WI-NODELIM": "id: WI-NODELIM\nblocked: false\n---\nbody\n",
        "WI-UNCLOSED": "---\nid: WI-UNCLOSED\nblocked: false\nbody\n",
        "WI-COMMENT": "---\nid: WI-COMMENT\nblocked: true  # waiting\n---\n",
    }

    def setUp(self) -> None:
        self.snippet = _blocked_snippet(_read(SOURCE_ROOT, "lrh-execute/SKILL.md"))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = pathlib.Path(tmp.name)
        _git(self.repo, "init", "-q")
        for wi_id, (status, fields) in self.FILES.items():
            bucket = self.repo / "project" / "work_items" / status
            bucket.mkdir(parents=True, exist_ok=True)
            body = "body\nblocked: true\n" if wi_id == "WI-BODY" else "body\n"
            (bucket / f"{wi_id}.md").write_text(
                f"---\nid: {wi_id}\nstatus: {status}\n{fields}---\n{body}"
            )
        for wi_id, text in self.RAW.items():
            (
                self.repo / "project" / "work_items" / "proposed" / f"{wi_id}.md"
            ).write_text(text)
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-q", "-m", "x")
        _git(self.repo, "update-ref", "refs/remotes/origin/main", "HEAD")

    def _run(self, wi_id: str) -> tuple[str, str]:
        script = self.snippet.replace("<WI-ID>", wi_id)
        out = subprocess.run(
            ["bash", "-c", script],
            cwd=self.repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        line = [ln for ln in out.splitlines() if ln.startswith("verdict=")][-1]
        verdict, reason = re.match(r"verdict=(\S+) reason=(.*)$", line).groups()
        return verdict, reason

    def test_blocked_item_stops_with_its_whole_reason(self) -> None:
        verdict, reason = self._run("WI-BLOCKED")
        self.assertEqual(verdict, "blocked")
        self.assertEqual(
            reason, "Open decision: where it lives; Open decision: which first"
        )

    def test_yaml_boolean_spellings_are_read_as_blocked(self) -> None:
        self.assertEqual(self._run("WI-CAPS"), ("blocked", "Open decision: x"))

    def test_unblocked_item_proceeds_and_body_text_is_ignored(self) -> None:
        self.assertEqual(self._run("WI-CLEAR")[0], "unblocked")
        self.assertEqual(self._run("WI-BODY")[0], "unblocked")

    def test_trailing_yaml_comment_is_ignored(self) -> None:
        self.assertEqual(self._run("WI-COMMENT")[0], "blocked")

    def test_non_boolean_flag_or_malformed_frontmatter_fails_safe(self) -> None:
        for wi_id in ("WI-QUOTED", "WI-TRAILING", "WI-NODELIM", "WI-UNCLOSED"):
            with self.subTest(wi_id=wi_id):
                self.assertEqual(self._run(wi_id)[0], "unknown")

    def test_missing_flag_or_file_fails_safe(self) -> None:
        self.assertEqual(self._run("WI-NOFLAG")[0], "unknown")
        self.assertEqual(self._run("WI-ABSENT")[0], "unknown")


class OpenDecisionWritersTest(unittest.TestCase):
    def test_schema_states_the_clause_format_and_clearing_rule(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                schema = _flatten(
                    _read(root, "lrh-work-item/references/work-item-schema.md")
                )
                self.assertIn("### Several blockers, and clearing them", schema)
                self.assertIn("separated by `; `", schema)
                self.assertIn("never replace the existing reason", schema)
                self.assertIn("only when the last clause is removed", schema)

    def test_work_item_files_an_open_decision_as_blocked(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                skill = _flatten(_read(root, "lrh-work-item/SKILL.md"))
                self.assertIn("8. **Open decisions:**", skill)
                self.assertIn(
                    "unless Step 2 question 8 named an open decision: then set "
                    "`blocked: true`",
                    skill,
                )
                self.assertNotIn(
                    "- [ ] `blocked: false`, `blocked_reason: null`, "
                    "`resolution: null`",
                    skill,
                )

    def test_closeout_marks_a_proposed_item_blocked_and_shows_it(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                skill = _flatten(_read(root, "lrh-closeout/SKILL.md"))
                self.assertIn("**6. Open decisions on proposed work items:**", skill)
                self.assertIn("even under an `AD_HOC` record", skill)
                self.assertIn("never resolved by this action", skill)
                gate = skill[
                    skill.index("### Step 4 — Confirm gate") : skill.index(
                        "### Step 5 — Execute confirmed actions"
                    )
                ]
                self.assertIn("For any WI being marked blocked", gate)
                self.assertIn("**Blocked marks**", skill)
                self.assertLess(
                    skill.index("**Blocked marks**"),
                    skill.index("**Work items** (for each WI marked"),
                )
                self.assertIn(
                    "drop that WI's `resolve and move` action and re-run items "
                    "4–5 on the revised plan",
                    skill,
                )

    def test_closeout_matrix_has_explicit_open_decision_rows(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                workflow = _read(root, "lrh-closeout/references/closeout-workflow.md")
                self.assertIn(
                    "records a decision about it as still open | Mark blocked",
                    workflow,
                )
                self.assertIn("never resolve it", workflow)
                self.assertIn("`AD_HOC` included", workflow)
                self.assertIn("let the user pick", workflow)
                self.assertIn("re-assess the WS and Proposal rows", workflow)
                self.assertIn("Apply before any resolve move of the same WI", workflow)
                self.assertIn(
                    "records one of its listed decisions as settled | Remove "
                    "only that clause",
                    workflow,
                )

    def test_land_previews_the_blocked_mark_and_treats_a_new_one_as_material(
        self,
    ) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                skill = _flatten(_read(root, "lrh-land/SKILL.md"))
                self.assertIn(
                    "any work item to mark blocked for a decision this run "
                    "leaves open",
                    skill,
                )
                self.assertIn(
                    "a blocked mark (or removed clause) not in the preview", skill
                )


if __name__ == "__main__":
    unittest.main()

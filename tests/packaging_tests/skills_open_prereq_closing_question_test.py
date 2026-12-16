"""Regression coverage: report steps ask about open prerequisites first.

`WI-SKILLS-LRH-NEXT-STEP-REPORTING`. The canonical rule lives in
`src/lrh/skills/_shared/lifecycle-chain.md`, which is not installed, so every
report step it governs carries the rule inline, word for word. These tests pin
that copy at each site, in every install target, inside the right step. They
cannot exercise runtime agent behavior.
"""

from __future__ import annotations

import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPO_ROOT / "src" / "lrh" / "skills"
INSTALL_ROOTS = (
    SOURCE_ROOT,
    REPO_ROOT / ".claude" / "skills",
    REPO_ROOT / ".agents" / "skills",
    REPO_ROOT / ".gemini" / "plugins" / "lrh" / "skills",
    REPO_ROOT / "plugins" / "lrh" / "skills",
)
CANONICAL = SOURCE_ROOT / "_shared" / "lifecycle-chain.md"
RULE_START = "**Open prerequisites first**"
RULE_END = "Only when nothing is open may the question offer the work itself."

# (file, heading that opens the report step, heading that ends it or None)
SITES = (
    ("lrh-execute/SKILL.md", "### Step 6 — Report", "## Formatting"),
    ("lrh-land/SKILL.md", "### Step 8 — Run journal", "## Quality Checklist"),
    ("lrh-closeout/SKILL.md", "### Step 8 — Report and commit", "## Quality Checklist"),
    (
        "lrh-work-item/SKILL.md",
        "### 11. Offer workstream update and report",
        "## Quality Checklist",
    ),
    (
        "lrh-work-item/references/lrh-work-item-workflow.md",
        "## Suggested next steps after skill completes",
        "### Path 1",
    ),
    (
        "lrh-proposal/SKILL.md",
        "### 11. Offer follow-on and report",
        "## Quality Checklist",
    ),
    (
        "lrh-workstream/SKILL.md",
        "### 11. Offer follow-on and report",
        "## Quality Checklist",
    ),
    (
        "lrh-work-remains/SKILL.md",
        "### Step 4 — State the next step",
        "### Step 5 — Report",
    ),
)


def _flatten(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rule(text: str) -> str:
    flat = _flatten(text)
    start = flat.index(RULE_START)
    return flat[start : flat.index(RULE_END, start) + len(RULE_END)]


def _section(text: str, heading: str, until: str | None) -> str:
    start = text.index(heading)
    if until is None:
        return text[start:]
    return text[start : text.index(until, start + len(heading))]


class ClosingQuestionRuleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.canonical_text = CANONICAL.read_text()
        self.canonical = _rule(self.canonical_text)

    def test_canonical_rule_covers_every_open_prerequisite_and_the_question(
        self,
    ) -> None:
        for phrase in (
            "a PR that files or reopens it and has not merged",
            "`blocked: true` on it, or a decision this report names as still open",
            "a `depends_on` entry that is not yet `resolved`",
            "the Claude desktop next-step box, an `AskUserQuestion` card",
            "the desktop box is set before the closing text",
            "the question asks about the open item the user must act on first",
            "that dependency's own next step, checked the same way",
            '"After that (not actionable yet)"',
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.canonical)

    def test_canonical_table_names_every_site(self) -> None:
        table = _section(
            self.canonical_text, "### Sites carrying the rule", "## Consuming sites"
        )
        for skill in (
            "/lrh-execute",
            "/lrh-land",
            "/lrh-closeout",
            "/lrh-work-item",
            "/lrh-proposal",
            "/lrh-workstream",
            "/lrh-work-remains",
        ):
            with self.subTest(skill=skill):
                self.assertIn(f"| `{skill}` |", table)

    def test_stale_step_numbers_are_corrected(self) -> None:
        for skill in ("/lrh-proposal", "/lrh-workstream"):
            with self.subTest(skill=skill):
                self.assertIn(
                    f'| `{skill}` | `SKILL.md` — Step 11 "Offer follow-on and report"',
                    self.canonical_text,
                )
                self.assertNotIn(
                    f'| `{skill}` | `SKILL.md` — Step 9 "Offer follow-on',
                    self.canonical_text,
                )

    def test_every_site_carries_the_canonical_rule_inside_its_report_step(
        self,
    ) -> None:
        for root in INSTALL_ROOTS:
            for relative, heading, until in SITES:
                with self.subTest(root=str(root.relative_to(REPO_ROOT)), file=relative):
                    section = _section((root / relative).read_text(), heading, until)
                    self.assertIn(RULE_START, section)
                    self.assertEqual(_rule(section), self.canonical)

    def test_work_remains_ties_open_prs_to_open_work_items(self) -> None:
        for root in INSTALL_ROOTS:
            with self.subTest(root=str(root.relative_to(REPO_ROOT))):
                step = _flatten(
                    _section(
                        (root / "lrh-work-remains/SKILL.md").read_text(),
                        "### Step 4 — State the next step",
                        "### Step 5 — Report",
                    )
                )
                self.assertIn(
                    "When item 5 (open PRs not yet merged) and item 14 (open work "
                    "items) name the same item",
                    step,
                )
                self.assertIn("never implementing the item", step)
                self.assertIn("This skill never offers to act (Step 5)", step)


if __name__ == "__main__":
    unittest.main()

"""Regression coverage: every gate-bearing skill presents its gates the same way.

`WI-GATE-CONFIRM-RENDERING`. The canonical rule lives in
`src/lrh/skills/_shared/gate-presentation.md`, which is not installed, so each
gate-bearing `SKILL.md` carries it word for word in a `## Gate presentation`
section and declares each gate's valid replies inside that gate's step. These
tests pin the rule and a known reply for each gate in every install tree, fail
when a skill with a confirm gate is missing from the list, and check that the
added lines sit outside GATE-DEFINITION regions (they do not compare regions
with an earlier commit). They cannot exercise runtime agent behavior.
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
CANONICAL = SOURCE_ROOT / "_shared" / "gate-presentation.md"
RULE_START = "**Gate presentation**"
RULE_END = "not what it covers or who may answer it."
SECTION = "## Gate presentation"
GATE_REGION = re.compile(
    r"<!-- GATE-DEFINITION -->.*?<!-- /GATE-DEFINITION -->", re.DOTALL
)

# skill -> [(step heading, label used in its Valid replies line, a reply)]
SITES = {
    "lrh-implement": [
        ("### Step 4 — Confirm plan (human gate)", "Step 4 gate", '"Approve plan"')
    ],
    "lrh-closeout": [
        ("### Step 4 — Confirm gate (human gate)", "Step 4 gate", '"Run closeout"')
    ],
    "lrh-work-item": [("### 5. User confirms", "Step 5 gate", '"Write it"')],
    "lrh-workstream": [("### 5. User confirms", "Step 5 gate", '"Write it"')],
    "lrh-proposal": [("### 5. User confirms", "Step 5 gate", '"Write it"')],
    "lrh-create-skill": [("### 4. User confirms", "Step 4 gate", '"Write it"')],
    "lrh-review-response": [
        ("### Step 4 — Confirm gate (human gate)", "Step 4 gate", '"Apply fixes"')
    ],
    "lrh-confirm-fixes": [
        ("### Step 2 — Gather state", "Step 2 empty-thread gate", '"Continue"'),
        ("### Step 4 — Confirm gate (human gate)", "Step 4 gate", '"Resolve these"'),
    ],
    "lrh-readiness": [
        ("### Step 4 — Confirm gate (human gate)", "Step 4 gate", '"Apply edits"')
    ],
    "lrh-doc-audit": [
        ("### Step 7 — Confirm gate (human gate)", "Step 7 gate", '"Write audit"')
    ],
    "lrh-doc-organize": [
        ("### Step 6 — Confirm gate (human gate)", "Step 6 gate", '"Proceed"')
    ],
    "lrh-doc-work": [
        ("### Step 7 — Confirm gate (human gate)", "Step 7 gate", '"Proceed"')
    ],
    "lrh-work-audit": [
        ("### Step 7 — Confirm gate (human gate)", "Step 7 gate", '"Write audit"')
    ],
    "lrh-execute": [
        ("### Step 2 — Chain authorization gate", "Step 2 gate", '"Yes, start"')
    ],
    "lrh-land": [
        ("### Step 2 — Chain authorization gate", "Step 2 gate", '"Yes, start"'),
        (
            "### Step 6 — Merge and closeout (single ask)",
            "Step 6 gate",
            '"Merge, criteria met" · "Merge only"',
        ),
    ],
    "lrh-config-gates": [
        (
            "### Step 3 — Offer field-value changes (its own confirm)",
            "Step 3 gate",
            '"Apply change"',
        ),
        (
            "### Step 3b — Offer to re-confirm stale gates (its own, separate confirm)",
            "Step 3b gate",
            '"Re-stamp"',
        ),
        (
            "### Step 4 — Offer the skip-consent grant (its own, separate confirm)",
            "Step 4 gate",
            '"Grant consent"',
        ),
    ],
    "lrh-config-skills": [
        (
            "### Step 3 — Offer field-value changes (its own confirm)",
            "Step 3 gate",
            '"Apply change"',
        )
    ],
    "lrh-export-claude": [
        ("### Step 3 — State or confirm before writing", "Step 3 gate", '"Export it"')
    ],
    "lrh-export-codex": [
        ("### Step 3 -- Confirm before writing", "Step 3 gate", '"Export it"')
    ],
    "lrh-export-antigravity": [
        ("### Step 2 — State or Confirm Before Writing", "Step 2 gate", '"Export it"')
    ],
}


def _flatten(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rule(text: str) -> str:
    flat = _flatten(text)
    start = flat.index(RULE_START)
    return flat[start : flat.index(RULE_END, start) + len(RULE_END)]


def _step(text: str, heading: str) -> str:
    start = text.index(heading)
    nxt = re.compile(r"^#{2,3} ", re.MULTILINE).search(text, start + len(heading))
    return text[start : nxt.start() if nxt else len(text)]


class GatePresentationRuleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.canonical_text = CANONICAL.read_text()
        self.canonical = _rule(self.canonical_text)

    def test_canonical_rule_covers_placement_choice_stop_and_scope(self) -> None:
        for phrase in (
            "end of your final top-level message",
            "Never leave it inside intermediate tool output",
            "the closing next-step box",
            "with the recommended reply first",
            "Always leave a way to stop and ask for guidance",
            "A reply outside the list is still a reply",
            RULE_END,
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.canonical)

    def test_canonical_table_names_every_site(self) -> None:
        for skill in SITES:
            with self.subTest(skill=skill):
                self.assertIn(f"| `/{skill}` |", self.canonical_text)

    def test_every_site_carries_the_rule_and_declares_replies(self) -> None:
        for root in INSTALL_ROOTS:
            for skill, gates in SITES.items():
                path = root / skill / "SKILL.md"
                with self.subTest(root=str(root.relative_to(REPO_ROOT)), skill=skill):
                    text = path.read_text()
                    self.assertEqual(text.count(SECTION), 1)
                    section = text[text.index(SECTION) :]
                    self.assertEqual(_rule(section), self.canonical)
                    for heading, label, reply in gates:
                        step = _step(text, heading)
                        self.assertIn(f"**Valid replies** ({label};", step)
                        self.assertIn(reply, step)

    def test_every_skill_with_a_confirm_gate_is_listed(self) -> None:
        # A gate step heading, or the "Wait for explicit ..." instruction.
        marker = re.compile(
            r"^#{2,4} .*(confirm gate|user confirms|authorization gate|"
            r"its own confirm|confirm before writing)|wait for explicit",
            re.IGNORECASE | re.MULTILINE,
        )
        for path in sorted(SOURCE_ROOT.glob("*/SKILL.md")):
            if marker.search(path.read_text()):
                with self.subTest(skill=path.parent.name):
                    self.assertIn(path.parent.name, SITES)

    def test_replies_sit_outside_gate_definition_regions(self) -> None:
        for skill in SITES:
            with self.subTest(skill=skill):
                text = (SOURCE_ROOT / skill / "SKILL.md").read_text()
                for region in GATE_REGION.findall(text):
                    self.assertNotIn("**Valid replies**", region)
                    self.assertNotIn(RULE_START, region)


if __name__ == "__main__":
    unittest.main()

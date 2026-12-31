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
    "lrh-work-item": [
        ("### 5. User confirms", "Step 5 gate", '"Write it"'),
        (
            "### 11. Offer workstream update and report",
            "Step 11 workstream update",
            '"Add to workstream"',
        ),
    ],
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
        (
            "### Step 5 — Commit and push (if Step 3 or Step 3b made changes)",
            "Step 5 push gate",
            '"Push it"',
        ),
    ],
    "lrh-config-skills": [
        (
            "### Step 3 — Offer field-value changes (its own confirm)",
            "Step 3 gate",
            '"Apply change"',
        ),
        ("### Step 4 — Commit and push", "Step 4 push gate", '"Push it"'),
    ],
    "lrh-export-claude": [
        ("### Step 3 — State or confirm before writing", "Step 3 gate", '"Export it"')
    ],
    "lrh-export-codex": [
        ("### Step 3 -- Confirm before writing", "Step 3 gate", '"Export it"')
    ],
    "lrh-export-antigravity": [
        ("### Step 2 — State or Confirm Before Writing", "Step 2 gate", '"Export it"'),
        ("### Step 3 — Run Exporter CLI", "Step 3 overwrite confirm", '"Overwrite it"'),
    ],
    "lrh-steward-start": [
        ("### Step 4 — Confirm gate (human gate)", "Step 4 gate", '"Open the run"')
    ],
    "lrh-steward-resume": [
        ("### Step H3 — Confirm gate (human gate)", "Step H3 gate", '"Hand it over"'),
        (
            "### Step R1 — Check the run's state",
            "Step R1, run still open",
            '"Take over anyway"',
        ),
        ("### Step R3 — Confirm gate (human gate)", "Step R3 gate", '"Take over"'),
    ],
}


def _flatten(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rule(text: str) -> str:
    flat = _flatten(text)
    start = flat.index(RULE_START)
    return flat[start : flat.index(RULE_END, start) + len(RULE_END)]


def _unfenced_lines(text: str) -> list[tuple[str, bool]]:
    """Return (line, inside_code_fence) for every line."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append((line, True))
            continue
        out.append((line, fenced))
    return out


def _steps(text: str) -> list[tuple[str, str]]:
    """Split into (### heading, body) chunks, ignoring headings in fences."""
    chunks: list[tuple[str, list[str]]] = []
    for line, fenced in _unfenced_lines(text):
        if not fenced and re.match(r"^#{2,3} ", line):
            chunks.append((line, []))
        elif chunks:
            chunks[-1][1].append(line)
    return [(h, "\n".join(body)) for h, body in chunks if h.startswith("### ")]


GATE_MARKER = re.compile(
    r"wait for explicit|^#{2,4} .*(confirm gate|user confirms|authorization gate|"
    r"its own confirm|confirm before writing)",
    re.IGNORECASE | re.MULTILINE,
)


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
        for path in sorted(SOURCE_ROOT.glob("*/SKILL.md")):
            if GATE_MARKER.search(path.read_text()):
                with self.subTest(skill=path.parent.name):
                    self.assertIn(path.parent.name, SITES)

    def test_every_gate_step_declares_replies(self) -> None:
        # Per gate, not per skill: every step whose heading names a gate or
        # whose body says "Wait for explicit ..." carries a replies line.
        for skill in SITES:
            text = (SOURCE_ROOT / skill / "SKILL.md").read_text()
            for heading, body in _steps(text):
                if GATE_MARKER.search(heading + "\n" + body):
                    with self.subTest(skill=skill, step=heading):
                        self.assertIn("**Valid replies**", body)

    def test_nothing_is_added_inside_a_code_fence(self) -> None:
        for root in INSTALL_ROOTS:
            for skill in SITES:
                text = (root / skill / "SKILL.md").read_text()
                for line, fenced in _unfenced_lines(text):
                    if fenced:
                        with self.subTest(
                            root=str(root.relative_to(REPO_ROOT)), skill=skill
                        ):
                            self.assertNotIn(SECTION, line)
                            self.assertNotIn("**Valid replies**", line)

    def test_replies_sit_outside_gate_definition_regions(self) -> None:
        for skill in SITES:
            with self.subTest(skill=skill):
                text = (SOURCE_ROOT / skill / "SKILL.md").read_text()
                for region in GATE_REGION.findall(text):
                    self.assertNotIn("**Valid replies**", region)
                    self.assertNotIn(RULE_START, region)


if __name__ == "__main__":
    unittest.main()

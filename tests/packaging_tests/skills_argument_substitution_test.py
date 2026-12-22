"""Keep skill bodies free of text that argument substitution would rewrite.

Claude Code replaces ``$0``, ``$1`` and so on in a ``SKILL.md`` body with the
skill's arguments, including inside code blocks. Write ``$(0)`` in awk and
``${1}`` in shell. A backslash escape is not used because other agent backends
read the same source.
"""

import pathlib
import re
import unittest

SKILLS_ROOT = pathlib.Path(__file__).resolve().parents[2] / "src" / "lrh" / "skills"
POSITIONAL = re.compile(r"\$\d")


class SkillArgumentSubstitutionTest(unittest.TestCase):
    def test_no_skill_body_contains_a_positional_placeholder(self) -> None:
        skills = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
        self.assertTrue(skills, f"no skills found under {SKILLS_ROOT}")

        found = [
            f"{path.parent.name}/SKILL.md:{number}: {line.strip()}"
            for path in skills
            for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1
            )
            if POSITIONAL.search(line)
        ]

        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()

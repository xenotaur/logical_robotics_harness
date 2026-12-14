import pathlib
import tempfile
import unittest

from lrh.assist import work_item_prompt_core

work_item_core_parse = work_item_prompt_core.parse_work_item_markdown


class TestWorkItemPromptCore(unittest.TestCase):
    def _write_work_item(
        self,
        root: pathlib.Path,
        *,
        status: str = "proposed",
        blocked_lines: str = "blocked: false\n",
    ) -> pathlib.Path:
        path = root / "WI-EXAMPLE.md"
        path.write_text(
            (
                "---\n"
                "id: WI-EXAMPLE\n"
                "title: Example item\n"
                "type: deliverable\n"
                f"status: {status}\n"
                f"{blocked_lines}"
                "acceptance:\n"
                "  - acceptance from frontmatter\n"
                "---\n\n"
                "## Summary\n\n"
                "One-line summary.\n\n"
                "## Problem\n\n"
                "Current behavior is incomplete.\n\n"
                "## Scope\n\n"
                "- Implement targeted behavior\n"
                "- Keep the diff narrow\n\n"
                "## Out of Scope\n\n"
                "- No broad refactors\n\n"
                "## Required Changes\n\n"
                "- Add implementation\n"
                "- Add focused tests\n"
                "  only where needed for this work item\n\n"
                "## Likely Files\n\n"
                "- `src/lrh/example.py`\n"
                "- `tests/example_test.py`\n\n"
                "## Validation\n\n"
                "- Run `scripts/test`\n\n"
                "## Acceptance Criteria\n\n"
                "- Feature works\n"
            ),
            encoding="utf-8",
        )
        return path

    def test_proposed_item_blocked_on_open_decision_is_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = self._write_work_item(
                pathlib.Path(temp_dir),
                blocked_lines=(
                    "blocked: true\n"
                    'blocked_reason: "open decision: which case to build first"\n'
                ),
            )

            parsed = work_item_core_parse(work_item_path)
            readiness = work_item_prompt_core.evaluate_prompt_readiness(parsed)

            self.assertFalse(readiness.is_ready)
            self.assertIn(
                "work item is marked blocked: open decision: which case to build first",
                readiness.blocking_reasons,
            )

    def test_blocked_item_without_reason_keeps_generic_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = self._write_work_item(
                pathlib.Path(temp_dir),
                status="active",
                blocked_lines="blocked: true\nblocked_reason: null\n",
            )

            parsed = work_item_core_parse(work_item_path)
            readiness = work_item_prompt_core.evaluate_prompt_readiness(parsed)

            self.assertFalse(readiness.is_ready)
            self.assertIn("work item is marked blocked", readiness.blocking_reasons)

    def test_unblocked_item_has_no_blocked_reason(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = self._write_work_item(pathlib.Path(temp_dir))

            parsed = work_item_core_parse(work_item_path)
            readiness = work_item_prompt_core.evaluate_prompt_readiness(parsed)

            self.assertEqual(parsed.blocked_reason, "")
            self.assertFalse(
                any("blocked" in reason for reason in readiness.blocking_reasons)
            )

    def test_pipeline_generates_expected_sections_for_ready_item(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = self._write_work_item(pathlib.Path(temp_dir))

            prompt = work_item_prompt_core.generate_codex_cloud_prompt(
                prompt_id="PROMPT(AD_HOC:TEST)[2026-04-24T20:05:00-04:00]",
                work_item_path=work_item_path,
                style_guide_path="STYLE.md",
            )

            self.assertIn("# ROLE", prompt)
            self.assertIn("# STRICT SCOPE", prompt)
            self.assertIn("# REQUIRED CHANGES", prompt)
            self.assertIn("# DO NOT", prompt)
            self.assertIn("# VALIDATION", prompt)
            self.assertIn("# SUCCESS CRITERIA", prompt)
            self.assertIn("Run `scripts/test`", prompt)
            self.assertIn("Prompt ID: `PROMPT(AD_HOC:TEST)", prompt)
            self.assertIn("If `AGENTS.md` exists, read and follow it.", prompt)
            self.assertIn(
                "Prefer `lrh prompt record-execution` if LRH is installed.", prompt
            )
            self.assertIn(
                "Add focused tests only where needed for this work item", prompt
            )

    def test_parse_recognizes_problem_context_heading_alias(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = pathlib.Path(temp_dir) / "WI-EXAMPLE.md"
            work_item_path.write_text(
                (
                    "---\n"
                    "id: WI-EXAMPLE\n"
                    "title: Example item\n"
                    "type: deliverable\n"
                    "status: proposed\n"
                    "blocked: false\n"
                    "---\n\n"
                    "## Summary\n\n"
                    "One-line summary.\n\n"
                    "## Problem / Context\n\n"
                    "Richer problem context that should feed the objective.\n"
                ),
                encoding="utf-8",
            )

            parsed = work_item_prompt_core.parse_work_item_markdown(work_item_path)

            self.assertEqual(
                parsed.problem,
                "Richer problem context that should feed the objective.",
            )

            data = work_item_prompt_core.build_work_item_prompt_data(
                parsed=parsed,
                readiness=work_item_prompt_core.evaluate_prompt_readiness(parsed),
                prompt_id="PROMPT(AD_HOC:TEST)[2026-04-24T20:05:00-04:00]",
                work_item_path=work_item_path.as_posix(),
                style_guide_path="STYLE.md",
            )
            self.assertEqual(data.objective, parsed.problem)

    def test_readiness_blocks_resolved_items(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = self._write_work_item(
                pathlib.Path(temp_dir), status="resolved"
            )

            prompt = work_item_prompt_core.generate_codex_cloud_prompt(
                prompt_id="PROMPT(AD_HOC:TEST)[2026-04-24T20:05:00-04:00]",
                work_item_path=work_item_path,
                style_guide_path="STYLE.md",
            )

            self.assertIn("# Work Item Not Ready for Codex Implementation", prompt)
            self.assertIn("status 'resolved' is not implementation-ready", prompt)

    def test_parse_requires_boolean_blocked_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = pathlib.Path(temp_dir) / "WI-EXAMPLE.md"
            work_item_path.write_text(
                (
                    "---\n"
                    "id: WI-EXAMPLE\n"
                    "title: Example item\n"
                    "type: deliverable\n"
                    "status: proposed\n"
                    'blocked: "false"\n'
                    "---\n\n"
                    "## Summary\n\n"
                    "Body.\n"
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                ValueError, "work item frontmatter field 'blocked' must be a bool"
            ):
                work_item_prompt_core.parse_work_item_markdown(work_item_path)

    def test_missing_required_sections_make_item_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work_item_path = pathlib.Path(temp_dir) / "WI-EXAMPLE.md"
            work_item_path.write_text(
                (
                    "---\n"
                    "id: WI-EXAMPLE\n"
                    "title: Example item\n"
                    "type: deliverable\n"
                    "status: proposed\n"
                    "blocked: false\n"
                    "---\n\n"
                    "## Summary\n\n"
                    "Minimal only.\n"
                ),
                encoding="utf-8",
            )

            prompt = work_item_prompt_core.generate_codex_cloud_prompt(
                prompt_id="PROMPT(AD_HOC:TEST)[2026-04-24T20:05:00-04:00]",
                work_item_path=work_item_path,
                style_guide_path="STYLE.md",
            )

            self.assertIn("# Work Item Not Ready for Codex Implementation", prompt)
            self.assertIn("missing Scope section", prompt)
            self.assertIn("missing Required Changes section", prompt)
            self.assertIn("missing Acceptance Criteria", prompt)
            self.assertIn("missing Validation commands", prompt)


if __name__ == "__main__":
    unittest.main()

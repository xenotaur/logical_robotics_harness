import datetime
import tempfile
import unittest
from pathlib import Path

from lrh.control import backlog


class RelatedClassifierTest(unittest.TestCase):
    def assertShape(self, item: str, expected: str) -> None:
        self.assertEqual(backlog.classify_related(item), expected, msg=item)

    def test_url(self) -> None:
        self.assertShape("https://github.com/xenotaur/prosoc/pull/148", "url")
        self.assertShape("git+ssh://host/repo", "url")

    def test_url_needs_a_character_after_scheme(self) -> None:
        self.assertShape("https://", backlog.UNRECOGNIZED)

    def test_slash_command(self) -> None:
        self.assertShape("/lrh-work-remains", "slash_command")
        self.assertShape("/lrh:lrh-land", "slash_command")

    def test_one_segment_absolute_path_reads_as_slash_command(self) -> None:
        self.assertShape("/tmp", "slash_command")

    def test_multi_segment_absolute_path_is_unrecognized(self) -> None:
        self.assertShape("/usr/local/bin", backlog.UNRECOGNIZED)

    def test_pull_request(self) -> None:
        self.assertShape("PR #441", "pull_request")
        self.assertShape("xenotaur/prosoc#148", "pull_request")
        self.assertShape(".github/repo.name#7", "pull_request")

    def test_pull_request_shape_boundaries(self) -> None:
        self.assertShape("PR #", backlog.UNRECOGNIZED)
        self.assertShape("PR #44a", backlog.UNRECOGNIZED)
        self.assertShape("pr #441", backlog.UNRECOGNIZED)
        self.assertShape("#441", backlog.UNRECOGNIZED)
        self.assertShape("PR", backlog.UNRECOGNIZED)

    def test_path(self) -> None:
        for item in (
            "./src/lrh/cli/main.py",
            "./README.md",
            "./docs/",
            "src/lrh/cli/main.py",
            "project/design/",
            "src/a.py:12",
            "src/a.py:12-30",
            ".github/workflows/ci.yml",
        ):
            self.assertShape(item, "path")

    def test_root_level_name_without_dot_prefix_is_not_a_path(self) -> None:
        self.assertShape("README.md", backlog.UNRECOGNIZED)
        self.assertShape("docs", "backlog_entry")

    def test_path_boundaries_are_unrecognized(self) -> None:
        for item in (
            "src/a.py.",
            "a/../b",
            "../a.py",
            "./a/./b",
            "src/a.py#anchor",
            "src/a.py:",
            "src/a.py:12-",
            "src/a.py(Step4)",
            "`src/a.py`",
            "a.py,b.py",
            "src/a.py,",
        ):
            self.assertShape(item, backlog.UNRECOGNIZED)

    def test_artifact_id(self) -> None:
        for item in ("WI-LRH-BACKLOG-SCHEMA-AND-VIEWS", "EV-0001", "D-002"):
            self.assertShape(item, "artifact_id")
        self.assertShape("LICENSE", backlog.UNRECOGNIZED)

    def test_commit(self) -> None:
        self.assertShape("ce231039", "commit")
        self.assertShape("0123456", "commit")
        self.assertShape("a" * 40, "commit")
        self.assertShape("abc123", "backlog_entry")
        self.assertShape("a" * 41, "backlog_entry")
        self.assertShape("CE231039", backlog.UNRECOGNIZED)

    def test_backlog_entry_id(self) -> None:
        self.assertShape("lrh-memory-command", "backlog_entry")
        self.assertShape("441", backlog.UNRECOGNIZED)
        self.assertShape("lrh--double", backlog.UNRECOGNIZED)

    def test_not_bare_is_unrecognized(self) -> None:
        for item in (
            "a/b.py (Step 4)",
            "a.py; b.py",
            "a.py;b.py",
            "PR #441 (round 6)",
            "PR  #441",
            "harness PR #441",
            "src/a.py\t",
        ):
            self.assertFalse(backlog.is_bare(item), msg=item)
            self.assertShape(item, backlog.UNRECOGNIZED)

    def test_bare(self) -> None:
        for item in ("PR #441", "src/a.py", "", "x"):
            self.assertTrue(backlog.is_bare(item), msg=item)


class FieldHelperTest(unittest.TestCase):
    def test_absent(self) -> None:
        for value in (None, "", []):
            self.assertTrue(backlog.is_absent(value))
        for value in (0, False, "x", ["x"], {}):
            self.assertFalse(backlog.is_absent(value))

    def test_valid_id(self) -> None:
        self.assertTrue(backlog.is_valid_id("lrh-memory-command"))
        self.assertTrue(backlog.is_valid_id("deadbeef"))
        for value in ("0123456", "Upper-Case", "a_b", "-a", "a-", "", 12, None):
            self.assertFalse(backlog.is_valid_id(value), msg=repr(value))

    def test_parses_as_date(self) -> None:
        self.assertTrue(backlog.parses_as_date(datetime.date(2026, 12, 1)))
        self.assertTrue(backlog.parses_as_date("2026-12-01"))
        for value in (
            "20261201",
            "2026-W33-1",
            "2026-13-01",
            "2026-12-1",
            "2026-12-01T15:30:00",
            datetime.datetime(2026, 12, 1, 15, 30),
            20261201,
        ):
            self.assertFalse(backlog.parses_as_date(value), msg=repr(value))

    def test_hex_like_id(self) -> None:
        self.assertTrue(backlog.is_hex_like_id("deadbeef"))
        self.assertFalse(backlog.is_hex_like_id("dead-beef"))
        self.assertFalse(backlog.is_hex_like_id("abc123"))


class StubTest(unittest.TestCase):
    _FM = {"type": "backlog_pointer"}

    def test_prose_stub(self) -> None:
        body = "\n# Moved\n\nEntries now live in project/backlog/open/.\n"
        self.assertIsNone(backlog.stub_problem(self._FM, body))

    def test_prose_without_title(self) -> None:
        self.assertIsNone(backlog.stub_problem(self._FM, "See project/backlog/.\n"))

    def test_requires_pointer_type(self) -> None:
        self.assertIn("type", backlog.stub_problem({}, "Moved.\n"))
        self.assertIn("type", backlog.stub_problem({"type": "other"}, "Moved.\n"))

    def test_appended_entry_heading(self) -> None:
        body = "# Moved\n\nSee project/backlog/.\n\n## New idea\n\nDetails.\n"
        self.assertIn("heading", backlog.stub_problem(self._FM, body))

    def test_heading_not_first(self) -> None:
        body = "Moved.\n# Title\n"
        self.assertIn("heading", backlog.stub_problem(self._FM, body))

    def test_title_must_be_level_one(self) -> None:
        self.assertIn("heading", backlog.stub_problem(self._FM, "## Moved\n"))

    def test_appended_table_rows(self) -> None:
        body = "# Moved\n\n| kind | subject |\n|---|---|\n"
        self.assertIn("table", backlog.stub_problem(self._FM, body))

    def test_list_items(self) -> None:
        for line in ("- item", "  * item", "+ item", "1. item", "  12. item"):
            self.assertIn(
                "list", backlog.stub_problem(self._FM, f"Moved.\n{line}\n"), line
            )

    def test_emphasis_is_prose(self) -> None:
        self.assertIsNone(backlog.stub_problem(self._FM, "*Moved* to backlog/.\n"))

    def test_line_limit(self) -> None:
        at_limit = "line\n\n" * backlog.STUB_MAX_NONBLANK_LINES
        self.assertIsNone(backlog.stub_problem(self._FM, at_limit))
        over = at_limit + "one more\n"
        self.assertIn("non-blank", backlog.stub_problem(self._FM, over))

    def test_exempt(self) -> None:
        self.assertTrue(backlog.is_exempt({"backlog_exempt": "register"}))
        for value in ("", "  ", True, None):
            self.assertFalse(backlog.is_exempt({"backlog_exempt": value}))


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.project = self.repo / "project"

    def _touch(self, rel: str, text: str = "x\n") -> Path:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_scan_layout(self) -> None:
        a = self._touch("project/backlog/open/a.md")
        b = self._touch("project/backlog/closed/b.md")
        readme = self._touch("project/backlog/README.md")
        nested = self._touch("project/backlog/open/sub/c.md")
        other = self._touch("project/backlog/archive/d.md")
        self._touch("project/backlog/open/notes.txt")

        layout = backlog.scan_layout(self.project)

        self.assertEqual(
            [(e.path, e.bucket) for e in layout.entries],
            [(b, "closed"), (a, "open")],
        )
        self.assertEqual(sorted(layout.misplaced), sorted([readme, nested, other]))

    def test_scan_layout_without_backlog_dir(self) -> None:
        self.project.mkdir()
        layout = backlog.scan_layout(self.project)
        self.assertEqual((layout.entries, layout.misplaced), ([], []))

    def test_legacy_candidates(self) -> None:
        design = self._touch("project/design/backlog.md")
        local = self._touch("project/design/proposals/p/backlog.md")
        named = self._touch("project/notes/team-backlog-2026.md")
        under_dir = self._touch("project/design/backlog/new-idea.md")
        self._touch("project/executions/AD_HOC/2026_01_01_00_00_00_BACKLOG_X.md")
        self._touch("project/notes/Backlog.md")
        self._touch("project/notes/backlog.txt")
        self._touch("project/backlog/open/entry.md")
        self._touch("project/backlog/backlog.md")
        self._touch("docs/reference/cli/backlog.md")
        self._touch("backlog.md")

        self.assertEqual(
            backlog.legacy_candidates(self.project),
            sorted([design, local, named, under_dir]),
        )

    def test_read_legacy_without_frontmatter(self) -> None:
        path = self._touch("project/design/backlog.md", "# Backlog\n\n## Item\n")
        legacy = backlog.read_legacy(path)
        self.assertEqual(legacy.frontmatter, {})
        self.assertFalse(legacy.is_stub)
        self.assertFalse(legacy.exempt)
        self.assertEqual(legacy.raw, "# Backlog\n\n## Item\n")

    def test_read_legacy_with_bad_yaml_is_not_a_stub(self) -> None:
        path = self._touch(
            "project/design/backlog.md", "---\ntype: [unclosed\n---\nMoved.\n"
        )
        self.assertFalse(backlog.read_legacy(path).is_stub)


if __name__ == "__main__":
    unittest.main()

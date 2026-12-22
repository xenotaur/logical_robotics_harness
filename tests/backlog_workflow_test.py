import json
import tempfile
import unittest
from pathlib import Path

from lrh import backlog_workflow
from tests import testing_support


class BacklogFixture:
    """Shared fixture mixin; each test class also inherits unittest.TestCase."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        self.project.mkdir()

    def _write(self, rel: str, content: str) -> Path:
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def _entry(
        self,
        entry_id: str,
        *,
        status: str = "open",
        bucket: str | None = None,
        extra: str = "",
        body: str = "Body prose.\n",
        title: str | None = None,
    ) -> Path:
        if bucket is None:
            bucket = "open" if status in ("open", "deferred") else "closed"
        return self._write(
            f"backlog/{bucket}/{entry_id}.md",
            "---\n"
            f"id: {entry_id}\n"
            f'title: "{title or entry_id.replace("-", " ")}"\n'
            f"status: {status}\n"
            "noted: 2026-12-01\n"
            f"{extra}"
            f"---\n\n{body}",
        )

    def _seed(self) -> None:
        self._entry("bravo-open", extra="priority: P2\nkind: idea\n")
        self._entry("alpha-open", extra="priority: P1\nkind: defect\n")
        self._entry("deferred-one", status="deferred", extra='revisit_when: ["x"]\n')
        self._entry("resolved-one", status="resolved", extra="closed: 2026-12-02\n")
        self._entry("dropped-one", status="dropped", extra="closed: 2026-12-03\n")

    def _run(self, *argv: str) -> tuple[int, str, str]:
        with testing_support.capture_output() as captured:
            code = backlog_workflow.run_backlog_cli(
                [*argv, "--project-dir", str(self.project)]
            )
        return code, captured.stdout.getvalue(), captured.stderr.getvalue()


class ListEntriesTest(BacklogFixture, unittest.TestCase):
    def _ids(self, **kwargs) -> list[str]:
        return [
            entry.id
            for entry in backlog_workflow.list_entries(self.project, **kwargs).entries
        ]

    def test_default_shows_open_only_sorted_by_id(self) -> None:
        self._seed()
        self.assertEqual(self._ids(), ["alpha-open", "bravo-open"])

    def test_status_filter(self) -> None:
        self._seed()
        self.assertEqual(self._ids(statuses=("deferred",)), ["deferred-one"])
        self.assertEqual(
            self._ids(statuses=("resolved", "dropped")),
            ["dropped-one", "resolved-one"],
        )

    def test_all_statuses(self) -> None:
        self._seed()
        self._write(
            "backlog/open/no-status.md", '---\nid: no-status\ntitle: "T"\n---\n'
        )
        self.assertEqual(
            self._ids(statuses=None),
            [
                "alpha-open",
                "bravo-open",
                "deferred-one",
                "dropped-one",
                "no-status",
                "resolved-one",
            ],
        )

    def test_kind_and_priority_filters(self) -> None:
        self._seed()
        self.assertEqual(self._ids(kind="idea"), ["bravo-open"])
        self.assertEqual(self._ids(priority="P1"), ["alpha-open"])
        self.assertEqual(self._ids(kind="idea", priority="P1"), [])

    def test_selects_by_status_field_not_bucket(self) -> None:
        self._entry("open-in-closed", bucket="closed")
        self._entry("resolved-in-open", status="resolved", bucket="open")
        self.assertEqual(self._ids(), ["open-in-closed"])
        self.assertEqual(self._ids(statuses=("resolved",)), ["resolved-in-open"])

    def test_misplaced_and_unparseable_files(self) -> None:
        self._entry("good")
        self._write("backlog/notes.md", "---\nid: notes\nstatus: open\n---\n")
        bad = self._write("backlog/open/bad.md", "no frontmatter\n")
        result = backlog_workflow.list_entries(self.project)
        self.assertEqual([entry.id for entry in result.entries], ["good"])
        self.assertEqual([path for path, _ in result.skipped], [bad])

    def test_absent_backlog_directory(self) -> None:
        result = backlog_workflow.list_entries(self.project)
        self.assertFalse(result.backlog_present)
        self.assertEqual(result.entries, [])


class ListCliTest(BacklogFixture, unittest.TestCase):
    def test_text_format(self) -> None:
        self._seed()
        code, out, _ = self._run("list")
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(),
            [
                "alpha-open  open  P1  alpha open",
                "bravo-open  open  P2  bravo open",
            ],
        )

    def test_text_format_without_priority(self) -> None:
        self._entry("plain")
        _, out, _ = self._run("list")
        self.assertEqual(out.splitlines(), ["plain  open  -   plain"])

    def test_table_format_regenerates_a_kind_table(self) -> None:
        self._entry(
            "dense-crowd",
            title="Missing | forward ref",
            extra="kind: missing-forward-ref\nsubject: environment.dense_crowd\n",
        )
        self._entry("other", extra="kind: idea\n")
        code, out, _ = self._run(
            "list", "--kind", "missing-forward-ref", "--format", "table"
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(),
            [
                "| ID | Status | Priority | Kind | Subject | Title |",
                "|---|---|---|---|---|---|",
                "| dense-crowd | open |  | missing-forward-ref | "
                "environment.dense_crowd | Missing \\| forward ref |",
            ],
        )

    def test_json_format(self) -> None:
        self._seed()
        code, out, _ = self._run("list", "--status", "resolved", "--format", "json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(len(payload), 1)
        item = payload[0]
        self.assertEqual(item["id"], "resolved-one")
        self.assertEqual(item["status"], "resolved")
        self.assertEqual(item["bucket"], "closed")
        self.assertEqual(item["priority"], "")
        self.assertTrue(item["path"].endswith("backlog/closed/resolved-one.md"))
        self.assertEqual(item["frontmatter"]["closed"], "2026-12-02")

    def test_json_format_with_non_string_nested_keys(self) -> None:
        self._entry(
            "date-key",
            extra="revisit_when:\n  - 2027-01-15: after the release\n"
            "source: {1: a, b: {2027-01-16: c}}\n",
        )
        self._entry("plain")
        code, out, _ = self._run("list", "--format", "json")
        self.assertEqual(code, 0)
        by_id = {item["id"]: item["frontmatter"] for item in json.loads(out)}
        self.assertEqual(sorted(by_id), ["date-key", "plain"])
        self.assertEqual(
            by_id["date-key"]["revisit_when"], [{"2027-01-15": "after the release"}]
        )
        self.assertEqual(
            by_id["date-key"]["source"], {"1": "a", "b": {"2027-01-16": "c"}}
        )

    def test_json_format_with_self_referencing_alias(self) -> None:
        self._entry("loop", extra="source: &source {note: release, again: *source}\n")
        code, out, _ = self._run("list", "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out)[0]["frontmatter"]["source"],
            {"note": "release", "again": "..."},
        )

    def test_text_format_keeps_one_line_per_entry(self) -> None:
        self._write(
            "backlog/open/folded.md",
            "---\nid: folded\ntitle: |\n  Two\n  lines\nstatus: open\n"
            "noted: 2026-12-01\n---\n",
        )
        _, out, _ = self._run("list")
        self.assertEqual(out, "folded  open  -   Two lines\n")
        _, out, _ = self._run("search", "folded")
        self.assertIn("\n  title: Two lines\n", out)

    def test_symlinks_are_ignored(self) -> None:
        target = self._write(
            "elsewhere.md", '---\nid: linked\ntitle: "T"\nstatus: open\n---\n'
        )
        self._entry("real")
        (self.project / "backlog" / "open" / "linked.md").symlink_to(target)
        _, out, err = self._run("list")
        self.assertEqual((out, err), ("real  open  -   real\n", ""))

    def test_all_flag(self) -> None:
        self._seed()
        _, out, _ = self._run("list", "--all")
        self.assertEqual(len(out.splitlines()), 5)

    def test_status_and_all_are_exclusive(self) -> None:
        with self.assertRaises(SystemExit) as raised:
            self._run("list", "--all", "--status", "open")
        self.assertEqual(raised.exception.code, 2)

    def test_no_matches_and_absent_directory(self) -> None:
        code, out, _ = self._run("list")
        self.assertEqual(code, 0)
        self.assertIn("no backlog directory", out)
        self._entry("only", status="deferred", extra='revisit_when: ["x"]\n')
        code, out, _ = self._run("list")
        self.assertEqual((code, out.strip()), (0, "No backlog entries matched."))

    def test_skipped_entry_warns_on_stderr(self) -> None:
        self._write("backlog/open/bad.md", "no frontmatter\n")
        code, _, err = self._run("list")
        self.assertEqual(code, 0)
        self.assertIn("warning: skipped", err)

    def test_missing_project_directory(self) -> None:
        with testing_support.capture_output() as captured:
            code = backlog_workflow.run_backlog_cli(
                ["list", "--project-dir", str(self.project / "nope")]
            )
        self.assertEqual(code, 2)
        self.assertIn("project directory not found", captured.stderr.getvalue())


class SearchTest(BacklogFixture, unittest.TestCase):
    _STUB = (
        "---\ntype: backlog_pointer\n---\n\n# Design Backlog\n\nMoved to backlog/.\n"
    )

    def _search(self, query: str, **kwargs) -> backlog_workflow.SearchResult:
        return backlog_workflow.search_backlog(self.project, query, **kwargs)

    def test_matches_frontmatter_and_body(self) -> None:
        self._entry(
            "memory-idea", extra='source: "memory audit"\n', body="Use a CLI.\n"
        )
        self._entry("unrelated", body="Nothing here.\n")
        result = self._search("MEMORY")
        self.assertEqual([m.id for m in result.matches], ["memory-idea"])
        match = result.matches[0]
        self.assertEqual((match.source, match.status), ("entry", "open"))
        self.assertEqual(
            match.contexts,
            [
                "frontmatter.id: memory-idea",
                "frontmatter.source: memory audit",
                "frontmatter.title: memory idea",
            ],
        )
        self.assertEqual(match.hits, 3)
        body = self._search("use a cli").matches[0]
        self.assertEqual(body.contexts, ["body:2: Use a CLI."])

    def test_matches_nested_frontmatter_as_written(self) -> None:
        self._entry(
            "date-key",
            extra="revisit_when:\n  - 2027-01-15: after the release\n  - later\n"
            "source: {audit: {2027-01-16: [a, 2]}}\n",
        )
        for query, context in (
            (
                "2027-01-15",
                "frontmatter.revisit_when: 2027-01-15: after the release, later",
            ),
            ("2027-01-16: a", "frontmatter.source: audit: 2027-01-16: a, 2"),
        ):
            with self.subTest(query=query):
                self.assertEqual(self._search(query).matches[0].contexts, [context])
        self.assertEqual(self._search("datetime").matches, [])

    def test_self_referencing_alias_does_not_stop_the_search(self) -> None:
        self._entry(
            "loop",
            extra="source: &source {note: release, again: *source}\n"
            "shared: [&item {a: 1}, *item]\n",
        )
        self._entry("plain", body="needle\n")
        self.assertEqual([m.id for m in self._search("needle").matches], ["plain"])
        self.assertEqual(
            self._search("release").matches[0].contexts,
            ["frontmatter.source: note: release, again: ..."],
        )
        self.assertEqual(
            self._search("a: 1").matches[0].contexts,
            ["frontmatter.shared: a: 1, a: 1"],
        )

    def test_searches_every_status(self) -> None:
        self._seed()
        self.assertEqual(
            sorted(m.id for m in self._search("-one").matches),
            ["deferred-one", "dropped-one", "resolved-one"],
        )

    def test_case_sensitive(self) -> None:
        self._entry("casey", body="Mixed Case.\n")
        self.assertEqual(self._search("mixed case", case_sensitive=True).matches, [])
        self.assertEqual(
            len(self._search("Mixed Case", case_sensitive=True).matches), 1
        )

    def test_legacy_files_are_searched_and_labelled(self) -> None:
        self._entry("new-entry", body="alpha\n")
        self._write("design/backlog.md", "# Backlog\n\n## Alpha idea\n")
        self._write(
            "design/proposals/p/backlog.md", self._STUB.replace("Moved", "alpha")
        )
        self._write(
            "development/register-backlog.md",
            '---\nbacklog_exempt: "kept"\n---\n\nalpha register\n',
        )
        self._write("executions/AD_HOC/2026_BACKLOG_X.md", "alpha\n")
        result = self._search("alpha")
        self.assertEqual(
            [(m.source, m.id) for m in result.matches],
            [
                ("entry", "new-entry"),
                ("legacy", "design/backlog.md"),
                ("legacy", "development/register-backlog.md"),
            ],
        )
        self.assertEqual(result.matches[1].contexts, ["line:3: ## Alpha idea"])

    def test_legacy_only_without_backlog_directory(self) -> None:
        self._write("design/backlog.md", "alpha\n")
        result = self._search("alpha")
        self.assertFalse(result.backlog_present)
        self.assertEqual([m.source for m in result.matches], ["legacy"])

    def test_legacy_context_cap_and_hit_count(self) -> None:
        self._write("design/backlog.md", "".join(f"alpha {n}\n" for n in range(15)))
        match = self._search("alpha").matches[0]
        self.assertEqual((match.hits, len(match.contexts)), (15, 10))

    def test_unparseable_entry_is_still_searched(self) -> None:
        self._write("backlog/open/broken.md", "no frontmatter, alpha\n")
        match = self._search("alpha").matches[0]
        self.assertEqual((match.id, match.status), ("broken", ""))

    def test_empty_query(self) -> None:
        with self.assertRaises(ValueError):
            self._search("")


class SearchCliTest(BacklogFixture, unittest.TestCase):
    def test_text_output_and_exit_codes(self) -> None:
        self._entry("memory-idea", body="Alpha.\n")
        self._write("design/backlog.md", "alpha\n")
        code, out, _ = self._run("search", "alpha")
        self.assertEqual(code, 0)
        self.assertIn("matches: 2", out)
        self.assertIn("- memory-idea [open] (", out)
        self.assertIn("- design/backlog.md [legacy] (", out)
        self.assertIn("  title: memory idea", out)
        code, out, _ = self._run("search", "zzz")
        self.assertEqual(code, 1)
        self.assertIn("No backlog entries matched.", out)

    def test_note_when_backlog_directory_absent(self) -> None:
        self._write("design/backlog.md", "alpha\n")
        _, out, _ = self._run("search", "alpha")
        self.assertIn("searched legacy backlog files only", out)

    def test_json_output(self) -> None:
        self._entry("memory-idea", body="Alpha.\n")
        code, out, _ = self._run("search", "alpha", "--format", "json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["match_count"], 1)
        self.assertEqual(payload["mode"], "exploratory_substring_search")
        self.assertEqual(payload["matches"][0]["source"], "entry")
        self.assertEqual(payload["matches"][0]["id"], "memory-idea")

    def test_unreadable_files_warn_on_stderr(self) -> None:
        latin = self._write("design/backlog.md", "")
        latin.write_bytes("# Backlog\n\ncaf\u00e9 alpha\n".encode("latin-1"))
        code, out, err = self._run("search", "alpha")
        self.assertEqual(code, 1)
        self.assertIn("matches: 0", out)
        self.assertIn(f"warning: skipped {latin}: ", err)

        entry = self._entry("bad-bytes")
        entry.write_bytes(entry.read_bytes() + b"\xe9 alpha\n")
        self._entry("good", body="alpha\n")
        code, out, err = self._run("search", "alpha", "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual([m["id"] for m in json.loads(out)["matches"]], ["good"])
        self.assertIn(f"warning: skipped {entry}: ", err)
        self.assertIn(f"warning: skipped {latin}: ", err)

    def test_empty_query_is_a_usage_error(self) -> None:
        code, _, err = self._run("search", "")
        self.assertEqual(code, 2)
        self.assertIn("query must not be empty", err)


if __name__ == "__main__":
    unittest.main()

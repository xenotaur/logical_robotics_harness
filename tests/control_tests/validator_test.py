import tempfile
import unittest
from pathlib import Path

from lrh.control.validator import validate_project


class TestControlValidator(unittest.TestCase):
    def _make_project(self) -> Path:
        root = Path(tempfile.mkdtemp())
        (root / "contributors" / "agents").mkdir(parents=True)
        (root / "work_items" / "active").mkdir(parents=True)
        (root / "work_items" / "proposed").mkdir(parents=True)
        (root / "work_items" / "resolved").mkdir(parents=True)
        (root / "work_items" / "abandoned").mkdir(parents=True)
        (root / "focus").mkdir(parents=True)
        return root

    def _write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _seed_valid_focus(self, root: Path) -> None:
        self._write(
            root / "focus" / "current_focus.md",
            """---
id: FOCUS-1
title: Focus
status: active
---

# Focus
""",
        )

    def test_valid_contributor_parsing(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: human
roles: [admin]
display_name: Person
status: active
---
""",
        )
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertFalse(
            any(issue.code == "MISSING_REQUIRED_FIELD" for issue in report.issues)
        )

    def test_invalid_contributor_enum(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: cyborg
roles: [admin]
display_name: Person
status: active
---
""",
        )
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "CONTRIBUTOR_TYPE_INVALID" for issue in report.issues)
        )

    def test_null_required_enum_is_invalid(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: human
roles: [admin]
display_name: Person
status: null
---
""",
        )
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "CONTRIBUTOR_STATUS_INVALID" for issue in report.issues)
        )

    def test_duplicate_contributor_ids(self) -> None:
        root = self._make_project()
        contributor = """---
id: duplicate-id
type: human
roles: [admin]
display_name: Person
status: active
---
"""
        self._write(root / "contributors" / "a.md", contributor)
        self._write(root / "contributors" / "agents" / "b.md", contributor)
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "DUPLICATE_CONTRIBUTOR_ID" for issue in report.issues)
        )

    def test_owner_unknown_contributor(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: human
roles: [admin]
display_name: Person
status: active
---
""",
        )
        self._seed_valid_focus(root)
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
owner: missing
---
""",
        )

        report = validate_project(root)

        self.assertTrue(any(issue.code == "UNKNOWN_OWNER" for issue in report.issues))

    def test_owner_referencing_agent_is_error(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "agents" / "agent.md",
            """---
id: agent-1
type: agent
roles: [editor]
display_name: Agent
status: active
execution_mode: autonomous
---
""",
        )
        self._seed_valid_focus(root)
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
owner: agent-1
---
""",
        )

        report = validate_project(root)

        self.assertTrue(any(issue.code == "OWNER_NOT_HUMAN" for issue in report.issues))

    def test_assigned_agents_referencing_human_is_error(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: human
roles: [editor]
display_name: Person
status: active
---
""",
        )
        self._seed_valid_focus(root)
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
owner: person-1
assigned_agents:
  - person-1
---
""",
        )

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "ASSIGNED_AGENT_NOT_AGENT" for issue in report.issues)
        )

    def test_owner_missing_from_contributors_warns(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: person-1
type: human
roles: [editor]
display_name: Person
status: active
---
""",
        )
        self._seed_valid_focus(root)
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
owner: person-1
contributors: []
---
""",
        )

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "OWNER_NOT_IN_CONTRIBUTORS" for issue in report.warnings)
        )

    def test_assigned_human_orchestrated_agent_warns(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: owner-1
type: human
roles: [admin]
display_name: Owner
status: active
---
""",
        )
        self._write(
            root / "contributors" / "agents" / "agent.md",
            """---
id: agent-1
type: agent
roles: [editor]
display_name: Agent
status: inactive
execution_mode: human_orchestrated
---
""",
        )
        self._seed_valid_focus(root)
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
blocked: false
blocked_reason: null
resolution: null
owner: owner-1
contributors:
  - owner-1
assigned_agents:
  - agent-1
---
""",
        )

        report = validate_project(root)

        codes = {issue.code for issue in report.warnings}
        self.assertIn("ASSIGNED_AGENT_HUMAN_ORCHESTRATED", codes)
        self.assertIn("ASSIGNED_AGENT_INACTIVE", codes)

    def test_archived_focus_ids_can_be_referenced_by_work_items(self) -> None:
        root = self._make_project()
        self._seed_valid_focus(root)
        self._write(
            root / "focus" / "archive" / "2026" / "completed_focus.md",
            """---
id: FOCUS-ARCHIVED
title: Archived focus
status: completed
---

# Archived focus
""",
        )
        self._write(
            root / "work_items" / "resolved" / "WI-1.md",
            """---
id: WI-1
title: Historical task
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: Completed
related_focus:
  - FOCUS-ARCHIVED
---
""",
        )

        report = validate_project(root)

        self.assertFalse(
            any(issue.code == "UNKNOWN_RELATED_FOCUS" for issue in report.errors)
        )

    def test_valid_bootstrap_style_configuration(self) -> None:
        root = self._make_project()
        self._write(
            root / "contributors" / "human.md",
            """---
id: owner-1
type: human
roles: [admin, editor]
display_name: Owner
status: active
---
""",
        )
        self._write(
            root / "contributors" / "agents" / "agent.md",
            """---
id: agent-1
type: agent
roles: [editor]
display_name: Agent
status: active
execution_mode: human_orchestrated
---
""",
        )
        self._write(
            root / "focus" / "current_focus.md",
            """---
id: FOCUS-1
title: Focus
status: active
active_contributors:
  - owner-1
  - agent-1
---
""",
        )
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
owner: owner-1
contributors:
  - owner-1
  - agent-1
assigned_agents: []
related_focus:
  - FOCUS-1
depends_on: []
blocked_by: []
---
""",
        )

        report = validate_project(root)

        self.assertEqual(report.errors, [])

    def test_colon_collapsed_list_item_is_flagged(self) -> None:
        # A bullet with an unquoted "key: value" shape parses under real
        # YAML as a one-entry mapping, not the plain string the field
        # expects -- this must be flagged, not silently accepted.
        root = self._make_project()
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
acceptance:
  - a normal bullet
  - after we discussed sequencing: this collapses into a mapping
---
""",
        )
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertTrue(
            any(
                issue.code == "WORK_ITEM_LIST_FIELD_ITEM_INVALID"
                for issue in report.issues
            )
        )

    def test_hard_yaml_syntax_error_is_flagged(self) -> None:
        # A plain scalar starting with a reserved indicator character
        # (backtick) is a hard YAML syntax error, not silently accepted.
        root = self._make_project()
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: `lrh validate` is broken
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
---
""",
        )
        self._seed_valid_focus(root)

        report = validate_project(root)

        self.assertTrue(
            any(issue.code == "YAML_PARSE_ERROR" for issue in report.issues)
        )


class TestExecutionRecordValidation(unittest.TestCase):
    """Stage 2 of PROP-LRH-EXECUTION-SESSIONS: advisory warnings for the
    optional session fields on execution records."""

    _INSTRUCTION_CODE = "EXECUTION_INSTRUCTION_SOURCE_ABSOLUTE_PATH"

    def _make_project(self) -> Path:
        root = Path(tempfile.mkdtemp())
        (root / "focus").mkdir(parents=True)
        (root / "focus" / "current_focus.md").write_text(
            "---\nid: FOCUS-1\ntitle: Focus\nstatus: active\n---\n",
            encoding="utf-8",
        )
        return root

    def _write_record(self, root: Path, name: str, extra: str) -> None:
        path = root / "executions" / "AD_HOC" / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\n"
            f"execution_id: {name}\n"
            f"prompt_id: PROMPT(AD_HOC:{name.upper()})[2026-07-25T00:00:00-04:00]\n"
            "work_item: AD_HOC\n"
            "status: landed\n"
            f"{extra}"
            "created_at: 2026-07-25T00:00:00-04:00\n"
            "---\n\n# Summary\n\nTest record.\n",
            encoding="utf-8",
        )

    def _issues_for(self, root: Path, code_prefix: str) -> list:
        report = validate_project(root)
        return [issue for issue in report.issues if issue.code.startswith(code_prefix)]

    def test_valid_schemes_and_sentinels_do_not_warn(self) -> None:
        root = self._make_project()
        for name, value in [
            ("rec_claude", "claude-app:4c3d03d6-abc"),
            ("rec_codex", "codex-cloud:task-123"),
            ("rec_chatgpt", "chatgpt:conv-456"),
            ("rec_pending", "pending"),
            ("rec_none", "none"),
        ]:
            self._write_record(root, name, f"session_transcript: {value}\n")

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(issues, [])

    def test_absolute_path_transcript_warns(self) -> None:
        root = self._make_project()
        self._write_record(
            root, "rec_home", "session_transcript: ~/.claude/projects/x/a.jsonl\n"
        )
        self._write_record(root, "rec_abs", "session_transcript: /var/tmp/a.jsonl\n")
        self._write_record(
            root, "rec_win", "session_transcript: C:\\Users\\x\\a.jsonl\n"
        )

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 3)
        self.assertEqual(
            {issue.code for issue in issues},
            {"EXECUTION_SESSION_TRANSCRIPT_ABSOLUTE_PATH"},
        )
        self.assertEqual({issue.severity for issue in issues}, {"warning"})

    def test_bare_id_transcript_warns_malformed(self) -> None:
        root = self._make_project()
        self._write_record(root, "rec_bare", "session_transcript: bareid\n")

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].code, "EXECUTION_SESSION_TRANSCRIPT_MALFORMED")

    def test_colon_near_misses_warn_malformed(self) -> None:
        root = self._make_project()
        # Contain a colon but are not a genuine <scheme>:<id> pointer. Two
        # of these remain valid (if malformed) plain scalars under real
        # YAML; the other two are genuine YAML syntax errors (an unquoted
        # mid-scalar "text: more text" or a trailing bare colon triggers
        # "mapping values are not allowed here") and now correctly surface
        # as a hard parse error instead of a silent malformed-pointer
        # warning, per PROP-LRH-FRONTMATTER-PARSER Decision 1.
        for name, value in [
            ("rec_no_scheme", ":id"),
            ("rec_path_scheme", "some/path:foo"),
        ]:
            self._write_record(root, name, f"session_transcript: {value}\n")

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 2)
        self.assertEqual(
            {issue.code for issue in issues},
            {"EXECUTION_SESSION_TRANSCRIPT_MALFORMED"},
        )

    def test_colon_near_misses_that_are_invalid_yaml_raise_parse_error(self) -> None:
        root = self._make_project()
        for name, value in [
            ("rec_no_id", "backend:"),
            ("rec_space_scheme", "not a scheme: text"),
        ]:
            self._write_record(root, name, f"session_transcript: {value}\n")

        issues = self._issues_for(root, "YAML_PARSE_ERROR")

        self.assertEqual(len(issues), 2)
        self.assertEqual({issue.severity for issue in issues}, {"error"})

    def test_non_string_transcript_warns_malformed(self) -> None:
        root = self._make_project()
        # An unquoted YAML boolean parses to a bool, matching neither the
        # grammar nor a sentinel.
        self._write_record(root, "rec_bool", "session_transcript: true\n")

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].code, "EXECUTION_SESSION_TRANSCRIPT_MALFORMED")

    def test_quoted_absolute_path_in_sequence_warns(self) -> None:
        root = self._make_project()
        # A YAML-quoted Windows path in a sequence keeps its quotes after
        # parsing; the check must strip them before detecting the drive letter.
        self._write_record(
            root,
            "rec_seq_quoted_abs",
            "session_transcript: ['C:\\Users\\me\\a.jsonl']\n",
        )

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].code, "EXECUTION_SESSION_TRANSCRIPT_ABSOLUTE_PATH")

    def test_sequence_all_valid_does_not_warn(self) -> None:
        root = self._make_project()
        self._write_record(
            root,
            "rec_seq_ok",
            "session_transcript: [claude-app:aaa, codex-cloud:bbb]\n",
        )

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(issues, [])

    def test_sequence_with_bad_element_warns(self) -> None:
        root = self._make_project()
        self._write_record(
            root,
            "rec_seq_bad",
            "session_transcript: [claude-app:aaa, bareid]\n",
        )

        issues = self._issues_for(root, "EXECUTION_SESSION_TRANSCRIPT")

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].code, "EXECUTION_SESSION_TRANSCRIPT_MALFORMED")

    def test_absolute_instruction_source_warns(self) -> None:
        root = self._make_project()
        self._write_record(root, "rec_isrc_abs", "instruction_source: ~/prompts/a.md\n")

        issues = self._issues_for(root, self._INSTRUCTION_CODE)

        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].code, self._INSTRUCTION_CODE)
        self.assertEqual(issues[0].severity, "warning")

    def test_scheme_and_relative_instruction_source_do_not_warn(self) -> None:
        root = self._make_project()
        self._write_record(
            root,
            "rec_isrc_promptspace",
            "instruction_source: promptspace:Z. Completed Prompts/a.md\n",
        )
        self._write_record(
            root,
            "rec_isrc_relative",
            "instruction_source: project/work_items/proposed/WI-X.md\n",
        )

        issues = self._issues_for(root, self._INSTRUCTION_CODE)

        self.assertEqual(issues, [])

    def test_agent_is_open_ended_no_warning(self) -> None:
        root = self._make_project()
        for name, agent in [
            ("rec_agent_claude", "claude_app"),
            ("rec_agent_codex", "codex_cloud"),
            ("rec_agent_manual", "manual"),
            ("rec_agent_other", "some_future_backend"),
        ]:
            self._write_record(root, name, f"agent: {agent}\n")

        issues = self._issues_for(root, "EXECUTION_")

        self.assertEqual(issues, [])

    def test_readme_is_not_parsed_as_a_record(self) -> None:
        root = self._make_project()
        (root / "executions").mkdir(parents=True, exist_ok=True)
        (root / "executions" / "README.md").write_text(
            "# Execution Records\n\nNo frontmatter here.\n", encoding="utf-8"
        )

        report = validate_project(root)

        self.assertEqual([i for i in report.issues if i.code == "YAML_PARSE_ERROR"], [])


class TestFrontmatterLintCategory(unittest.TestCase):
    def _make_project(self) -> Path:
        root = Path(tempfile.mkdtemp())
        (root / "contributors" / "agents").mkdir(parents=True)
        (root / "work_items" / "active").mkdir(parents=True)
        (root / "focus").mkdir(parents=True)
        (root / "focus" / "current_focus.md").write_text(
            "---\nid: FOCUS-1\ntitle: Focus\nstatus: active\n---\n",
            encoding="utf-8",
        )
        return root

    def _write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_unescaped_hash_is_a_warning_not_an_error(self) -> None:
        root = self._make_project()
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
instruction_source: fixed the bug #402
---
""",
        )

        report = validate_project(root)

        codes_by_severity = {issue.severity: issue.code for issue in report.issues}
        self.assertNotIn("error", codes_by_severity)
        self.assertTrue(
            any(
                issue.code == "FRONTMATTER_LINT_UNSAFE_SCALAR"
                for issue in report.warnings
            )
        )

    def test_clean_file_has_no_lint_findings(self) -> None:
        root = self._make_project()
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
---
""",
        )

        report = validate_project(root)

        self.assertEqual(
            [i for i in report.issues if i.code == "FRONTMATTER_LINT_UNSAFE_SCALAR"],
            [],
        )

    def test_work_items_only_mode_still_runs_the_lint(self) -> None:
        root = self._make_project()
        self._write(
            root / "work_items" / "active" / "WI-1.md",
            """---
id: WI-1
title: Task
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
instruction_source: fixed the bug #402
---
""",
        )

        report = validate_project(root, work_items_only=True)

        self.assertTrue(
            any(
                issue.code == "FRONTMATTER_LINT_UNSAFE_SCALAR"
                for issue in report.warnings
            )
        )


class TestSymlinkedFilesOutsideProject(unittest.TestCase):
    """A symlink leading out of the project is reported by its own location."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.root = self.repo / "project"

    def _link(self, rel: str, content: str) -> None:
        target = self.repo / "outside" / Path(rel).name
        target.parent.mkdir(exist_ok=True)
        target.write_text(content, encoding="utf-8")
        link = self.root / rel
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)

    def _issues(self, **kwargs) -> set[tuple[str, str]]:
        report = validate_project(self.root, **kwargs)
        return {(issue.file, issue.code) for issue in report.issues}

    def test_lint_finding(self) -> None:
        self._link("design/note.md", "---\ntitle: a: b\n---\n")
        self.assertIn(
            ("design/note.md", "FRONTMATTER_LINT_UNSAFE_SCALAR"), self._issues()
        )

    def test_work_item(self) -> None:
        # Parses, so it reaches the work-item policy checks (id does not match
        # the filename) as well as the lint pass.
        rel = "work_items/proposed/WI-LINKED.md"
        self._link(
            rel,
            '---\nid: WI-OTHER\ntitle: "T"\ntype: deliverable\nstatus: proposed\n'
            "acceptance:\n  - done: when merged\n---\n",
        )
        for work_items_only in (False, True):
            with self.subTest(work_items_only=work_items_only):
                issues = self._issues(work_items_only=work_items_only)
                self.assertIn((rel, "FRONTMATTER_LINT_UNSAFE_SCALAR"), issues)
                self.assertIn((rel, "WORK_ITEM_ID_FILENAME_MISMATCH"), issues)
                self.assertNotIn((rel, "WORK_ITEM_BUCKET_INVALID"), issues)
                self.assertEqual({file for file, _ in issues if "WI-" in file}, {rel})

    def test_symlink_loop(self) -> None:
        rel = "work_items/proposed/WI-LOOP.md"
        path = self.root / rel
        path.parent.mkdir(parents=True)
        path.symlink_to(path)
        self.assertIn(rel, {file for file, _ in self._issues()})


class TestBacklogValidation(unittest.TestCase):
    """PROP-LRH-PER-FILE-BACKLOG Decision 7: backlog entry checks, misplaced
    files, and stray legacy backlog files. Entries are written as raw
    frontmatter text so YAML's own parsing (comments, integers) is part of
    what is tested."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.root = self.repo / "project"
        self._write(
            self.root / "focus" / "current_focus.md",
            "---\nid: FOCUS-1\ntitle: Focus\nstatus: active\n---\n",
        )

    def _write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _entry(
        self,
        stem: str,
        *,
        bucket: str = "open",
        status: str = "open",
        extra: str = "",
        entry_id: str | None = None,
    ) -> Path:
        path = self.root / "backlog" / bucket / f"{stem}.md"
        self._write(
            path,
            "---\n"
            f"id: {stem if entry_id is None else entry_id}\n"
            'title: "An entry"\n'
            f"status: {status}\n"
            "noted: 2026-12-01\n"
            f"{extra}"
            "---\n\nBody prose.\n",
        )
        return path

    def test_backlog_symlinks_are_ignored(self) -> None:
        unsafe = "---\nid: linked\ntitle: a: b\n---\n"
        outside = self.repo / "outside.md"
        inside = self.root / "notes" / "inside.md"
        self._write(outside, unsafe)
        self._write(inside, unsafe)
        self._entry("real")
        open_dir = self.root / "backlog" / "open"
        (open_dir / "linked-outside.md").symlink_to(outside)
        (open_dir / "linked-inside.md").symlink_to(inside)
        self.assertEqual(
            [(issue.file, issue.code) for issue in validate_project(self.root).issues],
            [("notes/inside.md", "FRONTMATTER_LINT_UNSAFE_SCALAR")],
        )

    def _backlog_issues(self) -> list[tuple[str, str, str]]:
        report = validate_project(self.root)
        return [
            (issue.file, issue.severity, issue.code)
            for issue in report.issues
            if issue.code.startswith("BACKLOG_")
        ]

    def _codes(self, stem: str, bucket: str = "open") -> set[tuple[str, str]]:
        rel = f"backlog/{bucket}/{stem}.md"
        return {
            (sev, code) for file, sev, code in self._backlog_issues() if file == rel
        }

    # --- absent directory -------------------------------------------------

    def test_no_backlog_checks_when_directory_absent(self) -> None:
        self._write(self.root / "design" / "backlog.md", "# Backlog\n\n## Item\n")
        self._write(self.root / "notes" / "backlog" / "x.md", "## Item\n")
        self.assertEqual(self._backlog_issues(), [])

    def test_empty_backlog_directory_runs_checks(self) -> None:
        (self.root / "backlog").mkdir(parents=True)
        self._write(self.root / "design" / "backlog.md", "# Backlog\n")
        self.assertEqual(
            self._backlog_issues(),
            [("design/backlog.md", "warning", "BACKLOG_STRAY_LEGACY_FILE")],
        )

    # --- valid entries ----------------------------------------------------

    def test_minimal_valid_entry(self) -> None:
        self._entry("lrh-memory-command")
        self.assertEqual(self._backlog_issues(), [])

    def test_optional_fields_null_empty_and_empty_list_are_absent(self) -> None:
        self._entry(
            "example-entry",
            extra=(
                "source: null\n"
                'priority: ""\n'
                "kind: null\n"
                "subject: null\n"
                "revisit_when: []\n"
                "promoted_to: null\n"
                "closed: null\n"
                "related: []\n"
            ),
        )
        self.assertEqual(self._backlog_issues(), [])

    def test_full_valid_entries_in_both_buckets(self) -> None:
        self._entry(
            "deferred-idea",
            status="deferred",
            extra=(
                "priority: P2\n"
                "kind: idea\n"
                "subject: memory\n"
                'revisit_when: ["a second agent writes memories"]\n'
                'related: ["PR #441", "./src/lrh/cli/main.py", "WI-LRH-X"]\n'
            ),
        )
        self._entry(
            "promoted-idea",
            bucket="closed",
            status="promoted",
            extra="promoted_to: WI-LRH-X\nclosed: 2026-12-10\n",
        )
        self._entry(
            "resolved-idea",
            bucket="closed",
            status="resolved",
            extra='closed: "2026-12-11"\nkind: idea\nsubject: memory\n',
        )
        self.assertEqual(self._backlog_issues(), [])

    # --- errors -----------------------------------------------------------

    def test_missing_id(self) -> None:
        path = self.root / "backlog" / "open" / "no-id.md"
        self._write(path, '---\ntitle: "T"\nstatus: open\nnoted: 2026-12-01\n---\n')
        self.assertEqual(self._codes("no-id"), {("error", "BACKLOG_ID_MISSING")})

    def test_digits_only_id_is_an_error(self) -> None:
        self._entry("0123456", entry_id='"0123456"')
        self.assertEqual(self._codes("0123456"), {("error", "BACKLOG_ID_INVALID")})

    def test_uppercase_id_is_an_error(self) -> None:
        self._entry("Bad-Id")
        self.assertEqual(self._codes("Bad-Id"), {("error", "BACKLOG_ID_INVALID")})

    def test_id_must_match_filename(self) -> None:
        self._entry("file-name", entry_id="other-name")
        self.assertEqual(
            self._codes("file-name"), {("error", "BACKLOG_ID_FILENAME_MISMATCH")}
        )

    def test_id_unique_across_buckets(self) -> None:
        self._entry("same-id")
        self._entry(
            "same-id", bucket="closed", status="dropped", extra="closed: 2026-12-02\n"
        )
        issues = self._backlog_issues()
        self.assertEqual(
            [i for i in issues if i[2] == "BACKLOG_DUPLICATE_ID"],
            [("backlog/open/same-id.md", "error", "BACKLOG_DUPLICATE_ID")],
        )

    def test_title_required(self) -> None:
        path = self.root / "backlog" / "open" / "no-title.md"
        self._write(
            path,
            '---\nid: no-title\ntitle: "  "\nstatus: open\nnoted: 2026-12-01\n---\n',
        )
        self.assertEqual(self._codes("no-title"), {("error", "BACKLOG_TITLE_MISSING")})

    def test_status_must_be_in_set(self) -> None:
        self._entry("bad-status", status="done")
        self.assertEqual(
            self._codes("bad-status"), {("error", "BACKLOG_STATUS_INVALID")}
        )

    def test_noted_must_be_a_date(self) -> None:
        path = self.root / "backlog" / "open" / "bad-noted.md"
        self._write(
            path,
            '---\nid: bad-noted\ntitle: "T"\nstatus: open\nnoted: last week\n---\n',
        )
        self.assertEqual(self._codes("bad-noted"), {("error", "BACKLOG_NOTED_INVALID")})

    def test_timestamps_are_not_dates(self) -> None:
        stamp = "2026-12-01T15:30:00"
        for value in (stamp, f'"{stamp}"'):
            with self.subTest(value=value):
                self._write(
                    self.root / "backlog" / "closed" / "stamped.md",
                    '---\nid: stamped\ntitle: "T"\nstatus: resolved\n'
                    f"noted: {value}\nclosed: {value}\n---\n",
                )
                self.assertEqual(
                    self._codes("stamped", "closed"),
                    {
                        ("error", "BACKLOG_NOTED_INVALID"),
                        ("error", "BACKLOG_CLOSED_INVALID"),
                    },
                )

    def test_promoted_requires_promoted_to(self) -> None:
        self._entry(
            "promoted", bucket="closed", status="promoted", extra="closed: 2026-12-02\n"
        )
        self.assertEqual(
            self._codes("promoted", "closed"),
            {("error", "BACKLOG_PROMOTED_TO_MISSING")},
        )

    def test_deferred_requires_revisit_when(self) -> None:
        self._entry("deferred", status="deferred", extra="revisit_when: []\n")
        self.assertEqual(
            self._codes("deferred"), {("error", "BACKLOG_REVISIT_WHEN_MISSING")}
        )

    def test_closed_must_be_a_date_when_set(self) -> None:
        self._entry(
            "bad-closed", bucket="closed", status="resolved", extra="closed: soon\n"
        )
        self.assertEqual(
            self._codes("bad-closed", "closed"), {("error", "BACKLOG_CLOSED_INVALID")}
        )

    def test_kind_subject_unique_among_live_entries(self) -> None:
        kind = "kind: missing-forward-ref\nsubject: environment.dense_crowd\n"
        self._entry("first", extra=kind)
        self._entry(
            "second", status="deferred", extra=kind + 'revisit_when: ["audit"]\n'
        )
        self.assertEqual(
            self._codes("second"), {("error", "BACKLOG_DUPLICATE_KIND_SUBJECT")}
        )

    def test_kind_subject_ignores_closed_and_partial_keys(self) -> None:
        kind = "kind: missing-forward-ref\nsubject: environment.dense_crowd\n"
        self._entry("live", extra=kind)
        self._entry(
            "old",
            bucket="closed",
            status="resolved",
            extra=kind + "closed: 2026-12-02\n",
        )
        self._entry("kind-only-a", extra="kind: idea\n")
        self._entry("kind-only-b", extra="kind: idea\nsubject: null\n")
        self.assertEqual(self._backlog_issues(), [])

    # --- warnings ---------------------------------------------------------

    def test_status_bucket_mismatch_is_a_warning(self) -> None:
        self._entry("in-wrong-bucket", bucket="closed", extra="closed: 2026-12-02\n")
        self._entry("resolved-in-open", status="resolved")
        self.assertEqual(
            self._codes("in-wrong-bucket", "closed"),
            {("warning", "BACKLOG_STATUS_BUCKET_MISMATCH")},
        )
        self.assertEqual(
            self._codes("resolved-in-open"),
            {("warning", "BACKLOG_STATUS_BUCKET_MISMATCH")},
        )

    def test_closed_bucket_without_closed_date(self) -> None:
        self._entry("no-date", bucket="closed", status="dropped")
        self.assertEqual(
            self._codes("no-date", "closed"),
            {("warning", "BACKLOG_CLOSED_DATE_MISSING")},
        )

    def test_lowercase_priority_is_a_warning(self) -> None:
        self._entry("lower-priority", extra="priority: p2\n")
        self.assertEqual(
            self._codes("lower-priority"), {("warning", "BACKLOG_PRIORITY_INVALID")}
        )

    def test_all_hex_id_is_a_warning(self) -> None:
        self._entry("deadbeef")
        self.assertEqual(self._codes("deadbeef"), {("warning", "BACKLOG_ID_HEX_LIKE")})

    def test_related_quoted_shapes_are_clean(self) -> None:
        self._entry(
            "related-ok",
            extra=(
                "related:\n"
                '  - "https://github.com/xenotaur/prosoc/issues/1"\n'
                '  - "/lrh-work-remains"\n'
                '  - "/lrh:lrh-land"\n'
                '  - "PR #441"\n'
                '  - "xenotaur/prosoc#148"\n'
                '  - "./src/lrh/cli/main.py"\n'
                '  - "./README.md"\n'
                '  - "src/lrh/control/validator.py:269"\n'
                '  - "WI-LRH-BACKLOG-SCHEMA-AND-VIEWS"\n'
                '  - "0123456"\n'
                '  - "lrh-memory-command"\n'
            ),
        )
        self.assertEqual(self._backlog_issues(), [])

    def _related_codes(self, raw_items: str) -> list[str]:
        self._entry("related-case", extra="related:\n" + raw_items)
        return [code for _, code in sorted(self._codes("related-case"))]

    def test_unquoted_pr_loses_its_number(self) -> None:
        self.assertEqual(
            self._related_codes("  - PR #441\n"), ["BACKLOG_RELATED_UNRECOGNIZED"]
        )

    def test_unquoted_digits_load_as_integer(self) -> None:
        self.assertEqual(
            self._related_codes("  - 0123456\n"), ["BACKLOG_RELATED_NOT_STRING"]
        )

    def test_not_bare_items(self) -> None:
        for raw in (
            '  - "src/a.py (Step 4)"\n',
            '  - "a.py; b.py"\n',
            '  - "src/a.py see note"\n',
        ):
            with self.subTest(raw=raw):
                self.assertEqual(self._related_codes(raw), ["BACKLOG_RELATED_NOT_BARE"])

    def test_unrecognized_items(self) -> None:
        for raw in (
            '  - "a.py,b.py"\n',
            '  - "`src/a.py`"\n',
            '  - "/usr/local/lib/thing"\n',
            '  - "src/../a.py"\n',
            '  - "src/a.py."\n',
        ):
            with self.subTest(raw=raw):
                self.assertEqual(
                    self._related_codes(raw), ["BACKLOG_RELATED_UNRECOGNIZED"]
                )

    def test_related_must_be_a_list(self) -> None:
        self._entry("related-scalar", extra='related: "PR #441"\n')
        self.assertEqual(
            self._codes("related-scalar"), {("warning", "BACKLOG_RELATED_NOT_LIST")}
        )

    def test_misplaced_files_under_backlog(self) -> None:
        self._write(self.root / "backlog" / "README.md", "# Backlog\n")
        self._write(self.root / "backlog" / "open" / "sub" / "x.md", "x\n")
        self._write(self.root / "backlog" / "archive" / "y.md", "y\n")
        self.assertEqual(
            sorted(self._backlog_issues()),
            [
                ("backlog/README.md", "warning", "BACKLOG_MISPLACED_FILE"),
                ("backlog/archive/y.md", "warning", "BACKLOG_MISPLACED_FILE"),
                ("backlog/open/sub/x.md", "warning", "BACKLOG_MISPLACED_FILE"),
            ],
        )

    def test_frontmatter_only_entry_without_trailing_newline(self) -> None:
        self._write(
            self.root / "backlog" / "open" / "a-b.md",
            '---\nid: a-b\ntitle: "T"\nstatus: open\nnoted: 2026-12-01\n---',
        )
        self.assertEqual(self._backlog_issues(), [])

    def test_unclosed_frontmatter_is_malformed(self) -> None:
        self._write(self.root / "backlog" / "open" / "open-ended.md", "---\nid: x\n")
        report = validate_project(self.root)
        self.assertIn(
            ("backlog/open/open-ended.md", "error", "MALFORMED_FRONTMATTER"),
            [(i.file, i.severity, i.code) for i in report.issues],
        )

    def test_unparseable_entry_reports_standard_parse_error(self) -> None:
        self._write(self.root / "backlog" / "open" / "broken.md", "no frontmatter\n")
        report = validate_project(self.root)
        self.assertIn(
            ("backlog/open/broken.md", "error", "MISSING_FRONTMATTER"),
            [(i.file, i.severity, i.code) for i in report.issues],
        )

    # --- stray legacy files -----------------------------------------------

    def _stray(self) -> list[str]:
        return sorted(
            file
            for file, _, code in self._backlog_issues()
            if code == "BACKLOG_STRAY_LEGACY_FILE"
        )

    _STUB = (
        "---\ntype: backlog_pointer\n---\n\n"
        "# Design Backlog\n\nEntries moved to project/backlog/.\n"
    )

    def test_stray_legacy_cases(self) -> None:
        (self.root / "backlog" / "open").mkdir(parents=True)
        design = self.root / "design"
        self._write(design / "backlog.md", self._STUB)
        self._write(
            design / "proposals" / "a" / "backlog.md",
            self._STUB + "\n## New idea\n\n**Noted:** today\n",
        )
        self._write(
            design / "proposals" / "b" / "backlog.md",
            self._STUB + "\n| kind | subject |\n|---|---|\n| x | y |\n",
        )
        self._write(
            design / "proposals" / "c" / "backlog.md",
            self._STUB + "".join(f"More prose {n}.\n\n" for n in range(25)),
        )
        self._write(
            self.root / "development" / "gettenberg-backlog.md",
            '---\nbacklog_exempt: "Gettenberg register"\n---\n\n| a | b |\n',
        )
        self._write(design / "backlog" / "new-idea.md", "---\nid: new-idea\n---\n")
        self._write(
            self.root
            / "executions"
            / "AD_HOC"
            / "2026_12_01_00_00_00_BACKLOG_SWEEP.md",
            "---\nexecution_id: x\n---\n",
        )
        self._write(self.repo / "docs" / "reference" / "cli" / "backlog.md", "# CLI\n")
        self.assertFalse((self.repo / ".git").exists())

        self.assertEqual(
            self._stray(),
            [
                "design/backlog/new-idea.md",
                "design/proposals/a/backlog.md",
                "design/proposals/b/backlog.md",
                "design/proposals/c/backlog.md",
            ],
        )

    def test_stray_warnings_are_warnings(self) -> None:
        (self.root / "backlog").mkdir(parents=True)
        self._write(self.root / "design" / "backlog.md", "# Backlog\n")
        report = validate_project(self.root)
        self.assertEqual(report.errors, [])


if __name__ == "__main__":
    unittest.main()

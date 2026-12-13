import datetime
import hashlib
import pathlib
import tempfile
import unittest
from unittest import mock

from lrh import steward_workflow

NOW = datetime.datetime(2026, 12, 5, 12, 0, 0, tzinfo=datetime.timezone.utc)

# Synthetic copy of the pilot store's table shapes (header rows and section
# order match the hand-written pilot files; the content is made up).
_PILOT_INBOX = """\
---
kind: controller-inbox
started: 2026-12-03
authority: non-authoritative private work inbox; not the LRH backlog
companions:
  - triage/session-close-log.md
next_id: INBOX-046
---

# Controller inbox

Intro prose with a | pipe in it.

## Ready to start

| Task | Pointer | Why ready (checked) | Brief notes | Session |
|---|---|---|---|---|
| Example task | pointer | checked | notes | — |

## Open and routed

| ID | Status | Destination | Item and evidence | Source | Where |
|---|---|---|---|---|---|
| INBOX-044 | open | dogfood | Example item | example source | — |
| INBOX-045 | open | memory | Another item | another source | — |

## Closed

| ID | Status | Destination | Item | Closed | Note |
|---|---|---|---|---|---|
| INBOX-001 | done | cleanup | Old item | 2026-12-03 | note |
"""

_PILOT_LOG = """\
---
kind: session-close-log
started: 2026-12-03
authority: non-authoritative private log; append-only
---

# Session close log

## Closed sessions

| Date | Session (title / id) | Verdict source | Inbox items | Export \
| Worktree removed | Archived |
|---|---|---|---|---|---|---|
| 2026-12-03 | Example (`local_0e4e`) | done | INBOX-001 | e.md | No | Yes |

## Pending closure

| Session | Verdict | Inbox items | Note |
|---|---|---|---|
| Pending (`local_c27e`) | done | INBOX-036 | waiting |

Trailing prose.
"""


def _tree_digest(root: pathlib.Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class StewardTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.store = steward_workflow.store_path(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def make_pilot_store(self) -> None:
        self.store.mkdir(parents=True)
        (self.store / "inbox.md").write_text(_PILOT_INBOX, encoding="utf-8")
        (self.store / "session-close-log.md").write_text(_PILOT_LOG, encoding="utf-8")
        (self.store / "controller.md").write_text("# Controller\n", encoding="utf-8")
        (self.store / "rescued").mkdir()
        (self.store / "rescued" / "kept.md").write_text("kept\n", encoding="utf-8")
        (self.store / "tools").mkdir()
        (self.store / "2026" / "12").mkdir(parents=True)

    def init(self) -> steward_workflow.InitResult:
        return steward_workflow.init_store(self.root, now=NOW)

    def start(self, *scopes: str, session: str = "steward-1", **kwargs):
        return steward_workflow.start_run(
            self.root,
            scope=[steward_workflow.parse_scope(s) for s in scopes],
            steward_session=session,
            now=kwargs.pop("now", NOW),
            **kwargs,
        ).run


class InitTest(StewardTestCase):
    def test_creates_layout_when_absent(self) -> None:
        result = self.init()
        self.assertEqual(
            result.created,
            (
                ".",
                "runs/",
                "snapshots/",
                "digests/",
                "rescued/",
                "inbox.md",
                "session-close-log.md",
            ),
        )
        self.assertEqual(result.adopted, ())
        inbox = (self.store / "inbox.md").read_text(encoding="utf-8")
        self.assertIn("next_id: INBOX-001\n", inbox)
        self.assertIn("started: 2026-12-05\n", inbox)

    def test_second_init_creates_nothing(self) -> None:
        self.init()
        before = _tree_digest(self.store)
        result = self.init()
        self.assertEqual(result.created, ())
        self.assertEqual(_tree_digest(self.store), before)

    def test_adopts_pilot_store_without_touching_files(self) -> None:
        self.make_pilot_store()
        before = _tree_digest(self.store)
        result = self.init()
        self.assertEqual(result.created, ("runs/", "snapshots/", "digests/"))
        self.assertEqual(
            result.adopted, ("rescued/", "inbox.md", "session-close-log.md")
        )
        self.assertEqual(result.other, ("2026/", "controller.md", "tools/"))
        after = _tree_digest(self.store)
        self.assertEqual({name: after[name] for name in before}, before)
        self.assertEqual(set(after) - set(before), {steward_workflow.LOCK_NAME})

    def test_init_holds_the_store_lock_while_writing_files(self) -> None:
        self.store.mkdir(parents=True)
        held: list[bool] = []
        real_lock = steward_workflow._store_lock

        def spy_lock(store):
            held.append(True)
            return real_lock(store)

        writes: list[int] = []

        def spy_write(path, content):
            writes.append(len(held))
            (path).write_text(content, encoding="utf-8")

        with (
            mock.patch.object(steward_workflow, "_store_lock", spy_lock),
            mock.patch.object(steward_workflow.atomic_write, "atomic_write", spy_write),
        ):
            self.init()
        self.assertEqual(writes, [1, 1])

    def test_init_adopts_file_created_after_directory_check(self) -> None:
        self.init()
        (self.store / "inbox.md").write_text("filled\n", encoding="utf-8")
        self.init()
        self.assertEqual(
            (self.store / "inbox.md").read_text(encoding="utf-8"), "filled\n"
        )

    def test_file_where_directory_expected_is_an_error(self) -> None:
        self.store.mkdir(parents=True)
        (self.store / "runs").write_text("not a dir", encoding="utf-8")
        with self.assertRaises(steward_workflow.StewardError):
            self.init()


class ScopeTest(unittest.TestCase):
    def test_parse_scope(self) -> None:
        entry = steward_workflow.parse_scope("repository:owner/name")
        self.assertEqual(entry, steward_workflow.ScopeEntry("repository", "owner/name"))

    def test_folder_is_normalized(self) -> None:
        entry = steward_workflow.parse_scope("folder:/a/b/../c/")
        self.assertEqual(entry.value, "/a/c")

    def test_rejects_bad_scope(self) -> None:
        for text in ("nocolon", "planet:earth", "session:  "):
            with self.subTest(text=text):
                with self.assertRaises(steward_workflow.StewardError):
                    steward_workflow.parse_scope(text)


class RunTest(StewardTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.init()

    def test_start_writes_cli_owned_frontmatter(self) -> None:
        run = self.start("folder:/w/repo", "machine:mac", suffix="abcd")
        self.assertEqual(run.run_id, "20261205T120000Z-abcd")
        loaded = steward_workflow.load_run(self.store, run.run_id)
        self.assertEqual(loaded.status, "active")
        self.assertEqual(loaded.steward_session, "steward-1")
        self.assertEqual(loaded.started_at, NOW)
        self.assertEqual(loaded.heartbeat_at, NOW)
        self.assertIsNone(loaded.closed_at)
        self.assertEqual(
            [e.label() for e in loaded.scope], ["folder:/w/repo", "machine:mac"]
        )
        text = run.path.read_text(encoding="utf-8")
        for key in (
            "run_id:",
            "steward_session:",
            "scope:",
            "status:",
            "started_at:",
            "heartbeat_at:",
            "closed_at:",
            "predecessor:",
            "successor:",
        ):
            self.assertIn(key, text)
        self.assertIn("## Handoff", text)

    def test_start_refuses_equal_specificity_overlap(self) -> None:
        first = self.start("folder:/w/repo")
        with self.assertRaises(steward_workflow.OverlapError) as ctx:
            self.start("folder:/w/repo", session="steward-2")
        self.assertEqual(ctx.exception.overlaps[0]["run_id"], first.run_id)

    def test_start_allows_overlap_when_asked(self) -> None:
        self.start("folder:/w/repo", suffix="aaaa")
        result = steward_workflow.start_run(
            self.root,
            scope=[steward_workflow.parse_scope("folder:/w/repo")],
            steward_session="steward-2",
            now=NOW,
            allow_overlap=True,
            suffix="bbbb",
        )
        self.assertEqual(len(result.overlaps), 1)

    def test_more_specific_scope_is_not_an_overlap(self) -> None:
        self.start("folder:/w/repo", suffix="aaaa")
        self.start("session:s1", "folder:/w/repo/sub", suffix="bbbb")

    def test_stale_run_does_not_block_start(self) -> None:
        self.start("folder:/w/repo", suffix="aaaa")
        later = NOW + datetime.timedelta(hours=25)
        self.start("folder:/w/repo", suffix="bbbb", now=later)

    def test_renew_moves_heartbeat(self) -> None:
        run = self.start("machine:mac")
        later = NOW + datetime.timedelta(hours=3)
        renewed = steward_workflow.renew_run(self.root, run.run_id, now=later)
        self.assertEqual(renewed.heartbeat_at, later)
        self.assertEqual(
            steward_workflow.load_run(self.store, run.run_id).heartbeat_at, later
        )

    def test_handover_closes_and_links_both_ways(self) -> None:
        old = self.start("machine:mac", suffix="aaaa")
        new = self.start(
            "folder:/w/repo", suffix="bbbb", now=NOW + datetime.timedelta(minutes=1)
        )
        closed = steward_workflow.handover_run(
            self.root,
            old.run_id,
            handoff="### In flight\n\n- PR #1\n",
            now=NOW + datetime.timedelta(minutes=2),
            successor=new.run_id,
        )
        self.assertEqual(closed.status, "closed")
        self.assertEqual(closed.successor, new.run_id)
        reloaded = steward_workflow.load_run(self.store, old.run_id)
        self.assertIn("## Handoff\n\n### In flight\n\n- PR #1\n", reloaded.body)
        self.assertNotIn("_Open run;", reloaded.body)
        self.assertEqual(
            steward_workflow.load_run(self.store, new.run_id).predecessor, old.run_id
        )
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.handover_run(
                self.root, old.run_id, handoff="again", now=NOW
            )
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.renew_run(self.root, old.run_id, now=NOW)

    def test_start_with_closed_predecessor_links_successor(self) -> None:
        old = self.start("machine:mac", suffix="aaaa")
        steward_workflow.handover_run(self.root, old.run_id, handoff="done", now=NOW)
        new = self.start(
            "machine:mac",
            suffix="bbbb",
            predecessor=old.run_id,
            now=NOW + datetime.timedelta(minutes=1),
        )
        self.assertEqual(new.predecessor, old.run_id)
        self.assertEqual(
            steward_workflow.load_run(self.store, old.run_id).successor, new.run_id
        )

    def test_handover_refuses_successor_with_other_predecessor(self) -> None:
        a = self.start("session:a", suffix="aaaa")
        b = self.start("session:b", suffix="bbbb")
        steward_workflow.handover_run(self.root, a.run_id, handoff="x", now=NOW)
        c = self.start("session:c", suffix="cccc", predecessor=a.run_id)
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.handover_run(
                self.root, b.run_id, handoff="y", now=NOW, successor=c.run_id
            )
        self.assertEqual(
            steward_workflow.load_run(self.store, b.run_id).status, "active"
        )

    def test_machine_scopes_overlap_whatever_their_value(self) -> None:
        self.start("machine:host-a", suffix="aaaa")
        with self.assertRaises(steward_workflow.OverlapError):
            self.start("machine:host-b", suffix="bbbb")

    def test_predecessor_can_only_be_continued_once(self) -> None:
        old = self.start("session:a", suffix="aaaa")
        self.start("session:b", suffix="bbbb", predecessor=old.run_id)
        with self.assertRaises(steward_workflow.StewardError):
            self.start("session:c", suffix="cccc", predecessor=old.run_id)

    def test_handover_adopts_run_that_names_it_as_predecessor(self) -> None:
        old = self.start("session:a", suffix="aaaa")
        new = self.start("session:b", suffix="bbbb", predecessor=old.run_id)
        closed = steward_workflow.handover_run(
            self.root, old.run_id, handoff="x", now=NOW
        )
        self.assertEqual(closed.successor, new.run_id)

    def test_handover_refuses_successor_that_forks_a_continuation(self) -> None:
        a = self.start("session:a", suffix="aaaa")
        b = self.start("session:b", suffix="bbbb", predecessor=a.run_id)
        c = self.start("session:c", suffix="cccc")
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.handover_run(
                self.root, a.run_id, handoff="x", now=NOW, successor=c.run_id
            )
        self.assertEqual(
            steward_workflow.load_run(self.store, a.run_id).status, "active"
        )
        self.assertIsNone(steward_workflow.load_run(self.store, c.run_id).predecessor)
        closed = steward_workflow.handover_run(
            self.root, a.run_id, handoff="x", now=NOW, successor=b.run_id
        )
        self.assertEqual(closed.successor, b.run_id)

    def test_handover_refuses_successor_from_earlier_in_the_chain(self) -> None:
        a = self.start("session:a", suffix="aaaa")
        b = self.start("session:b", suffix="bbbb", predecessor=a.run_id)
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.handover_run(
                self.root, b.run_id, handoff="x", now=NOW, successor=a.run_id
            )
        self.assertEqual(
            steward_workflow.load_run(self.store, b.run_id).status, "active"
        )
        self.assertIsNone(steward_workflow.load_run(self.store, a.run_id).predecessor)

    def test_handover_refuses_closed_explicit_successor(self) -> None:
        a = self.start("session:a", suffix="aaaa")
        c = self.start("session:c", suffix="cccc")
        steward_workflow.handover_run(self.root, c.run_id, handoff="x", now=NOW)
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.handover_run(
                self.root, a.run_id, handoff="x", now=NOW, successor=c.run_id
            )

    def test_renew_refuses_stale_run_whose_scope_was_taken(self) -> None:
        old = self.start("folder:/w/r", suffix="aaaa")
        later = NOW + datetime.timedelta(hours=25)
        self.start("folder:/w/r", suffix="bbbb", now=later)
        with self.assertRaises(steward_workflow.OverlapError):
            steward_workflow.renew_run(self.root, old.run_id, now=later)

    def test_renew_revives_stale_run_nobody_took_over(self) -> None:
        old = self.start("folder:/w/r", suffix="aaaa")
        later = NOW + datetime.timedelta(hours=25)
        renewed = steward_workflow.renew_run(self.root, old.run_id, now=later)
        self.assertEqual(renewed.heartbeat_at, later)

    def test_stale_hours_must_be_positive(self) -> None:
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.status(self.root, now=NOW, stale_hours=-5)

    def test_unknown_run_is_an_error(self) -> None:
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.renew_run(self.root, "20261205T120000Z-ffff", now=NOW)
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.renew_run(self.root, "../escape", now=NOW)

    def test_commands_need_an_initialized_store(self) -> None:
        other = pathlib.Path(self._tmp.name) / "empty"
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.status(other, now=NOW)


class StatusTest(StewardTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.init()

    def target(self, **kwargs) -> steward_workflow.Target:
        values = {"session": None, "folder": None, "repository": None}
        values.update(kwargs)
        return steward_workflow.make_target(**values)

    def test_reports_active_stale_and_closed(self) -> None:
        self.start("session:a", suffix="aaaa")
        self.start("session:b", suffix="bbbb", now=NOW - datetime.timedelta(hours=30))
        closed = self.start("session:c", suffix="cccc")
        steward_workflow.handover_run(self.root, closed.run_id, handoff="x", now=NOW)
        report = steward_workflow.status(self.root, now=NOW).to_dict()
        self.assertEqual(report["counts"], {"active": 1, "stale": 1, "closed": 1})
        lenient = steward_workflow.status(self.root, now=NOW, stale_hours=48).to_dict()
        self.assertEqual(lenient["counts"], {"active": 2, "stale": 0, "closed": 1})
        self.assertIsNone(report["resolution"])

    def test_specificity_order(self) -> None:
        machine = self.start("machine:mac", suffix="aaaa")
        repo = self.start("repository:o/r", suffix="bbbb")
        folder = self.start("folder:/w/r", suffix="cccc")
        deeper = self.start("folder:/w/r/sub", suffix="dddd")
        session = self.start("session:s1", suffix="eeee")
        cases = [
            (self.target(session="s1", folder="/w/r/sub/x", repository="o/r"), session),
            (self.target(session="s2", folder="/w/r/sub/x", repository="o/r"), deeper),
            (self.target(folder="/w/r/other", repository="o/r"), folder),
            (self.target(folder="/elsewhere", repository="o/r"), repo),
            (self.target(folder="/elsewhere"), machine),
        ]
        for target, expected in cases:
            with self.subTest(target=target):
                resolution = steward_workflow.status(
                    self.root, now=NOW, target=target
                ).resolution
                self.assertEqual(resolution.owner, expected.run_id)
                self.assertEqual(resolution.conflict, ())
                self.assertNotIn(expected.run_id, resolution.delegating)

    def test_folder_prefix_does_not_match_sibling(self) -> None:
        self.start("folder:/w/r", suffix="aaaa")
        resolution = steward_workflow.status(
            self.root, now=NOW, target=self.target(folder="/w/rx")
        ).resolution
        self.assertIsNone(resolution.owner)

    def test_equal_specificity_is_a_conflict(self) -> None:
        a = self.start("repository:o/r", suffix="aaaa")
        b = self.start("repository:o/r", suffix="bbbb", allow_overlap=True)
        machine = self.start("machine:mac", suffix="cccc")
        resolution = steward_workflow.status(
            self.root, now=NOW, target=self.target(repository="o/r")
        ).resolution
        self.assertIsNone(resolution.owner)
        self.assertEqual(resolution.conflict, (a.run_id, b.run_id))
        self.assertEqual(resolution.delegating, (machine.run_id,))
        text = steward_workflow.format_status_text(
            steward_workflow.status(
                self.root, now=NOW, target=self.target(repository="o/r")
            )
        )
        self.assertIn("equal-specificity conflict", text)

    def test_stale_and_closed_runs_own_nothing(self) -> None:
        self.start("session:s1", suffix="aaaa", now=NOW - datetime.timedelta(hours=25))
        closed = self.start("session:s1", suffix="bbbb", allow_overlap=True)
        steward_workflow.handover_run(self.root, closed.run_id, handoff="x", now=NOW)
        resolution = steward_workflow.status(
            self.root, now=NOW, target=self.target(session="s1")
        ).resolution
        self.assertIsNone(resolution.owner)
        self.assertEqual(resolution.conflict, ())


class InboxAndLogTest(StewardTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.make_pilot_store()
        self.init()
        self.run_id = self.start("machine:mac", suffix="abcd").run_id

    def test_inbox_add_on_pilot_layout(self) -> None:
        result = steward_workflow.inbox_add(
            self.root,
            run_id=self.run_id,
            destination="lrh-wi",
            summary="New | item",
            source="session X",
        )
        self.assertEqual(result.inbox_id, "INBOX-046")
        self.assertEqual(result.next_id, "INBOX-047")
        text = (self.store / "inbox.md").read_text(encoding="utf-8")
        row = (
            "| INBOX-046 | open | lrh-wi | New \\| item | "
            f"session X (run `{self.run_id}`) |  |"
        )
        self.assertIn(
            "| INBOX-045 | open | memory | Another item | another source | — |\n"
            + row
            + "\n\n## Closed",
            text,
        )
        restored = text.replace(row + "\n", "").replace(
            "next_id: INBOX-047", "next_id: INBOX-046"
        )
        self.assertEqual(restored, _PILOT_INBOX)

    def test_inbox_ids_keep_incrementing(self) -> None:
        ids = [
            steward_workflow.inbox_add(
                self.root,
                run_id=self.run_id,
                destination="cleanup",
                summary=f"item {n}",
                source="s",
            ).inbox_id
            for n in range(3)
        ]
        self.assertEqual(ids, ["INBOX-046", "INBOX-047", "INBOX-048"])

    def test_inbox_add_uses_run_column_when_present(self) -> None:
        other = pathlib.Path(self._tmp.name) / "fresh"
        steward_workflow.init_store(other, now=NOW)
        run_id = steward_workflow.start_run(
            other,
            scope=[steward_workflow.parse_scope("machine:mac")],
            steward_session="s",
            now=NOW,
            suffix="abcd",
        ).run.run_id
        result = steward_workflow.inbox_add(
            other, run_id=run_id, destination="decision", summary="x", source="y"
        )
        self.assertEqual(result.inbox_id, "INBOX-001")
        text = (steward_workflow.store_path(other) / "inbox.md").read_text()
        self.assertIn(f"| INBOX-001 | open | decision | x | y |  | {run_id} |\n", text)

    def test_inbox_add_requires_known_run_and_next_id(self) -> None:
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.inbox_add(
                self.root,
                run_id="20261205T120000Z-ffff",
                destination="d",
                summary="s",
                source="x",
            )
        (self.store / "inbox.md").write_text("---\nkind: x\n---\n", encoding="utf-8")
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.inbox_add(
                self.root, run_id=self.run_id, destination="d", summary="s", source="x"
            )

    def test_rows_need_an_open_run(self) -> None:
        steward_workflow.handover_run(self.root, self.run_id, handoff="x", now=NOW)
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.inbox_add(
                self.root, run_id=self.run_id, destination="d", summary="s", source="x"
            )
        with self.assertRaises(steward_workflow.StewardError):
            steward_workflow.log_append(
                self.root, run_id=self.run_id, session="s", now=NOW
            )

    def test_appends_keep_file_mode_and_crlf(self) -> None:
        inbox = self.store / "inbox.md"
        inbox.write_bytes(_PILOT_INBOX.replace("\n", "\r\n").encode("utf-8"))
        inbox.chmod(0o644)
        result = steward_workflow.inbox_add(
            self.root, run_id=self.run_id, destination="d", summary="s", source="x"
        )
        self.assertEqual(result.inbox_id, "INBOX-046")
        data = inbox.read_bytes().decode("utf-8")
        self.assertNotIn("\n", data.replace("\r\n", ""))
        self.assertIn("next_id: INBOX-047\r\n", data)
        self.assertEqual(inbox.stat().st_mode & 0o777, 0o644)

    def test_inbox_add_writes_atomically(self) -> None:
        with mock.patch.object(
            steward_workflow.atomic_write,
            "atomic_write",
            wraps=steward_workflow.atomic_write.atomic_write,
        ) as spy:
            steward_workflow.inbox_add(
                self.root, run_id=self.run_id, destination="d", summary="s", source="x"
            )
        spy.assert_called_once()
        self.assertEqual(spy.call_args.args[0], self.store / "inbox.md")

    def test_log_append_on_pilot_layout(self) -> None:
        result = steward_workflow.log_append(
            self.root,
            run_id=self.run_id,
            session="New (`local_1`)",
            now=NOW,
            verdict="done",
            archived="Yes",
        )
        expected_row = (
            f"| 2026-12-05 | New (`local_1`) (run `{self.run_id}`) | done |  |  |  "
            "| Yes |"
        )
        self.assertEqual(result.row, expected_row)
        text = (self.store / "session-close-log.md").read_text(encoding="utf-8")
        self.assertIn(
            "| e.md | No | Yes |\n" + expected_row + "\n\n## Pending closure", text
        )
        self.assertEqual(text.replace(expected_row + "\n", ""), _PILOT_LOG)

    def test_log_append_never_edits_earlier_rows(self) -> None:
        for n in range(2):
            steward_workflow.log_append(
                self.root,
                run_id=self.run_id,
                session=f"S{n}",
                now=NOW,
                date="2026-12-06",
            )
        text = (self.store / "session-close-log.md").read_text(encoding="utf-8")
        rows = [line for line in text.splitlines() if line.startswith("| 2026-12-0")]
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[0].startswith("| 2026-12-03 | Example"))
        self.assertIn("S0", rows[1])
        self.assertIn("S1", rows[2])


if __name__ == "__main__":
    unittest.main()

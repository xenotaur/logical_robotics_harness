import copy
import html.parser
import json
import pathlib
import re
import unittest

from lrh import steward_snapshot
from lrh.steward_dashboard import render

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "steward"

SECTION_ORDER = [
    "needs-you",
    "threads",
    "parked",
    "ready-to-close",
    "unsorted",
    "ready-to-start",
]


class _Collector(html.parser.HTMLParser):
    """Collects tags, attributes and script bodies from a rendered page."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.scripts: list[tuple[dict[str, str | None], str]] = []
        self._in_script: dict[str, str | None] | None = None
        self._script_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.append((tag, attributes))
        if tag == "script":
            self._in_script = attributes
            self._script_text = []

    def handle_endtag(self, tag):
        if tag == "script" and self._in_script is not None:
            self.scripts.append((self._in_script, "".join(self._script_text)))
            self._in_script = None

    def handle_data(self, data):
        if self._in_script is not None:
            self._script_text.append(data)


def _parse(page: str) -> _Collector:
    collector = _Collector()
    collector.feed(page)
    return collector


class RenderTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.data = json.loads(
            (FIXTURES / "snapshot_valid.json").read_text(encoding="utf-8")
        )

    def session(self, number: int) -> dict:
        """The session whose id ends in ``number`` (1-based, as in the fixture)."""
        suffix = f"{number:012d}"
        for session in self.data["sessions"]:
            if session["session_id"].endswith(suffix):
                return session
        raise KeyError(number)

    def page(self, **kwargs) -> str:
        return render.render(self.data, **kwargs)

    def card_for(self, page: str, title: str) -> str:
        """The ``<article>`` whose heading holds ``title``."""
        pattern = r"<article class=\"card[^\"]*\">.*?</article>"
        for card in re.findall(pattern, page, re.S):
            heading = re.search(r"<h3>.*?</h3>", card, re.S)
            if heading and (
                f'<span class="session-title">{title}</span>' in heading.group(0)
            ):
                return card
        raise AssertionError(f"no card for {title!r}")


class SectionsTest(RenderTestBase):
    def test_sections_appear_in_decision_5_order(self) -> None:
        page = self.page()
        positions = [page.index(f'<section id="{name}"') for name in SECTION_ORDER]
        self.assertEqual(positions, sorted(positions))
        self.assertLess(page.index('class="page-header"'), positions[0])

    def test_header_counts_are_derived_from_sessions(self) -> None:
        page = self.page()
        stats = dict(
            (label, int(value))
            for value, label in re.findall(
                r'<span class="stat-value">(\d+)</span>'
                r'<span class="stat-label">([^<]+)</span>',
                page,
            )
        )
        self.assertEqual(
            stats,
            {
                "Sessions": 12,
                "Waiting on you": 5,
                "Working": 2,
                "Parked": 1,
                "Ready to close": 1,
                "Unsorted": 1,
            },
        )

    def test_every_needs_you_group_renders(self) -> None:
        page = self.page()
        for key, _, _ in render.NEEDS_GROUPS:
            self.assertIn(f'id="needs-{key}"', page)
        groups = [
            m for m in re.findall(r'class="group-block" id="needs-([a-z]+)"', page)
        ]
        self.assertEqual(groups, [key for key, _, _ in render.NEEDS_GROUPS])

    def test_outside_step_without_user_action_is_shown(self) -> None:
        page = self.page()
        outside = page.split('id="needs-outside"', 1)[1].split('id="needs-merge"', 1)[0]
        self.assertIn("Approve the pending CI run", outside)  # the user_action
        self.assertIn("Delete the merged branch on the hosting site?", outside)

    def test_thread_counts_include_descendants(self) -> None:
        page = self.page()
        alpha = page.split('id="thread-alpha"', 1)[1].split("</summary>", 1)[0]
        # alpha: two waiting itself, one in alpha-tools; alpha-tools-cli works.
        self.assertIn("3 waiting on you", alpha)
        self.assertIn("1 working", alpha)
        leaf = page.split('id="thread-alpha-tools-cli"', 1)[1].split("</summary>", 1)[0]
        self.assertIn("1 working", leaf)
        self.assertNotIn("waiting on you", leaf)

    def test_unsorted_parked_ready_lists(self) -> None:
        page = self.page()
        unsorted = page.split('<section id="unsorted"', 1)[1].split("</section>", 1)[0]
        self.assertIn("Unsorted exploration", unsorted)
        self.assertIn("Alpha project, Beta project", unsorted)
        parked = page.split('<section id="parked"', 1)[1].split("</section>", 1)[0]
        self.assertIn("a new release tag", parked)
        self.assertIn("Not yet", parked)
        ready = page.split('<section id="ready-to-close"', 1)[1].split("</section>", 1)[
            0
        ]
        self.assertIn("Finished import task", ready)
        self.assertIn("nothing left", ready)
        start = page.split('<section id="ready-to-start"', 1)[1].split("</section>", 1)[
            0
        ]
        self.assertIn("WI-EXAMPLE-IMPORTER", start)

    def test_status_has_shape_and_label(self) -> None:
        page = self.page()
        for lifecycle, (shape, label) in render.LIFECYCLE_DISPLAY.items():
            badge = (
                f'<span class="status status-{lifecycle}"><span class="shape" '
                f'aria-hidden="true">{shape}</span> {label}</span>'
            )
            self.assertIn(badge, page, lifecycle)

    def test_parked_fired_is_flagged(self) -> None:
        self.session(7)["parked"]["fired"] = True
        parked = self.page().split('<section id="parked"', 1)[1]
        self.assertIn("Fired: wake it", parked.split("</section>", 1)[0])

    def test_hard_stops_block_ready_to_close(self) -> None:
        self.session(10)["hard_stops"] = ["uncommitted work in the worktree"]
        ready = self.page().split('<section id="ready-to-close"', 1)[1]
        section = ready.split("</section>", 1)[0]
        self.assertIn("Do not archive yet", section)
        self.assertIn("uncommitted work in the worktree", section)


class ReviewRegressionTest(RenderTestBase):
    """Cases found by the pre-push review."""

    def test_every_thread_node_counts_its_descendants(self) -> None:
        page = self.page()
        expected = {
            "alpha": ["3 waiting on you", "1 working", "1 archived"],
            "alpha-tools": ["1 waiting on you", "1 working"],
            "alpha-tools-cli": ["1 working"],
            "beta": ["2 waiting on you", "1 parked"],
        }
        for thread_id, phrases in expected.items():
            summary = page.split(f'id="thread-{thread_id}"', 1)[1]
            summary = summary.split("</summary>", 1)[0]
            for phrase in phrases:
                self.assertIn(phrase, summary, thread_id)

    def test_very_deep_thread_chain_renders(self) -> None:
        threads = [{"id": "t0", "title": "T0", "parent": None}]
        threads += [
            {"id": f"t{i}", "title": f"T{i}", "parent": f"t{i - 1}"}
            for i in range(1, 1500)
        ]
        self.data["threads"] = threads
        for session in self.data["sessions"]:
            if session["thread"]["id"] is not None:
                session["thread"]["id"] = "t1499"
            if session["thread"]["candidates"]:
                session["thread"]["candidates"] = ["t0", "t1"]
        page = self.page()
        self.assertEqual(page.count('<details class="thread'), 1500)
        tree = page.split('<section id="threads"', 1)[1].split("</section>", 1)[0]
        self.assertEqual(tree.count("</details>"), 1500)

    def test_short_sha_prefix_is_the_same_commit(self) -> None:
        self.data["prs"]["example-org/alpha#12"]["head_sha"] = "aaaaaaa1234567890"
        card = self.card_for(self.page(), "Land the example docs")
        self.assertNotIn("Check before sending", card)
        self.assertTrue(render.head_moved("aaaaaaa", "bbbbbbb1"))
        self.assertFalse(render.head_moved("aaaaaaa12", "aaaaaaa"))

    def test_same_pr_locked_twice_gives_one_reason(self) -> None:
        self.data["prs"]["example-org/alpha#12"]["head_sha"] = "ccccccc"
        locks = self.session(2)["ask"]["locks"]
        locks.append(dict(locks[0]))
        card = self.card_for(self.page(), "Land the example docs")
        self.assertEqual(card.count("example-org/alpha#12 head moved"), 1)

    def test_locked_and_recorded_heads_are_shown_in_full(self) -> None:
        self.data["prs"]["example-org/alpha#12"]["head_sha"] = "aaaaaaa2"
        self.session(2)["ask"]["locks"][0]["head_sha"] = "aaaaaaa1"
        card = self.card_for(self.page(), "Land the example docs")
        self.assertIn("<code>aaaaaaa1</code>", card)
        self.assertIn("recorded head <code>aaaaaaa2</code>", card)
        self.assertIn("Check before sending", card)

    def test_narrow_tables_scroll_instead_of_hiding_columns(self) -> None:
        page = self.page()
        self.assertNotIn("display: none", page)
        self.assertIn("overflow-x: auto", page)

    def test_ready_to_close_with_partial_work_remains(self) -> None:
        session = self.session(10)
        session["work_remains"] = {"verdict": "nothing left"}
        section = self.page().split('<section id="ready-to-close"', 1)[1]
        self.assertIn("Work remains: nothing left.</p>", section)
        self.assertNotIn('datetime=""', section)
        session["work_remains"] = {"checked_at": "2026-01-15T11:00:00Z"}
        section = self.page().split('<section id="ready-to-close"', 1)[1]
        self.assertIn("Work remains: not recorded, checked <time", section)

    def test_boolean_open_threads_is_not_a_count(self) -> None:
        self.data["prs"]["example-org/alpha#12"]["open_threads"] = True
        self.assertNotIn("True open threads", self.page())

    def test_reply_survives_leading_newline(self) -> None:
        # Browsers drop one newline right after <pre>; the page adds its own.
        self.session(2)["ask"]["ready_reply"] = "\nYes, merge it."
        self.assertIn('">\n\nYes, merge it.</pre>', self.page())


class NeedsGroupTest(RenderTestBase):
    def group_of(self, kind: str, gate: str, task_done: bool) -> str:
        session = {"ask": {"kind": kind, "gate": gate}, "task_done": task_done}
        return render.needs_group(session)

    def test_first_match_wins(self) -> None:
        cases = [
            ("outside_step", "merge", True, "outside"),
            ("moot", "question", False, "closeout"),
            ("moot", "merge", True, "closeout"),
            ("real_decision", "merge", False, "decision"),
            ("real_decision", "closeout", True, "decision"),
            ("simple_yes", "closeout", True, "closeout"),
            ("simple_yes", "closeout", False, "reply"),
            ("choose", "closeout", True, "closeout"),
            ("simple_yes", "merge", False, "merge"),
            ("simple_yes", "merge", True, "merge"),
            ("choose", "question", False, "reply"),
            ("simple_yes", "chain", False, "reply"),
        ]
        for kind, gate, task_done, expected in cases:
            with self.subTest(kind=kind, gate=gate, task_done=task_done):
                self.assertEqual(self.group_of(kind, gate, task_done), expected)

    def test_every_kind_and_gate_lands_in_one_group(self) -> None:
        from lrh import steward_snapshot

        keys = {key for key, _, _ in render.NEEDS_GROUPS}
        for kind in steward_snapshot.ASK_KINDS:
            for gate in steward_snapshot.ASK_GATES:
                for task_done in (True, False):
                    self.assertIn(self.group_of(kind, gate, task_done), keys)

    def test_moot_without_task_done_is_shown(self) -> None:
        ask = self.session(6)
        ask["task_done"] = False
        ask["ask"]["gate"] = "question"
        page = self.page()
        closeouts = page.split('id="needs-closeout"', 1)[1].split("</section>", 1)[0]
        self.assertIn("Old question about formatting", closeouts)


class CardTest(RenderTestBase):
    def test_copy_text_equals_ready_reply(self) -> None:
        page = self.page()
        card = self.card_for(page, "Land the example docs")
        reply_id = re.search(r'data-copy="([^"]+)"', card).group(1)
        text = re.search(rf'<pre id="{reply_id}">(.*?)</pre>', card, re.S).group(1)
        self.assertTrue(text.startswith("\n"))
        self.assertEqual(html_unescape(text[1:]), self.session(2)["ask"]["ready_reply"])

    def test_no_copy_button_without_reply(self) -> None:
        page = self.page()
        for title in ("Decide the release scope", "Delete the stale branch"):
            card = self.card_for(page, title)
            self.assertNotIn("data-copy", card)
            self.assertNotIn("Ready reply", card)

    def test_card_with_no_locks(self) -> None:
        card = self.card_for(self.page(), "Pick a storage layout")
        self.assertNotIn("Pinned to", card)
        self.assertNotIn("Check before sending", card)

    def test_fresh_card_is_not_stale(self) -> None:
        card = self.card_for(self.page(), "Land the example docs")
        self.assertIn("Pinned to", card)
        self.assertNotIn("Check before sending", card)

    def _add_second_pr(self, head_sha: str, checked_at: str) -> None:
        self.data["prs"]["example-org/beta#40"] = {
            "state": "OPEN",
            "head_sha": head_sha,
            "checked_at": checked_at,
        }
        self.session(2)["prs"].append("example-org/beta#40")
        self.session(2)["ask"]["locks"].append(
            {"pr": "example-org/beta#40", "head_sha": "bbbbbbb"}
        )

    def test_several_locks_all_listed(self) -> None:
        self._add_second_pr("bbbbbbb", "2026-01-15T11:50:00Z")
        card = self.card_for(self.page(), "Land the example docs")
        self.assertIn("example-org/alpha#12", card)
        self.assertIn("example-org/beta#40", card)
        self.assertNotIn("Check before sending", card)

    def test_one_moved_head_among_several_locks_is_stale(self) -> None:
        self._add_second_pr("ccccccc", "2026-01-15T11:50:00Z")
        card = self.card_for(self.page(), "Land the example docs")
        self.assertIn("Check before sending", card)
        self.assertIn("example-org/beta#40 head moved", card)

    def test_one_old_check_among_several_locks_is_stale(self) -> None:
        self._add_second_pr("bbbbbbb", "2026-01-13T11:50:00Z")
        card = self.card_for(self.page(), "Land the example docs")
        self.assertIn("Check before sending", card)
        self.assertIn("example-org/beta#40 was checked more than 24 h ago", card)

    def test_old_evidence_is_stale(self) -> None:
        self.session(3)["verified"]["at"] = "2026-01-14T11:00:00Z"
        card = self.card_for(self.page(), "Pick a storage layout")
        self.assertIn("evidence is more than 24 h old", card)

    def test_missing_evidence_is_stale(self) -> None:
        del self.session(3)["verified"]
        card = self.card_for(self.page(), "Pick a storage layout")
        self.assertIn("Check before sending", card)
        self.assertIn("no evidence recorded", card)
        self.assertIn("No evidence recorded.", card)

    def test_staleness_reasons_directly(self) -> None:
        generated = render.steward_snapshot.parse_timestamp("2026-01-15T12:00:00Z")
        self.assertEqual(render.staleness({}, {}, generated), ["no evidence recorded"])
        fresh = {"verified": {"at": "2026-01-15T11:00:00Z"}}
        self.assertEqual(render.staleness(fresh, {}, generated), [])


class SafetyTest(RenderTestBase):
    HOSTILE = '</script><img src=x onerror="alert(1)"> & "quotes" \u2028 \u2029'

    def test_hostile_text_is_escaped_everywhere(self) -> None:
        self.session(2)["title"] = self.HOSTILE
        self.session(2)["ask"]["question"] = self.HOSTILE
        self.session(2)["ask"]["ready_reply"] = self.HOSTILE
        self.data["user_actions"][0]["text"] = self.HOSTILE
        page = self.page()
        collector = _parse(page)
        self.assertFalse([tag for tag, _ in collector.tags if tag == "img"])
        self.assertNotIn("<img", page)
        self.assertIn("&lt;/script&gt;&lt;img src=x onerror=", page)

    def test_embedded_json_cannot_close_its_element(self) -> None:
        self.session(2)["title"] = self.HOSTILE
        page = self.page()
        collector = _parse(page)
        data_scripts = [
            body
            for attrs, body in collector.scripts
            if attrs.get("type") == "application/json"
        ]
        self.assertEqual(len(data_scripts), 1)
        self.assertNotIn("<", data_scripts[0])
        self.assertNotIn("\u2028", data_scripts[0])
        self.assertNotIn("\u2029", data_scripts[0])
        self.assertEqual(json.loads(data_scripts[0]), self.data)

    def test_titles_are_shown_exactly(self) -> None:
        self.session(2)["title"] = "Fix `parse` and **bold** claims"
        page = self.page()
        self.assertIn("Fix `parse` and **bold** claims", page)
        self.assertNotIn("<code>parse</code>", page)

    def test_no_external_resource_loads(self) -> None:
        collector = _parse(self.page(output_format="standalone"))
        for tag, attrs in collector.tags:
            self.assertNotIn("src", attrs, tag)
            if tag == "link":
                self.fail(f"unexpected <link> {attrs}")
        self.assertNotIn("@import", self.page())
        self.assertNotIn("url(", self.page())

    def test_links_are_https_or_same_page(self) -> None:
        self.data["user_actions"][0]["url"] = "http://insecure.example/run"
        self.session(1)["next_step"] = (
            "See https://example.com/a, then http://insecure.example/b "
            "and javascript:alert(1) or claude://session/1."
        )
        page = self.page(output_format="standalone")
        hrefs = [attrs.get("href") for tag, attrs in _parse(page).tags if tag == "a"]
        self.assertTrue(hrefs)
        ids = {session["session_id"] for session in self.data["sessions"]}
        session_links = {f"claude://claude.ai/epitaxy/{sid}" for sid in ids}
        for href in hrefs:
            self.assertTrue(
                href.startswith(("https://", "#")) or href in session_links, href
            )
        self.assertIn('href="https://example.com/a"', page)
        self.assertNotIn('href="http://', page)
        self.assertNotIn('href="claude://session/1', page)
        self.assertIn("http://insecure.example/run", page)  # shown as text

    def test_pr_keys_link_to_github(self) -> None:
        page = self.page()
        self.assertIn(
            '<a href="https://github.com/example-org/alpha/pull/12">'
            "example-org/alpha#12</a>",
            page,
        )

    def test_standalone_titles_link_to_the_session(self) -> None:
        session = self.session(3)
        page = self.page(output_format="standalone")
        self.assertIn(
            '<a class="session-link" href="claude://claude.ai/epitaxy/'
            f'{session["session_id"]}"><span class="session-title">',
            page,
        )
        self.assertIn("<h1>Work Dashboard</h1>", page)
        unblocks = page.split("Unblocks: ", 1)[1].split("</p>", 1)[0]
        self.assertIn('<a class="session-link"', unblocks)
        self.assertNotIn("Copy session link</button>", page)

    def test_artifact_titles_have_a_copy_button_instead_of_a_link(self) -> None:
        session = self.session(3)
        session["title"] = 'A "quoted" <b>title</b>'
        page = self.page()
        tags = _parse(page).tags
        for tag, attrs in tags:
            if tag == "a":
                self.assertTrue(attrs["href"].startswith(("https://", "#")), attrs)
        buttons = [
            attrs
            for tag, attrs in tags
            if tag == "button" and "data-session-link" in attrs
        ]
        link = f"claude://claude.ai/epitaxy/{session['session_id']}"
        own = [b for b in buttons if b["data-session-link"] == link]
        self.assertTrue(own)
        self.assertEqual(own[0]["aria-label"], f"Copy session link: {session['title']}")
        ids = {s["session_id"] for s in self.data["sessions"]}
        links = {f"claude://claude.ai/epitaxy/{sid}" for sid in ids}
        self.assertEqual({b["data-session-link"] for b in buttons}, links)
        unblocks = page.split("Unblocks: ", 1)[1].split("</p>", 1)[0]
        self.assertIn("Copy session link</button>", unblocks)
        self.assertIn('id="copy-status" class="visually-hidden" role="status"', page)

    def test_unsafe_session_ids_are_not_linked(self) -> None:
        for bad in (
            "local_a b",
            "local_not-a-uuid",
            "a6e3e7d1-6dca-4a75-999f-73b646ceb1fa",
            "local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa?x=1",
            "local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa\n",
            "local_a&x=1",
            'local_"onclick=',
            "local_a/../b",
            "local_",
            "local_a\n",
            "session_1",
            None,
            7,
        ):
            with self.subTest(bad=bad):
                self.assertIsNone(render.session_url(bad))
        session = self.session(6)
        session["session_id"] = "local_a&x=1"
        for link in (True, False):
            label = render.session_name(session, link=link)
            self.assertNotIn("<a", label)
            self.assertNotIn("<button", label)
            self.assertIn("session-title", label)

    def test_linkify_trims_trailing_punctuation(self) -> None:
        self.assertEqual(
            render.linkify("see https://example.com/x)."),
            'see <a href="https://example.com/x">https://example.com/x</a>).',
        )
        self.assertEqual(render.linkify("bare https:// only"), "bare https:// only")


class PrListsTest(RenderTestBase):
    """Every list of sessions shows each PR's link and state."""

    KEY = "example-org/alpha#77"
    LINK = '<a href="https://github.com/example-org/alpha/pull/77">'

    def section(self, name: str) -> str:
        return self.page().split(f'<section id="{name}"', 1)[1].split("</section>")[0]

    def test_each_list_shows_prs(self) -> None:
        for session in self.data["sessions"]:
            session["prs"] = [self.KEY]
        for name in ("threads", "parked", "ready-to-close", "unsorted"):
            with self.subTest(section=name):
                body = self.section(name)
                self.assertIn(f"{self.LINK}{self.KEY}</a> · MERGED", body)
                self.assertNotIn("None", body)

    def test_tables_have_as_many_cells_as_headings(self) -> None:
        for name in ("threads", "parked", "unsorted"):
            table = self.section(name).split("<table", 1)[1].split("</table>", 1)[0]
            row = table.split("<tbody>", 1)[1].split("</tr>", 1)[0]
            with self.subTest(section=name):
                self.assertIn('<th scope="col">PRs</th>', table)
                self.assertEqual(table.count("<th "), row.count("<td>"))


class UntriagedSignalsTest(RenderTestBase):
    def setUp(self) -> None:
        super().setUp()
        self.target = next(
            s for s in self.data["sessions"] if s["lifecycle"] == "working"
        )
        self.target["triage"] = "untriaged"
        self.target["hard_stops"] = [
            "open_question: Merge it <now>?",
            "open_offer: ends with a question: 'Shall I?'",
            "open_pr_acted_on: example-org/alpha#1 is OPEN",
        ]

    def block(self) -> str:
        page = self.page()
        needs = page.split('<section id="needs-you"', 1)[1].split("</section>", 1)[0]
        self.assertIn('id="untriaged-signals"', needs)
        return needs.split('id="untriaged-signals"', 1)[1]

    def test_questions_offers_and_inbox_items_are_shown(self) -> None:
        block = self.block()
        self.assertIn("Question: Merge it &lt;now&gt;?", block)
        self.assertIn("Offer: ends with a question: &#x27;Shall I?&#x27;", block)
        self.assertNotIn("example-org/alpha#1 is OPEN", block)
        link = f"claude://claude.ai/epitaxy/{self.target['session_id']}"
        self.assertIn(f'data-session-link="{link}"', block)
        self.assertIn("INBOX-004", block)
        self.assertIn('<a href="https://example.com/notes">', block)

    def test_signals_come_last_and_are_not_counted(self) -> None:
        page = self.page()
        self.assertLess(
            page.index('id="needs-closeout"'), page.index('id="untriaged-signals"')
        )
        count = r'<h2>Needs you <span class="section-count">(\d+)</span>'
        with_signals = re.search(count, page).group(1)
        self.target["hard_stops"] = []
        del self.data["inbox_items"]
        page = self.page()
        self.assertNotIn('id="untriaged-signals"', page)
        self.assertEqual(re.search(count, page).group(1), with_signals)

    def signals(self) -> int:
        generated = steward_snapshot.parse_timestamp(self.data["generated_at"])
        return len(render.session_signals(self.target, generated))

    def test_only_a_recent_judgment_hides_signals(self) -> None:
        self.data["generated_at"] = "2026-01-15T12:00:00Z"
        verified = {"by": "steward", "method": "read"}
        self.assertEqual(self.signals(), 2)
        for triage, at, expected in (
            ("stale", "2026-01-15T11:00:00Z", 2),
            ("verified", "2026-01-15T11:00:00Z", 0),
            ("verified", "2026-01-14T12:00:00Z", 0),
            ("verified", "2026-01-14T11:59:59Z", 2),
            ("verified", "2026-01-15T12:00:00Z", 0),
            ("verified", "2026-01-17T12:00:00Z", 2),
        ):
            with self.subTest(triage=triage, at=at):
                self.target.update(triage=triage, verified={**verified, "at": at})
                self.assertEqual(self.signals(), expected)
        del self.target["verified"]
        self.assertEqual(self.signals(), 2)
        self.target.update(triage="untriaged", lifecycle="waiting_on_user")
        self.assertEqual(self.signals(), 0)

    def test_inbox_item_fields_are_escaped(self) -> None:
        self.data["inbox_items"] = [
            {"id": "<b>1", "text": "<b>2", "destination": "<b>3", "where": "<b>4"}
        ]
        block = self.block()
        self.assertNotIn("<b>", block)
        for number in range(1, 5):
            self.assertIn(f"&lt;b&gt;{number}", block)

    def test_empty_text_does_not_contradict_the_signals(self) -> None:
        self.data["user_actions"] = []
        self.data["sessions"] = [self.target]
        self.assertIn("Nothing has been judged to need you yet.", self.page())
        self.target["hard_stops"] = []
        self.data["inbox_items"] = []
        self.assertIn("Nothing needs you.", self.page())


class FormatTest(RenderTestBase):
    def test_artifact_has_no_doctype(self) -> None:
        page = self.page()
        self.assertTrue(page.startswith("<title>Work Dashboard</title>"))
        self.assertNotIn("<!doctype", page.lower())

    def test_standalone_is_a_document(self) -> None:
        page = self.page(output_format="standalone")
        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertIn("</html>", page)

    def test_unknown_format_is_refused(self) -> None:
        with self.assertRaises(render.RenderError):
            self.page(output_format="pdf")

    def test_invalid_snapshot_is_refused(self) -> None:
        broken = copy.deepcopy(self.data)
        broken["schema_version"] = 2
        with self.assertRaises(render.RenderError):
            render.render(broken)

    def test_template_ships_as_package_data(self) -> None:
        import importlib.resources as resources

        template = resources.files("lrh.steward_dashboard").joinpath(
            "templates", "dashboard.html"
        )
        self.assertTrue(template.is_file())


def html_unescape(text: str) -> str:
    import html

    return html.unescape(text)


if __name__ == "__main__":
    unittest.main()

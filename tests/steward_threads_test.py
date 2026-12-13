import copy
import json
import pathlib
import unittest

import yaml

from lrh import steward_snapshot, steward_threads

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "steward"


def _sid(number: int) -> str:
    return f"local_00000000-0000-4000-8000-{number:012d}"


def _load_yaml(name: str):
    return yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))


def _load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ResolveTestBase(unittest.TestCase):
    def resolve(self, threads, facts) -> steward_threads.Resolution:
        self.assertEqual(steward_snapshot.validate_threads(threads)[0], [])
        self.assertEqual(steward_threads.validate_facts(facts)[0], [])
        return steward_threads.resolve(threads, facts)

    def by_id(self, resolution) -> dict:
        return {item.session_id: item for item in resolution.sessions}


class EveryRuleTest(ResolveTestBase):
    def setUp(self) -> None:
        self.threads = _load_yaml("threads_valid.yaml")
        self.facts = _load_json("session_facts_valid.json")
        self.result = self.by_id(self.resolve(self.threads, self.facts))

    def assigned(self, number: int) -> tuple:
        thread = self.result[_sid(number)].thread
        return thread["id"], thread["assigned_by"], thread["candidates"]

    def test_each_rule_assigns(self) -> None:
        expected = {
            1: ("alpha-tools-cli", "pin"),
            2: ("alpha-tools-cli", "work_item"),
            3: ("alpha-tools", "workstream"),
            4: ("alpha-tools", "pr_author"),
            5: ("beta", "pin"),
            6: ("alpha", "repo"),
            7: ("beta", "sidebar_group"),
        }
        for number, (thread_id, rule) in expected.items():
            with self.subTest(session=number):
                self.assertEqual(self.assigned(number), (thread_id, rule, []))

    def test_pin_beats_every_other_rule(self) -> None:
        # Session 1 also matches alpha-tools-cli's work item and alpha's repo;
        # session 5's repo is alpha but it is pinned to beta.
        self.assertEqual(self.assigned(5)[:2], ("beta", "pin"))

    def test_work_item_is_tried_before_workstream(self) -> None:
        # Session 2 lists both; the work item names the more specific thread.
        self.assertEqual(self.assigned(2)[:2], ("alpha-tools-cli", "work_item"))

    def test_earlier_rules_beat_later_ones(self) -> None:
        self.assertEqual(self.assigned(3)[1], "workstream")  # over sidebar_group
        self.assertEqual(self.assigned(4)[1], "pr_author")  # over repo
        self.assertEqual(self.assigned(6)[1], "repo")  # over sidebar_group

    def test_pr_author_and_repo_ignore_case(self) -> None:
        self.assertEqual(self.facts["sessions"][3]["pr_authors"], ["Example-Bot"])
        self.assertEqual(self.assigned(4)[0], "alpha-tools")
        self.assertEqual(self.facts["sessions"][5]["repo"], "Example-Org/Alpha")
        self.assertEqual(self.assigned(6)[0], "alpha")

    def test_work_items_match_exactly(self) -> None:
        facts = {
            "sessions": [
                {"session_id": _sid(40), "title": "x", "work_items": ["wi-example-cli"]}
            ]
        }
        item = self.resolve(self.threads, facts).sessions[0]
        self.assertTrue(item.unsorted)

    def test_sidebar_group_matches_exactly(self) -> None:
        facts = {
            "sessions": [
                {"session_id": _sid(41), "title": "x", "sidebar_group": "beta work"}
            ]
        }
        self.assertTrue(self.resolve(self.threads, facts).sessions[0].unsorted)

    def test_unsorted_without_candidates(self) -> None:
        self.assertEqual(self.assigned(9), (None, None, []))

    def test_counts_and_unsorted_list(self) -> None:
        resolution = self.resolve(self.threads, self.facts)
        self.assertEqual(
            resolution.counts,
            {
                "pin": 2,
                "work_item": 1,
                "workstream": 1,
                "pr_author": 1,
                "repo": 1,
                "sidebar_group": 1,
                "unsorted": 2,
            },
        )
        self.assertEqual(resolution.unsorted, [_sid(8), _sid(9)])
        self.assertEqual(resolution.warnings, ())


class TieTest(ResolveTestBase):
    def setUp(self) -> None:
        self.threads = _load_yaml("threads_ties.yaml")
        self.facts = _load_json("session_facts_ties.json")
        self.result = self.by_id(self.resolve(self.threads, self.facts))

    def test_a_tie_at_every_rule_is_unsorted_with_candidates(self) -> None:
        for number in range(21, 26):
            with self.subTest(session=number):
                thread = self.result[_sid(number)].thread
                self.assertEqual(thread["id"], None)
                self.assertEqual(thread["assigned_by"], None)
                self.assertEqual(thread["candidates"], ["north", "south"])

    def test_a_tie_does_not_fall_through(self) -> None:
        # Sessions 21-24 also carry the sidebar group "South only", which on
        # its own would assign south; the earlier tie stops evaluation.
        lone = {
            "sessions": [
                {"session_id": _sid(50), "title": "x", "sidebar_group": "South only"}
            ]
        }
        alone = self.resolve(self.threads, lone).sessions[0].thread
        self.assertEqual(alone["id"], "south")
        for number in range(21, 25):
            self.assertIsNone(self.result[_sid(number)].thread["id"])

    def test_a_pin_breaks_any_tie(self) -> None:
        threads = copy.deepcopy(self.threads)
        threads["pins"] = {_sid(21): "south"}
        item = self.by_id(self.resolve(threads, self.facts))[_sid(21)]
        self.assertEqual(
            item.thread, {"id": "south", "assigned_by": "pin", "candidates": []}
        )

    def test_repo_maps_children_to_one_root(self) -> None:
        # north-api and north-web both list the repository; both map to the
        # root north, which is one candidate, not a tie.
        thread = self.result[_sid(26)].thread
        self.assertEqual(
            thread, {"id": "north", "assigned_by": "repo", "candidates": []}
        )

    def test_repo_ties_list_roots_in_declared_order(self) -> None:
        threads = {
            "threads": [
                {
                    "id": "a-kid",
                    "title": "A kid",
                    "parent": "a",
                    "match": {"repos": ["example-org/x"]},
                },
                {"id": "b", "title": "B", "match": {"repos": ["example-org/x"]}},
                {"id": "a", "title": "A"},
            ]
        }
        facts = {
            "sessions": [
                {"session_id": _sid(52), "title": "x", "repo": "example-org/x"}
            ]
        }
        thread = self.resolve(threads, facts).sessions[0].thread
        self.assertEqual(thread["candidates"], ["b", "a"])

    def test_repo_never_assigns_a_child(self) -> None:
        threads = {
            "threads": [
                {"id": "root", "title": "Root"},
                {
                    "id": "leaf",
                    "title": "Leaf",
                    "parent": "root",
                    "match": {"repos": ["example-org/leaf"]},
                },
            ]
        }
        facts = {
            "sessions": [
                {"session_id": _sid(51), "title": "x", "repo": "example-org/leaf"}
            ]
        }
        thread = self.resolve(threads, facts).sessions[0].thread
        self.assertEqual(thread["id"], "root")


class SuggestionTest(ResolveTestBase):
    def setUp(self) -> None:
        self.threads = _load_yaml("threads_valid.yaml")

    def resolve_titles(self, *titles: str) -> list:
        facts = {
            "sessions": [
                {"session_id": _sid(60 + index), "title": title}
                for index, title in enumerate(titles)
            ]
        }
        return list(self.resolve(self.threads, facts).sessions)

    def test_title_or_id_as_whole_words(self) -> None:
        items = self.resolve_titles(
            "Beta project follow-up",
            "Polish the ALPHA   tools page",
            "alphabetagamma",
            "Write the alpha CLI notes",
        )
        self.assertEqual(items[0].suggestions, ("beta",))
        # "alpha tools" is alpha-tools's id read as words; "alpha" is too.
        self.assertEqual(items[1].suggestions, ("alpha", "alpha-tools"))
        self.assertEqual(items[2].suggestions, ())
        self.assertEqual(items[3].suggestions, ("alpha", "alpha-tools-cli"))

    def test_hyphenated_id_in_the_title(self) -> None:
        items = self.resolve_titles(
            "Fix alpha-tools-cli bug", "Fix Alpha Tools CLI bug"
        )
        for item in items:
            self.assertEqual(
                item.suggestions, ("alpha", "alpha-tools", "alpha-tools-cli")
            )

    def test_case_folds_like_the_rules(self) -> None:
        threads = {"threads": [{"id": "street", "title": "Straße work"}]}
        facts = {"sessions": [{"session_id": _sid(70), "title": "STRASSE WORK today"}]}
        item = self.resolve(threads, facts).sessions[0]
        self.assertEqual(item.suggestions, ("street",))

    def test_suggestions_never_assign(self) -> None:
        item = self.resolve_titles("Beta project follow-up")[0]
        self.assertTrue(item.unsorted)
        self.assertEqual(item.thread["candidates"], [])

    def test_assigned_sessions_get_no_suggestions(self) -> None:
        facts = _load_json("session_facts_valid.json")
        resolution = self.resolve(self.threads, facts)
        for item in resolution.sessions:
            if not item.unsorted:
                self.assertIsNone(item.suggestions)
                self.assertNotIn("suggestions", item.to_dict())
        unsorted = [item.to_dict() for item in resolution.sessions if item.unsorted]
        self.assertTrue(all("suggestions" in item for item in unsorted))


class StalePinTest(ResolveTestBase):
    def test_pin_for_an_absent_session_warns(self) -> None:
        threads = _load_yaml("threads_valid.yaml")
        facts = {"sessions": [{"session_id": _sid(1), "title": "Only one"}]}
        resolution = self.resolve(threads, facts)
        self.assertEqual(
            [(finding.code, finding.location) for finding in resolution.warnings],
            [("stale_pin", f"pins[{_sid(5)!r}]")],
        )


class ValidateFactsTest(unittest.TestCase):
    def codes(self, data) -> list:
        errors, warnings = steward_threads.validate_facts(data)
        self.assertEqual(warnings, [])
        return [(finding.code, finding.location) for finding in errors]

    def test_valid_fixture(self) -> None:
        self.assertEqual(self.codes(_load_json("session_facts_valid.json")), [])

    def test_invalid_fixture(self) -> None:
        self.assertEqual(
            self.codes(_load_json("session_facts_invalid.json")),
            [
                ("session_id", "sessions[0].session_id"),
                ("missing_field", "sessions[1].title"),
                ("duplicate_session", "sessions[2].session_id"),
                ("missing_field", "sessions[3].session_id"),
                ("wrong_type", "sessions[4].repo"),
                ("wrong_type", "sessions[4].work_items"),
                ("wrong_type", "sessions[5]"),
            ],
        )

    def test_top_level_shape(self) -> None:
        self.assertEqual(self.codes([]), [("facts_not_object", "$")])
        self.assertEqual(self.codes({}), [("missing_field", "sessions")])
        self.assertEqual(self.codes({"sessions": {}}), [("wrong_type", "sessions")])
        self.assertEqual(self.codes({"sessions": []}), [])


class RoundTripTest(ResolveTestBase):
    """Resolved thread objects drop into a snapshot and still validate."""

    def snapshot_with(self, threads_data, resolution) -> dict:
        snapshot = _load_json("snapshot_valid.json")
        snapshot["threads"] = [
            {
                "id": thread["id"],
                "title": thread["title"],
                "parent": thread.get("parent"),
            }
            for thread in threads_data["threads"]
        ]
        template = snapshot["sessions"][1]
        sessions = []
        for item in resolution.sessions:
            session = copy.deepcopy(template)
            session["session_id"] = item.session_id
            session["title"] = item.title
            session["thread"] = item.thread
            sessions.append(session)
        snapshot["sessions"] = sessions
        snapshot["user_actions"] = []
        return snapshot

    def test_valid_and_tie_results_validate(self) -> None:
        for threads_name, facts_name in (
            ("threads_valid.yaml", "session_facts_valid.json"),
            ("threads_ties.yaml", "session_facts_ties.json"),
        ):
            with self.subTest(facts=facts_name):
                threads = _load_yaml(threads_name)
                resolution = self.resolve(threads, _load_json(facts_name))
                snapshot = self.snapshot_with(threads, resolution)
                errors, _ = steward_snapshot.validate_snapshot(snapshot)
                self.assertEqual(errors, [])


class OutputTest(ResolveTestBase):
    def test_json_report_shape(self) -> None:
        threads = _load_yaml("threads_valid.yaml")
        resolution = self.resolve(threads, _load_json("session_facts_valid.json"))
        report = steward_threads.result_dict("t.yaml", "f.json", resolution, [])
        self.assertEqual(
            list(report),
            ["threads", "facts", "valid", "sessions", "unsorted", "counts", "warnings"],
        )
        self.assertEqual((report["threads"], report["facts"]), ("t.yaml", "f.json"))
        self.assertEqual(report["sessions"][7]["suggestions"], ["beta"])
        json.dumps(report)

    def test_text_keeps_one_line_per_session(self) -> None:
        threads = _load_yaml("threads_valid.yaml")
        facts = {"sessions": [{"session_id": _sid(80), "title": "Two\nlines  here"}]}
        text = steward_threads.format_text(self.resolve(threads, facts), [])
        self.assertEqual(text.splitlines()[0], f"{_sid(80)}  Two lines here: Unsorted")

    def test_rules_reuse_the_snapshot_vocabulary(self) -> None:
        self.assertIs(steward_threads.RULES, steward_snapshot.ASSIGNED_BY_VALUES)
        self.assertEqual(
            steward_threads.RULES,
            ("pin", "work_item", "workstream", "pr_author", "repo", "sidebar_group"),
        )

    def test_text_report(self) -> None:
        threads = _load_yaml("threads_ties.yaml")
        resolution = self.resolve(threads, _load_json("session_facts_ties.json"))
        text = steward_threads.format_text(resolution, [])
        self.assertIn(
            f"{_sid(21)}  Tie on work item: Unsorted (tied: north, south)", text
        )
        self.assertIn(f"{_sid(26)}  Two children, one root: north (by repo)", text)
        self.assertTrue(text.splitlines()[-1].startswith("counts: pin 0,"))


if __name__ == "__main__":
    unittest.main()

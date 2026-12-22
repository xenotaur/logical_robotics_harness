import copy
import json
import pathlib
import tempfile
import unittest

from lrh import steward_snapshot

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "steward"

# Every rule has a fixture named <kind>_<invalid|warning>_<code>.<ext>.
SNAPSHOT_ERROR_CODES = {
    "assignment",
    "duplicate_session",
    "duplicate_thread",
    "lifecycle_detail",
    "lock_pr_no_head",
    "missing_field",
    "parent_cycle",
    "pr_key",
    "question_length",
    "ready_reply",
    "schema",
    "schema_version",
    "session_id",
    "thread_id",
    "timestamp",
    "unknown_lock_pr",
    "unknown_parent",
    "unknown_thread",
    "vocabulary",
    "wrong_type",
}
SNAPSHOT_WARNING_CODES = {"deep_nesting", "missing_pr", "stale_verification"}
THREADS_ERROR_CODES = {
    "duplicate_thread",
    "match_key",
    "missing_field",
    "parent_cycle",
    "pin_session_id",
    "thread_id",
    "unknown_parent",
    "unknown_pin_thread",
    "wrong_type",
}
THREADS_WARNING_CODES = {"deep_nesting"}


def _codes(findings: list[steward_snapshot.Finding]) -> set[str]:
    return {finding.code for finding in findings}


def _fixture_codes(prefix: str, suffix: str) -> dict[str, pathlib.Path]:
    return {
        path.name[len(prefix) : -len(suffix)]: path
        for path in FIXTURES.glob(f"{prefix}*{suffix}")
    }


class FixtureTest(unittest.TestCase):
    """Each fixture breaks exactly the rule it is named after."""

    def _check(
        self,
        prefix: str,
        suffix: str,
        expected: set[str],
        load,
        validate,
        *,
        warning: bool,
    ) -> None:
        fixtures = _fixture_codes(prefix, suffix)
        self.assertEqual(set(fixtures), expected)
        for code, path in fixtures.items():
            with self.subTest(fixture=path.name):
                errors, warnings = validate(load(path))
                if warning:
                    self.assertEqual(errors, [])
                    self.assertEqual(_codes(warnings), {code})
                else:
                    self.assertEqual(_codes(errors), {code})
                    self.assertEqual(warnings, [])

    def test_valid_snapshot_has_no_findings(self) -> None:
        data = steward_snapshot.load_snapshot(FIXTURES / "snapshot_valid.json")
        self.assertEqual(steward_snapshot.validate_snapshot(data), ([], []))

    def test_valid_snapshot_covers_every_lifecycle_and_ask_kind(self) -> None:
        data = steward_snapshot.load_snapshot(FIXTURES / "snapshot_valid.json")
        lifecycles = {session["lifecycle"] for session in data["sessions"]}
        kinds = {
            session["ask"]["kind"] for session in data["sessions"] if "ask" in session
        }
        self.assertEqual(lifecycles, set(steward_snapshot.LIFECYCLES))
        self.assertEqual(kinds, set(steward_snapshot.ASK_KINDS))

    def test_valid_threads_has_no_findings(self) -> None:
        data = steward_snapshot.load_threads(FIXTURES / "threads_valid.yaml")
        self.assertEqual(steward_snapshot.validate_threads(data), ([], []))
        self.assertTrue(data["pins"])

    def test_snapshot_invalid_fixtures(self) -> None:
        self._check(
            "snapshot_invalid_",
            ".json",
            SNAPSHOT_ERROR_CODES,
            steward_snapshot.load_snapshot,
            steward_snapshot.validate_snapshot,
            warning=False,
        )

    def test_snapshot_warning_fixtures(self) -> None:
        self._check(
            "snapshot_warning_",
            ".json",
            SNAPSHOT_WARNING_CODES,
            steward_snapshot.load_snapshot,
            steward_snapshot.validate_snapshot,
            warning=True,
        )

    def test_threads_invalid_fixtures(self) -> None:
        self._check(
            "threads_invalid_",
            ".yaml",
            THREADS_ERROR_CODES,
            steward_snapshot.load_threads,
            steward_snapshot.validate_threads,
            warning=False,
        )

    def test_threads_warning_fixtures(self) -> None:
        self._check(
            "threads_warning_",
            ".yaml",
            THREADS_WARNING_CODES,
            steward_snapshot.load_threads,
            steward_snapshot.validate_threads,
            warning=True,
        )


class SnapshotRuleTest(unittest.TestCase):
    """Rule variants beyond the one-fixture-per-rule set."""

    def setUp(self) -> None:
        self.data = steward_snapshot.load_snapshot(FIXTURES / "snapshot_valid.json")

    def session(self, number: int) -> dict:
        return self.data["sessions"][number - 1]

    def errors(self) -> list[steward_snapshot.Finding]:
        errors, _ = steward_snapshot.validate_snapshot(self.data)
        return errors

    def assertOnlyError(self, code: str, location: str | None = None) -> None:
        errors = self.errors()
        self.assertEqual(_codes(errors), {code}, errors)
        if location is not None:
            self.assertIn(location, [finding.location for finding in errors])

    def test_top_level_must_be_an_object(self) -> None:
        errors, _ = steward_snapshot.validate_snapshot([1, 2])
        self.assertEqual(_codes(errors), {"wrong_type"})

    def test_each_top_level_field_is_required(self) -> None:
        for field in steward_snapshot.TOP_LEVEL_FIELDS:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                del data[field]
                errors, _ = steward_snapshot.validate_snapshot(data)
                self.assertIn(
                    ("missing_field", field),
                    [(finding.code, finding.location) for finding in errors],
                )

    def test_schema_version_true_is_not_one(self) -> None:
        self.data["schema_version"] = True
        self.assertOnlyError("schema_version")

    def test_unknown_fields_are_ignored(self) -> None:
        self.data["x_top"] = 1
        self.session(1)["x_session"] = {"anything": True}
        self.session(2)["ask"]["x_ask"] = []
        self.assertEqual(self.errors(), [])

    def test_each_vocabulary_is_enforced(self) -> None:
        cases = {
            "lifecycle": lambda: self.session(1).update(lifecycle="busy"),
            "triage": lambda: self.session(1).update(triage="maybe"),
            "ask.kind": lambda: self.session(2)["ask"].update(kind="maybe"),
            "ask.gate": lambda: self.session(2)["ask"].update(gate="maybe"),
            "done.reason": lambda: self.session(8)["done"].update(reason="bored"),
            "generator.kind": lambda: self.data["generator"].update(kind="robot"),
            "assigned_by": lambda: self.session(1)["thread"].update(
                assigned_by="title_keywords"
            ),
        }
        original = copy.deepcopy(self.data)
        for name, mutate in cases.items():
            with self.subTest(field=name):
                self.data = copy.deepcopy(original)
                mutate()
                self.assertOnlyError("vocabulary")

    def test_waiting_on_user_needs_an_ask(self) -> None:
        del self.session(2)["ask"]
        self.assertOnlyError("lifecycle_detail", "sessions[1].ask")

    def test_ready_reply_required_only_for_simple_yes_and_choose(self) -> None:
        for number in (4, 5, 6):  # real_decision, outside_step, moot
            self.session(number)["ask"].pop("ready_reply", None)
        self.assertEqual(self.errors(), [])
        self.session(3)["ask"]["ready_reply"] = None  # choose
        self.assertOnlyError("ready_reply", "sessions[2].ask.ready_reply")

    def test_ask_needs_kind_gate_and_question(self) -> None:
        for field in ("kind", "gate", "question"):
            with self.subTest(field=field):
                self.setUp()
                del self.session(4)["ask"][field]
                self.assertOnlyError("missing_field", f"sessions[3].ask.{field}")

    def test_parked_needs_waits_on(self) -> None:
        del self.session(7)["parked"]["waits_on"]
        self.assertOnlyError("lifecycle_detail", "sessions[6].parked.waits_on")

    def test_done_needs_reason_and_evidence(self) -> None:
        del self.session(8)["done"]["evidence"]
        self.assertOnlyError("lifecycle_detail", "sessions[7].done.evidence")
        self.setUp()
        del self.session(8)["done"]["reason"]
        self.assertOnlyError("lifecycle_detail", "sessions[7].done.reason")
        self.setUp()
        self.session(8)["done"] = None
        self.assertOnlyError("lifecycle_detail", "sessions[7].done")

    def test_archived_needs_close_log_row(self) -> None:
        self.session(11)["close_log_row"] = "  "
        self.assertOnlyError("lifecycle_detail", "sessions[10].close_log_row")

    def test_unsorted_candidates_must_be_declared(self) -> None:
        self.session(12)["thread"]["candidates"] = ["alpha", "gamma"]
        self.assertOnlyError("unknown_thread", "sessions[11].thread.candidates[1]")

    def test_unsorted_needs_null_assigned_by(self) -> None:
        self.session(12)["thread"]["assigned_by"] = "repo"
        self.assertOnlyError("assignment", "sessions[11].thread")

    def test_session_needs_a_thread_object(self) -> None:
        del self.session(1)["thread"]
        self.assertOnlyError("missing_field", "sessions[0].thread")

    def test_session_pr_keys_are_checked(self) -> None:
        self.session(2)["prs"] = ["alpha#12"]
        self.assertOnlyError("pr_key", "sessions[1].prs[0]")

    def test_lock_pr_key_is_checked(self) -> None:
        self.session(2)["ask"]["locks"][0]["pr"] = "example-org/alpha/12"
        self.assertOnlyError("pr_key", "sessions[1].ask.locks[0].pr")

    def test_null_head_is_allowed_but_missing_or_empty_is_not(self) -> None:
        pr = self.data["prs"]["example-org/alpha#77"]
        self.assertIsNone(pr["head_sha"])
        self.assertEqual(self.errors(), [])
        pr["head_sha"] = ""
        where = "prs['example-org/alpha#77'].head_sha"
        self.assertOnlyError("missing_field", where)
        del pr["head_sha"]
        self.assertOnlyError("missing_field", where)

    def test_inbox_items_are_optional_and_checked(self) -> None:
        self.data["inbox_items"] = [{"text": "no id"}]
        self.assertOnlyError("missing_field", "inbox_items[0].id")
        self.data["inbox_items"] = ["INBOX-1"]
        self.assertOnlyError("wrong_type", "inbox_items[0]")
        self.data["inbox_items"] = {}
        self.assertOnlyError("wrong_type", "inbox_items")
        del self.data["inbox_items"]
        self.assertEqual(self.errors(), [])

    def test_question_at_the_limit_is_allowed(self) -> None:
        self.session(4)["ask"]["question"] = "x" * steward_snapshot.QUESTION_MAX_CHARS
        self.assertEqual(self.errors(), [])

    def test_question_record_is_optional_and_checked(self) -> None:
        ask = self.session(2)["ask"]
        for value in (None, "gq-20261222T205225Z-0123456789ab"):
            ask["question_record"] = value
            self.assertEqual(self.errors(), [])
        for value in ("", 7, ["x"], "../gq-20261222T205225Z-0123456789ab"):
            with self.subTest(value=value):
                ask["question_record"] = value
                self.assertOnlyError(
                    "question_record", "sessions[1].ask.question_record"
                )

    def test_steward_session_id_is_checked(self) -> None:
        self.data["generator"]["steward_session"] = "controller"
        self.assertOnlyError("session_id", "generator.steward_session")

    def test_nested_timestamps_are_checked(self) -> None:
        self.session(1)["verified"]["at"] = "2026-01-15"
        self.assertOnlyError("timestamp", "sessions[0].verified.at")
        self.setUp()
        self.data["prs"]["example-org/alpha#12"]["checked_at"] = "yesterday"
        self.assertOnlyError("timestamp")

    def test_freshness_boundary(self) -> None:
        self.session(1)["verified"]["at"] = "2026-01-14T12:00:00Z"  # exactly 24h
        self.assertEqual(steward_snapshot.validate_snapshot(self.data)[1], [])

    def test_cycle_is_reported_once(self) -> None:
        self.data["threads"][0]["parent"] = "alpha-tools-cli"
        errors = [f for f in self.errors() if f.code == "parent_cycle"]
        self.assertEqual(len(errors), 1)

    def test_assignment_keys_must_be_present(self) -> None:
        self.session(1)["thread"] = {}
        errors = self.errors()
        self.assertEqual(_codes(errors), {"missing_field"})
        self.assertEqual(
            sorted(finding.location for finding in errors),
            ["sessions[0].thread.assigned_by", "sessions[0].thread.id"],
        )
        self.setUp()
        del self.session(12)["thread"]["assigned_by"]  # Unsorted, id null
        self.assertOnlyError("missing_field", "sessions[11].thread.assigned_by")

    def test_optional_containers_are_type_checked(self) -> None:
        cases = {
            "work_remains": [],
            "work_items": {},
            "inbox": "INBOX-1",
            "hard_stops": True,
            "review_flags": {"a": 1},
        }
        original = copy.deepcopy(self.data)
        for field, value in cases.items():
            with self.subTest(field=field):
                self.data = copy.deepcopy(original)
                self.session(9)[field] = value
                self.assertOnlyError("wrong_type", f"sessions[8].{field}")

    def test_retained_detail_is_validated_after_lifecycle_change(self) -> None:
        session = self.session(9)  # cleanup
        session["done"] = {"reason": "bored", "evidence": "x"}
        self.assertOnlyError("vocabulary", "sessions[8].done.reason")
        self.setUp()
        self.session(9)["parked"] = {"waits_on": "x", "since": "last week"}
        self.assertOnlyError("timestamp", "sessions[8].parked.since")

    def test_parked_fired_must_be_boolean(self) -> None:
        self.session(7)["parked"]["fired"] = "false"
        self.assertOnlyError("wrong_type", "sessions[6].parked.fired")

    def test_schema_version_float_is_not_one(self) -> None:
        self.data["schema_version"] = 1.0
        self.assertOnlyError("schema_version")

    def test_unhashable_values_are_reported_not_raised(self) -> None:
        cases = {
            "unknown_parent": lambda: self.data["threads"][1].update(parent=["alpha"]),
            "thread_id": lambda: self.data["threads"].append(
                {"id": ["x"], "title": "List id"}
            ),
            "unknown_thread": lambda: self.session(1)["thread"].update(id=["alpha"]),
        }
        original = copy.deepcopy(self.data)
        for code, mutate in cases.items():
            with self.subTest(code=code):
                self.data = copy.deepcopy(original)
                mutate()
                self.assertOnlyError(code)
        for candidate in (["alpha"], {"id": "alpha"}):
            with self.subTest(candidate=candidate):
                self.data = copy.deepcopy(original)
                self.session(12)["thread"]["candidates"] = [candidate]
                self.assertOnlyError("unknown_thread")

    def test_non_text_required_field_says_so(self) -> None:
        self.session(4)["ask"]["question"] = 5
        errors = self.errors()
        self.assertEqual(_codes(errors), {"missing_field"})
        self.assertIn("non-empty text", errors[0].message)

    def test_unblocks_entries_are_session_ids(self) -> None:
        self.data["user_actions"][0]["unblocks"] = ["controller"]
        self.assertOnlyError("session_id", "user_actions[0].unblocks[0]")

    def test_parked_without_parked_object(self) -> None:
        del self.session(7)["parked"]
        self.assertOnlyError("lifecycle_detail", "sessions[6].parked")

    def test_nested_required_fields(self) -> None:
        pr = "prs['example-org/alpha#12']"
        cases = {
            "sources[0].fetched_at": lambda: self.data["sources"][0].pop("fetched_at"),
            f"{pr}.state": lambda: self.data["prs"]["example-org/alpha#12"].pop(
                "state"
            ),
            f"{pr}.head_sha": lambda: self.data["prs"]["example-org/alpha#12"].pop(
                "head_sha"
            ),
            f"{pr}.ci.total": lambda: self.data["prs"]["example-org/alpha#12"][
                "ci"
            ].pop("total"),
            "user_actions[0].text": lambda: self.data["user_actions"][0].pop("text"),
            "ready_to_start[0].task": lambda: self.data["ready_to_start"][0].pop(
                "task"
            ),
            "sessions[0].verified.method": lambda: self.session(1)["verified"].pop(
                "method"
            ),
            "sessions[0].verified.at": lambda: self.session(1)["verified"].pop("at"),
        }
        original = copy.deepcopy(self.data)
        for location, mutate in cases.items():
            with self.subTest(location=location):
                self.data = copy.deepcopy(original)
                mutate()
                self.assertOnlyError("missing_field", location)


class ThreadsRuleTest(unittest.TestCase):
    def test_top_level_must_be_a_mapping(self) -> None:
        errors, _ = steward_snapshot.validate_threads(["alpha"])
        self.assertEqual(_codes(errors), {"wrong_type"})

    def test_threads_is_required(self) -> None:
        errors, _ = steward_snapshot.validate_threads({"pins": {}})
        self.assertEqual(_codes(errors), {"missing_field"})

    def test_yaml_boolean_id_is_not_a_slug(self) -> None:
        errors, _ = steward_snapshot.validate_threads(
            {"threads": [{"id": False, "title": "no"}]}
        )
        self.assertEqual(_codes(errors), {"thread_id"})

    def test_self_parent_is_a_cycle(self) -> None:
        errors, _ = steward_snapshot.validate_threads(
            {"threads": [{"id": "a", "title": "A", "parent": "a"}]}
        )
        self.assertEqual(_codes(errors), {"parent_cycle"})

    def test_thread_without_id(self) -> None:
        errors, _ = steward_snapshot.validate_threads({"threads": [{"title": "A"}]})
        self.assertEqual(_codes(errors), {"missing_field"})

    def test_unhashable_parent_and_pin_are_reported_not_raised(self) -> None:
        errors, _ = steward_snapshot.validate_threads(
            {
                "threads": [{"id": "a", "title": "A", "parent": ["x"]}],
                "pins": {"local_1": ["a"]},
            }
        )
        self.assertEqual(_codes(errors), {"unknown_parent", "unknown_pin_thread"})

    def test_unknown_fields_are_ignored(self) -> None:
        errors, warnings = steward_snapshot.validate_threads(
            {"version_note": 1, "threads": [{"id": "a", "title": "A", "colour": "red"}]}
        )
        self.assertEqual((errors, warnings), ([], []))


class HelperTest(unittest.TestCase):
    def test_parse_timestamp(self) -> None:
        self.assertIsNotNone(steward_snapshot.parse_timestamp("2026-01-15T12:00:00Z"))
        self.assertIsNotNone(
            steward_snapshot.parse_timestamp("2026-01-15T12:00:00.5+05:30")
        )
        for bad in (
            "2026-01-15T12:00:00",
            "2026-01-15",
            "2026-13-40T12:00:00Z",
            "2026-01-15T12:00Z",
            "2026-01-15T12:00:00Z\n",
            1700000000,
            None,
        ):
            with self.subTest(value=bad):
                self.assertIsNone(steward_snapshot.parse_timestamp(bad))

    def test_is_pr_key(self) -> None:
        self.assertTrue(steward_snapshot.is_pr_key("owner/repo.name#7"))
        for bad in (
            "repo#7",
            "owner/repo#0",
            "owner/repo",
            "#7",
            "o/r#7 ",
            "o/r#7\n",
            7,
        ):
            with self.subTest(value=bad):
                self.assertFalse(steward_snapshot.is_pr_key(bad))

    def test_is_session_id(self) -> None:
        self.assertTrue(steward_snapshot.is_session_id("local_abc"))
        self.assertFalse(steward_snapshot.is_session_id("local_"))
        self.assertFalse(steward_snapshot.is_session_id("abc"))


class LoadTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_bad_json_is_a_load_error(self) -> None:
        path = self.root / "bad.json"
        path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(steward_snapshot.LoadError):
            steward_snapshot.load_snapshot(path)

    def test_bad_yaml_is_a_load_error(self) -> None:
        path = self.root / "bad.yaml"
        path.write_text("threads: [unclosed", encoding="utf-8")
        with self.assertRaises(steward_snapshot.LoadError):
            steward_snapshot.load_threads(path)

    def test_unparsable_json_values_are_load_errors(self) -> None:
        cases = {
            "nan.json": '{"x": NaN}',
            "bigint.json": '{"x": ' + "9" * 5000 + "}",
            "deep.json": "[" * 100000 + "]" * 100000,
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                path = self.root / name
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(steward_snapshot.LoadError):
                    steward_snapshot.load_snapshot(path)

    def test_deep_nesting_is_a_load_error_wherever_it_sits(self) -> None:
        # Python 3.14 parses this nesting, and validate_snapshot would then
        # crash in repr(), so load_snapshot has to reject it on every version.
        deep = "[" * 100000 + "]" * 100000
        limit = steward_snapshot.MAX_JSON_DEPTH
        cases = {
            "whole_file.json": deep,
            "in_field.json": '{"schema": ' + deep + "}",
            "objects.json": '{"x": ' * (limit + 1) + "1" + "}" * (limit + 1),
            "just_over.json": "[" * (limit + 1) + "]" * (limit + 1),
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                path = self.root / name
                path.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(
                    steward_snapshot.LoadError, f"nested more than {limit} levels"
                ):
                    steward_snapshot.load_snapshot(path)

    def test_nesting_at_the_limit_loads(self) -> None:
        limit = steward_snapshot.MAX_JSON_DEPTH
        path = self.root / "at_limit.json"
        path.write_text("[" * limit + "]" * limit, encoding="utf-8")
        self.assertIsInstance(steward_snapshot.load_snapshot(path), list)

    def test_unconvertible_yaml_value_is_a_load_error(self) -> None:
        path = self.root / "bad_date.yaml"
        path.write_text("metadata: 2026-99-99\nthreads: []\n", encoding="utf-8")
        with self.assertRaises(steward_snapshot.LoadError):
            steward_snapshot.load_threads(path)

    def test_missing_file_is_a_load_error(self) -> None:
        with self.assertRaises(steward_snapshot.LoadError):
            steward_snapshot.load_snapshot(self.root / "absent.json")


class OutputTest(unittest.TestCase):
    def test_result_dict_and_text(self) -> None:
        finding = steward_snapshot.Finding("schema", "schema", "wrong")
        result = steward_snapshot.result_dict("p.json", [finding], [])
        self.assertEqual(
            json.loads(json.dumps(result)),
            {
                "path": "p.json",
                "valid": False,
                "errors": [
                    {"code": "schema", "location": "schema", "message": "wrong"}
                ],
                "warnings": [],
            },
        )
        text = steward_snapshot.format_text("p.json", [finding], [])
        self.assertIn("p.json: invalid (1 error(s), 0 warning(s))", text)
        self.assertIn("error [schema] schema: wrong", text)


if __name__ == "__main__":
    unittest.main()

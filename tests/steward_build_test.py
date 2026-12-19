import copy
import datetime
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import yaml

from lrh import steward_build, steward_snapshot, steward_workflow

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "steward" / "build"
NOW = "2026-12-13T00:00:00Z"


def _sid(number: int) -> str:
    return f"local_00000000-0000-4000-8000-{number:012d}"


def _json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _inputs(**overrides) -> steward_build.Inputs:
    values = {
        "sessions": _json("sessions.json"),
        "threads": yaml.safe_load((FIXTURES / "threads.yaml").read_text("utf-8")),
        "evidence": _json("evidence.json"),
        "scan": _json("scan.json"),
        "inbox": (FIXTURES / "inbox.md").read_text(encoding="utf-8"),
        "judgments": _json("judgments.json"),
    }
    values.update(overrides)
    return steward_build.Inputs(**values)


def _codes(findings) -> list[str]:
    return [finding.code for finding in findings]


class FixtureBuildTest(unittest.TestCase):
    """The main fixture set builds a valid snapshot."""

    def setUp(self) -> None:
        self.result = steward_build.build(_inputs(), generated_at=NOW)
        self.snapshot = self.result.snapshot
        self.sessions = {s["session_id"]: s for s in self.snapshot["sessions"]}

    def test_valid(self) -> None:
        self.assertTrue(self.result.valid, self.result.snapshot_errors)
        errors, _ = steward_snapshot.validate_snapshot(self.snapshot)
        self.assertEqual(errors, [])

    def test_envelope(self) -> None:
        self.assertEqual(self.snapshot["schema"], "lrh.steward.snapshot")
        self.assertEqual(self.snapshot["schema_version"], 1)
        self.assertEqual(self.snapshot["generated_at"], NOW)
        generator = self.snapshot["generator"]
        self.assertEqual(generator["kind"], "lrh-steward")
        self.assertIsNone(generator["run_id"])
        self.assertIsNone(generator["steward_session"])
        self.assertEqual(
            [source["name"] for source in self.snapshot["sources"]],
            [
                "app.list_sessions",
                "lrh.steward.evidence",
                "lrh.steward.scan",
                "triage/inbox.md",
                "judgments",
                "threads.yaml",
            ],
        )
        fetched = {s["name"]: s["fetched_at"] for s in self.snapshot["sources"]}
        self.assertEqual(fetched["app.list_sessions"], "2026-12-12T23:50:00Z")
        self.assertEqual(fetched["threads.yaml"], NOW)

    def test_generator_options(self) -> None:
        result = steward_build.build(
            _inputs(),
            generated_at=NOW,
            run_id="20261213T000000Z-abcd",
            steward_session=_sid(42),
        )
        generator = result.snapshot["generator"]
        self.assertEqual(generator["run_id"], "20261213T000000Z-abcd")
        self.assertEqual(generator["steward_session"], _sid(42))

    def test_every_lifecycle(self) -> None:
        lifecycles = {s["lifecycle"] for s in self.snapshot["sessions"]}
        self.assertEqual(lifecycles, set(steward_snapshot.LIFECYCLES))

    def test_threads_copied_without_match_rules(self) -> None:
        self.assertEqual(
            self.snapshot["threads"][1],
            {"id": "alpha-tools", "title": "Alpha tooling", "parent": "alpha"},
        )
        self.assertNotIn("parent", self.snapshot["threads"][0])

    def test_session_list_facts(self) -> None:
        first = self.sessions[_sid(1)]
        self.assertEqual(first["title"], "Build the CLI parser")
        self.assertEqual(first["app_state"], "needs_input")
        self.assertEqual(first["sidebar_group"], "Alpha work")
        self.assertEqual(first["branch"], "feat/cli-parser")
        self.assertEqual(first["last_activity_at"], "2026-12-12T23:40:00Z")
        self.assertNotIn("folder", first)
        self.assertNotIn("note", self.sessions[_sid(9)])

    def test_work_items_merge_list_first_and_ignore_ad_hoc(self) -> None:
        self.assertEqual(
            self.sessions[_sid(1)]["work_items"], ["WI-EXAMPLE-CLI", "WI-EXAMPLE-EXTRA"]
        )

    def test_repo_from_evidence_when_the_list_has_none(self) -> None:
        self.assertEqual(self.sessions[_sid(2)]["repo"], "example-org/alpha")

    def test_matched_prs_only(self) -> None:
        self.assertEqual(
            self.snapshot["prs"],
            {
                "example-org/alpha#12": {
                    "state": "OPEN",
                    "head_sha": "1" * 40,
                    "checked_at": NOW,
                },
                "example-org/alpha#15": {
                    "state": "MERGED",
                    "head_sha": "2" * 40,
                    "checked_at": NOW,
                },
            },
        )
        self.assertEqual(self.sessions[_sid(1)]["prs"], ["example-org/alpha#12"])
        self.assertNotIn("prs", self.sessions[_sid(2)])

    def test_scan_mapping(self) -> None:
        second = self.sessions[_sid(2)]
        self.assertEqual(
            second["hard_stops"],
            ["open_question: the last turn asks which stream to plan first"],
        )
        self.assertEqual(second["review_flags"], [])
        self.assertEqual(second["last_activity_at"], "2026-12-12T22:00:00.500Z")
        # The list's own last_activity_at wins over the scan's.
        self.assertEqual(
            self.sessions[_sid(6)]["last_activity_at"], "2026-12-11T10:00:00Z"
        )
        self.assertNotIn("hard_stops", self.sessions[_sid(1)])

    def test_inbox_ids_from_open_rows_only(self) -> None:
        self.assertEqual(self.sessions[_sid(1)]["inbox"], ["INBOX-001"])
        self.assertEqual(self.sessions[_sid(2)]["inbox"], ["INBOX-003"])
        self.assertNotIn("inbox", self.sessions[_sid(3)])
        self.assertEqual(
            self.snapshot["inbox_items"],
            [
                {
                    "id": "INBOX-004",
                    "destination": "backlog",
                    "text": "Names no listed session",
                    "where": _sid(99),
                }
            ],
        )

    def test_judgments(self) -> None:
        first = self.sessions[_sid(1)]
        self.assertEqual(first["lifecycle"], "waiting_on_user")
        self.assertEqual(first["triage"], "verified")
        self.assertEqual(first["ask"]["gate"], "merge")
        self.assertEqual(
            self.sessions[_sid(4)]["parked"]["trigger"], "release tag pushed"
        )
        self.assertTrue(self.sessions[_sid(6)]["task_done"])
        self.assertIn("close_log_row", self.sessions[_sid(7)])
        self.assertEqual(self.snapshot["user_actions"][0]["id"], "UA-1")
        self.assertEqual(
            self.snapshot["ready_to_start"][0]["pointer"], "WI-EXAMPLE-EXPORT"
        )

    def test_judgment_without_triage_is_untriaged(self) -> None:
        third = self.sessions[_sid(3)]
        self.assertEqual(third["lifecycle"], "done")
        self.assertEqual(third["triage"], "untriaged")

    def test_unjudged_sessions(self) -> None:
        for number in (8, 9):
            self.assertEqual(self.sessions[_sid(number)]["lifecycle"], "working")
            self.assertEqual(self.sessions[_sid(number)]["triage"], "untriaged")
        self.assertEqual(self.result.unjudged, 2)
        self.assertEqual(
            steward_build.format_summary(self.result), "sessions: 9 (2 unjudged)"
        )

    def test_threads_from_the_resolver(self) -> None:
        threads = {sid: s["thread"] for sid, s in self.sessions.items()}
        self.assertEqual(threads[_sid(1)]["assigned_by"], "work_item")
        self.assertEqual(
            threads[_sid(2)],
            {"id": "alpha-tools", "assigned_by": "workstream", "candidates": []},
        )
        self.assertEqual(threads[_sid(3)]["id"], "alpha")
        self.assertEqual(threads[_sid(7)]["assigned_by"], "pin")
        self.assertEqual(
            threads[_sid(8)],
            {"id": None, "assigned_by": None, "candidates": ["beta", "gamma"]},
        )

    def test_warnings(self) -> None:
        codes = _codes(self.result.warnings)
        self.assertIn("inbox_unplaced", codes)
        self.assertIn("missing_evidence", codes)
        self.assertIn("missing_scan", codes)
        self.assertEqual(self.result.snapshot_warnings, [])

    def test_never_infers_a_judgment_from_facts(self) -> None:
        # Session 3's PR is merged, but without a judgment it stays working.
        judgments = _json("judgments.json")
        del judgments["sessions"][_sid(3)]
        result = steward_build.build(_inputs(judgments=judgments), generated_at=NOW)
        third = next(
            s for s in result.snapshot["sessions"] if s["session_id"] == _sid(3)
        )
        self.assertEqual(third["lifecycle"], "working")
        self.assertEqual(third["triage"], "untriaged")
        self.assertNotIn("done", third)


class OptionalInputsTest(unittest.TestCase):
    def test_session_list_and_threads_only(self) -> None:
        result = steward_build.build(
            _inputs(evidence=None, scan=None, inbox=None, judgments=None),
            generated_at=NOW,
        )
        self.assertTrue(result.valid, result.snapshot_errors)
        snapshot = result.snapshot
        self.assertEqual(snapshot["prs"], {})
        self.assertEqual(snapshot["user_actions"], [])
        self.assertEqual(snapshot["ready_to_start"], [])
        self.assertEqual(
            [s["name"] for s in snapshot["sources"]],
            ["app.list_sessions", "threads.yaml"],
        )
        self.assertNotIn("inbox_items", snapshot)
        self.assertEqual(result.unjudged, 9)
        self.assertEqual(result.warnings, [])
        self.assertTrue(all(s["lifecycle"] == "working" for s in snapshot["sessions"]))

    def test_judgments_without_lists(self) -> None:
        judgments = {"sessions": {}}
        result = steward_build.build(_inputs(judgments=judgments), generated_at=NOW)
        self.assertEqual(result.snapshot["user_actions"], [])
        self.assertEqual(result.snapshot["ready_to_start"], [])


class InputValidationTest(unittest.TestCase):
    def test_invalid_judgments(self) -> None:
        result = steward_build.build(
            _inputs(judgments=_json("judgments_invalid.json")), generated_at=NOW
        )
        self.assertIsNone(result.snapshot)
        self.assertTrue(result.inputs_invalid)
        report = next(r for r in result.input_reports if r.errors)
        self.assertEqual(
            sorted(_codes(report.errors)),
            ["vocabulary", "vocabulary", "wrong_type", "wrong_type"],
        )

    def test_judgment_for_an_unknown_session(self) -> None:
        result = steward_build.build(
            _inputs(judgments=_json("judgments_unknown_session.json")),
            generated_at=NOW,
        )
        self.assertTrue(result.inputs_invalid)
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["unknown_session"])

    def test_judgment_needs_a_lifecycle(self) -> None:
        judgments = {"sessions": {_sid(1): {"triage": "verified"}}}
        result = steward_build.build(_inputs(judgments=judgments), generated_at=NOW)
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["missing_field"])

    def test_evidence_must_be_a_list(self) -> None:
        result = steward_build.build(
            _inputs(evidence={"session_id": _sid(1)}), generated_at=NOW
        )
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["not_a_list"])

    def test_scan_entries_need_session_ids(self) -> None:
        result = steward_build.build(
            _inputs(
                scan=[
                    {"status": "ok"},
                    "text",
                    {"session_id": _sid(2)},
                    {"session_id": _sid(2)},
                ]
            ),
            generated_at=NOW,
        )
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(
            _codes(errors), ["missing_field", "wrong_type", "duplicate_session"]
        )

    def test_null_files_are_invalid_not_omitted(self) -> None:
        for name, code in (
            ("evidence", "not_a_list"),
            ("scan", "not_a_list"),
            ("judgments", "wrong_type"),
        ):
            inputs = _inputs(**{name: None})
            inputs.paths[name] = f"{name}.json"
            result = steward_build.build(inputs, generated_at=NOW)
            self.assertTrue(result.inputs_invalid, name)
            errors = [f for r in result.input_reports for f in r.errors]
            self.assertEqual(_codes(errors), [code], name)

    def test_session_list_needs_fetched_at(self) -> None:
        sessions = _json("sessions.json")
        del sessions["fetched_at"]
        result = steward_build.build(_inputs(sessions=sessions), generated_at=NOW)
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["missing_field"])
        sessions["fetched_at"] = "yesterday"
        result = steward_build.build(_inputs(sessions=sessions), generated_at=NOW)
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["timestamp"])

    def test_session_list_uses_the_facts_rules(self) -> None:
        sessions = _json("sessions.json")
        sessions["sessions"][0]["work_items"] = "WI-EXAMPLE-CLI"
        sessions["sessions"][1]["app_state"] = 3
        result = steward_build.build(_inputs(sessions=sessions), generated_at=NOW)
        errors = [f for r in result.input_reports for f in r.errors]
        self.assertEqual(_codes(errors), ["wrong_type", "wrong_type"])

    def test_invalid_threads(self) -> None:
        threads = {"threads": [{"id": "Bad Id", "title": "x"}]}
        result = steward_build.build(_inputs(threads=threads), generated_at=NOW)
        self.assertTrue(result.inputs_invalid)

    def test_invalid_assembled_snapshot(self) -> None:
        judgments = _json("judgments.json")
        judgments["sessions"][_sid(1)]["ask"]["kind"] = "please"
        result = steward_build.build(_inputs(judgments=judgments), generated_at=NOW)
        self.assertFalse(result.inputs_invalid)
        self.assertFalse(result.valid)
        self.assertEqual(_codes(result.snapshot_errors), ["vocabulary"])

    def test_parked_without_trigger_is_a_snapshot_error(self) -> None:
        judgments = {"sessions": {_sid(4): {"lifecycle": "parked"}}}
        result = steward_build.build(_inputs(judgments=judgments), generated_at=NOW)
        self.assertEqual(_codes(result.snapshot_errors), ["lifecycle_detail"])


class MappingWarningsTest(unittest.TestCase):
    def build(self, **overrides) -> steward_build.BuildResult:
        result = steward_build.build(_inputs(**overrides), generated_at=NOW)
        self.assertTrue(result.valid, result.input_reports or result.snapshot_errors)
        return result

    def test_unlisted_evidence_and_scan_entries(self) -> None:
        evidence = _json("evidence.json") + [{"session_id": _sid(99)}]
        scan = _json("scan.json") + [{"session_id": _sid(98), "status": "ok"}]
        codes = _codes(self.build(evidence=evidence, scan=scan).warnings)
        self.assertEqual(codes.count("unlisted_session"), 2)

    def test_evidence_and_scan_status(self) -> None:
        evidence = _json("evidence.json")
        evidence[1]["folder_status"] = "missing"
        scan = _json("scan.json")
        scan[0]["status"] = "transcript_missing"
        result = self.build(evidence=evidence, scan=scan)
        self.assertIn("evidence_status", _codes(result.warnings))
        self.assertIn("scan_status", _codes(result.warnings))
        second = next(
            s for s in result.snapshot["sessions"] if s["session_id"] == _sid(2)
        )
        # A scan that did not run reports no stops, so none are claimed.
        self.assertNotIn("hard_stops", second)

    def test_unmatched_pr_statuses_add_no_entry(self) -> None:
        for status in ("no_pr", "ambiguous_pr", "refused", "not_checked", "error"):
            evidence = _json("evidence.json")
            evidence[0]["pr"]["status"] = status
            prs = self.build(evidence=evidence, judgments=None).snapshot["prs"]
            self.assertNotIn("example-org/alpha#12", prs, status)

    def test_pr_url_and_incomplete_pr(self) -> None:
        evidence = _json("evidence.json")
        evidence[0]["pr"]["url"] = "https://example.com/not-a-pr"
        evidence[2]["pr"]["head_oid"] = None
        result = self.build(evidence=evidence, judgments=None)
        self.assertIn("pr_url", _codes(result.warnings))
        self.assertIn("pr_incomplete", _codes(result.warnings))
        self.assertEqual(result.snapshot["prs"], {})

    def test_conflicting_pr_observations_drop_the_pr(self) -> None:
        evidence = _json("evidence.json")
        evidence[2]["pr"] = copy.deepcopy(evidence[0]["pr"])
        evidence[2]["pr"]["head_oid"] = "9" * 40
        # A third session at yet another head still gives one warning per PR.
        evidence[1]["pr"] = copy.deepcopy(evidence[0]["pr"])
        evidence[1]["pr"]["head_oid"] = "8" * 40
        result = self.build(evidence=evidence, judgments=None)
        self.assertEqual(_codes(result.warnings).count("pr_conflict"), 1)
        self.assertNotIn("example-org/alpha#12", result.snapshot["prs"])
        sessions = {s["session_id"]: s for s in result.snapshot["sessions"]}
        self.assertNotIn("prs", sessions[_sid(1)])
        self.assertNotIn("prs", sessions[_sid(3)])
        self.assertNotIn("prs", sessions[_sid(2)])

    def test_conflicting_pr_under_a_lock_fails_the_snapshot(self) -> None:
        # The fixture judgments lock session 1's merge ask to alpha#12.
        evidence = _json("evidence.json")
        evidence[2]["pr"] = copy.deepcopy(evidence[0]["pr"])
        evidence[2]["pr"]["head_oid"] = "9" * 40
        result = steward_build.build(_inputs(evidence=evidence), generated_at=NOW)
        self.assertFalse(result.inputs_invalid)
        self.assertEqual(_codes(result.snapshot_errors), ["unknown_lock_pr"])
        self.assertIn("pr_conflict", _codes(result.warnings))

    def test_matching_pr_observations_are_shared(self) -> None:
        evidence = _json("evidence.json")
        evidence[2]["pr"] = copy.deepcopy(evidence[0]["pr"])
        result = self.build(evidence=evidence, judgments=None)
        self.assertNotIn("pr_conflict", _codes(result.warnings))
        sessions = {s["session_id"]: s for s in result.snapshot["sessions"]}
        self.assertEqual(sessions[_sid(3)]["prs"], ["example-org/alpha#12"])

    def test_duplicate_listed_work_items_are_merged(self) -> None:
        sessions = _json("sessions.json")
        sessions["sessions"][0]["work_items"] = ["WI-EXAMPLE-CLI", "WI-EXAMPLE-CLI"]
        result = self.build(sessions=sessions, evidence=None, judgments=None)
        first = result.snapshot["sessions"][0]
        self.assertEqual(first["work_items"], ["WI-EXAMPLE-CLI"])

    def test_stale_pin_from_the_resolver(self) -> None:
        threads = yaml.safe_load((FIXTURES / "threads.yaml").read_text("utf-8"))
        threads["pins"][_sid(77)] = "beta"
        self.assertIn("stale_pin", _codes(self.build(threads=threads).warnings))

    def test_evidence_work_items_change_the_thread(self) -> None:
        # Session 2 has no work items of its own; its PR's records name the CLI WI.
        evidence = _json("evidence.json")
        evidence[1]["pr"] = copy.deepcopy(evidence[0]["pr"])
        evidence[1]["records"] = copy.deepcopy(evidence[0]["records"])
        sessions = {
            s["session_id"]: s
            for s in self.build(evidence=evidence).snapshot["sessions"]
        }
        self.assertEqual(sessions[_sid(2)]["thread"]["id"], "alpha-tools-cli")


class ScanPrsTest(unittest.TestCase):
    """PRs a session acted on, known only from the transcript scan."""

    KEY = "example-org/alpha#40"

    def acted(self, number: int = 40, state: object = "MERGED") -> dict:
        return {
            "repository": "example-org/alpha",
            "number": number,
            "url": f"https://github.com/example-org/alpha/pull/{number}",
            "state": state,
        }

    def build(self, acted: dict[int, list], **overrides) -> steward_build.BuildResult:
        """Build with ``acted`` as ``prs_acted_on`` for sessions 2, 6 or 9."""
        scan = _json("scan.json")
        for entry in scan:
            number = int(entry["session_id"][-12:])
            if number in acted:
                entry["prs_acted_on"] = acted[number]
        return steward_build.build(_inputs(scan=scan, **overrides), generated_at=NOW)

    def prs_of(self, result: steward_build.BuildResult, number: int) -> object:
        sessions = {s["session_id"]: s for s in result.snapshot["sessions"]}
        return sessions[_sid(number)].get("prs")

    def test_scan_pr_has_no_head(self) -> None:
        result = self.build({2: [self.acted(), self.acted()], 6: [self.acted()]})
        self.assertTrue(result.valid, result.snapshot_errors)
        self.assertEqual(
            result.snapshot["prs"][self.KEY],
            {"state": "MERGED", "head_sha": None, "checked_at": NOW},
        )
        self.assertEqual(self.prs_of(result, 2), [self.KEY])
        self.assertIn(self.KEY, self.prs_of(result, 6))

    def test_unknown_states_are_skipped_with_a_warning(self) -> None:
        for state in (None, "NOT_FOUND", "", 3):
            with self.subTest(state=state):
                result = self.build({2: [self.acted(state=state)]})
                self.assertTrue(result.valid, result.snapshot_errors)
                self.assertEqual(_codes(result.warnings).count("scan_pr_no_state"), 1)
                self.assertNotIn(self.KEY, result.snapshot["prs"])
                self.assertIsNone(self.prs_of(result, 2))

    def test_evidence_wins_over_the_scan(self) -> None:
        result = self.build({2: [self.acted(12, "CLOSED")]})
        pr = result.snapshot["prs"]["example-org/alpha#12"]
        self.assertEqual((pr["state"], pr["head_sha"]), ("OPEN", "1" * 40))
        self.assertEqual(self.prs_of(result, 2), ["example-org/alpha#12"])
        self.assertNotIn("pr_conflict", _codes(result.warnings))

    def test_names_match_whatever_their_case(self) -> None:
        def typed(number: int, state: str) -> dict:
            pr = self.acted(number, state)
            pr["url"] = pr["url"].replace("example-org/alpha", "Example-Org/Alpha")
            return pr

        result = self.build({2: [typed(12, "CLOSED"), typed(40, "MERGED")]})
        self.assertEqual(
            result.snapshot["prs"]["example-org/alpha#12"]["state"], "OPEN"
        )
        self.assertNotIn("Example-Org/Alpha#12", result.snapshot["prs"])
        self.assertEqual(
            self.prs_of(result, 2), ["example-org/alpha#12", "Example-Org/Alpha#40"]
        )
        # The first spelling is kept, and differing states still conflict.
        same = self.build({2: [typed(40, "MERGED")], 9: [self.acted()]})
        self.assertIn("Example-Org/Alpha#40", self.prs_of(same, 9))
        self.assertNotIn(self.KEY, same.snapshot["prs"])
        differ = self.build({2: [typed(40, "OPEN")], 9: [self.acted()]})
        self.assertEqual(_codes(differ.warnings).count("pr_conflict"), 1)
        self.assertFalse([k for k in differ.snapshot["prs"] if k.endswith("#40")])

    def test_differing_scan_states_drop_the_pr(self) -> None:
        result = self.build(
            {2: [self.acted(state="OPEN")], 9: [self.acted()]}, judgments=None
        )
        self.assertEqual(_codes(result.warnings).count("pr_conflict"), 1)
        self.assertNotIn(self.KEY, result.snapshot["prs"])
        self.assertIsNone(self.prs_of(result, 2))
        self.assertIsNone(self.prs_of(result, 9))

    def test_scan_does_not_restore_conflicting_evidence(self) -> None:
        evidence = _json("evidence.json")
        evidence[2]["pr"] = copy.deepcopy(evidence[0]["pr"])
        evidence[2]["pr"]["head_oid"] = "9" * 40
        result = self.build({2: [self.acted(12)]}, evidence=evidence, judgments=None)
        self.assertNotIn("example-org/alpha#12", result.snapshot["prs"])
        self.assertIsNone(self.prs_of(result, 2))

    def test_unnamed_and_malformed_entries(self) -> None:
        unnamed = {"repository": None, "number": 4, "note": "unresolved"}
        wrong = {"url": "https://example.com/pull/1", "state": "OPEN"}
        result = self.build({2: [unnamed, "text", wrong]})
        self.assertTrue(result.valid, result.snapshot_errors)
        self.assertEqual(_codes(result.warnings).count("pr_url"), 1)
        self.assertIsNone(self.prs_of(result, 2))
        self.assertTrue(self.build({2: None}).valid)

    def test_failed_scan_adds_no_prs(self) -> None:
        scan = _json("scan.json")
        scan[0].update(status="error", prs_acted_on=[self.acted()])
        result = steward_build.build(_inputs(scan=scan), generated_at=NOW)
        self.assertNotIn(self.KEY, result.snapshot["prs"])

    def test_a_lock_on_a_scan_pr_fails_the_snapshot(self) -> None:
        judgments = _json("judgments.json")
        lock = judgments["sessions"][_sid(1)]["ask"]["locks"][0]
        lock["pr"] = self.KEY
        result = self.build({2: [self.acted()]}, judgments=judgments)
        self.assertEqual(_codes(result.snapshot_errors), ["lock_pr_no_head"])


class HelpersTest(unittest.TestCase):
    def test_pr_key(self) -> None:
        self.assertEqual(steward_build.pr_key("https://github.com/o/r/pull/7"), "o/r#7")
        self.assertEqual(
            steward_build.pr_key("https://github.com/o/r.x/pull/7/files"), "o/r.x#7"
        )
        self.assertIsNone(steward_build.pr_key("https://github.com/o/r/issues/7"))
        self.assertIsNone(steward_build.pr_key(None))

    def test_record_work_items(self) -> None:
        entry = {
            "records": {
                "items": [
                    {"path": "project/executions/WI-A/x.md"},
                    {"path": "project/executions/AD_HOC/WI-B.md"},
                    {"path": "project/executions/wi-lower/x.md"},
                    {"path": "project/executions/WI-A/y.md"},
                    {"nope": 1},
                ]
            }
        }
        self.assertEqual(steward_build.record_work_items(entry), ["WI-A"])
        self.assertEqual(steward_build.record_work_items({}), [])
        self.assertEqual(steward_build.record_work_items({"records": {"items": 5}}), [])

    def test_inbox_header_prefixes_any_case(self) -> None:
        text = (
            "| id | STATUS | Item and evidence | source of it |\n"
            "|---|---|---|---|\n"
            f"| INBOX-9 | open | x | {_sid(1)} |\n"
        )
        placed, unplaced, warnings = steward_build.inbox_rows(text, [_sid(1)])
        self.assertEqual(placed, {_sid(1): ["INBOX-9"]})
        self.assertEqual(unplaced, [])
        self.assertEqual(warnings, [])

    def test_inbox_without_status_or_id(self) -> None:
        no_status = (
            f"| ID | Item | Source |\n|---|---|---|\n| INBOX-1 | x | {_sid(1)} |\n"
        )
        placed, unplaced, warnings = steward_build.inbox_rows(no_status, [_sid(1)])
        self.assertEqual(placed, {})
        self.assertEqual(unplaced, [])
        self.assertEqual(_codes(warnings), ["inbox_no_status"])
        no_id = f"| ID | Status | Source |\n|---|---|---|\n|  | open | {_sid(1)} |\n"
        placed, unplaced, warnings = steward_build.inbox_rows(no_id, [_sid(1)])
        self.assertEqual(placed, {})
        self.assertEqual(unplaced, [])
        self.assertEqual(_codes(warnings), ["inbox_no_id"])

    def test_unplaced_inbox_rows_become_items(self) -> None:
        text = (
            "| ID | Status | Destination | Item and evidence | Source | Where |\n"
            "|---|---|---|---|---|---|\n"
            f"| INBOX-1 | open | backlog | one | {_sid(99)} | a note |\n"
            f"| INBOX-2 | open | | two | {_sid(99)} | |\n"
            "| INBOX-3 | open |\n"
            f"| INBOX-4 | closed | backlog | four | {_sid(99)} | |\n"
        )
        placed, unplaced, warnings = steward_build.inbox_rows(text, [_sid(1)])
        self.assertEqual(placed, {})
        self.assertEqual(
            unplaced,
            [
                {
                    "id": "INBOX-1",
                    "destination": "backlog",
                    "text": "one",
                    "where": "a note",
                },
                {"id": "INBOX-2", "text": "two", "where": _sid(99)},
                {"id": "INBOX-3"},
            ],
        )
        self.assertEqual(_codes(warnings), ["inbox_unplaced"] * 3)

    def test_scan_strings(self) -> None:
        self.assertEqual(
            steward_build._scan_strings(
                [{"code": "interrupt", "detail": ""}, {"code": "a", "detail": "b"}, 3]
            ),
            ["interrupt", "a: b"],
        )

    def test_inbox_without_a_table(self) -> None:
        placed, unplaced, warnings = steward_build.inbox_rows(
            "# Inbox\n\nnothing\n", [_sid(1)]
        )
        self.assertEqual(placed, {})
        self.assertEqual(unplaced, [])
        self.assertEqual(_codes(warnings), ["inbox_no_table"])

    def test_snapshot_file_name_is_utc(self) -> None:
        self.assertEqual(
            steward_build.snapshot_file_name("2026-12-13T05:00:00.75+05:00"),
            "20261213T000000Z.json",
        )

    def test_to_json_is_strict(self) -> None:
        with self.assertRaises(steward_build.BuildError):
            steward_build.to_json({"x": float("nan")})
        self.assertTrue(steward_build.to_json({"x": 1}).endswith("}\n"))


class WriteStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        steward_workflow.init_store(
            self.root, now=datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)
        )
        self.snapshots = steward_workflow.store_path(self.root) / "snapshots"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def data(self, generated_at: str) -> bytes:
        return json.dumps({"generated_at": generated_at}).encode("utf-8")

    def write(self, generated_at: str) -> steward_build.StoreWrite:
        return steward_build.write_store(
            self.root, self.data(generated_at), generated_at=generated_at
        )

    def test_publish_and_latest(self) -> None:
        written = self.write(NOW)
        self.assertEqual(written.snapshot_path.name, "20261213T000000Z.json")
        self.assertTrue(written.latest_replaced)
        latest = self.snapshots / "latest.json"
        self.assertEqual(latest.read_bytes(), self.data(NOW))
        self.assertNotEqual(
            os.stat(latest).st_ino, os.stat(written.snapshot_path).st_ino
        )
        leftovers = [p.name for p in self.snapshots.iterdir() if p.name.startswith(".")]
        self.assertEqual(leftovers, [])

    def test_existing_timestamp_is_refused_and_nothing_changes(self) -> None:
        self.write(NOW)
        before = {p.name: p.read_bytes() for p in self.snapshots.iterdir()}
        with self.assertRaises(steward_build.BuildError):
            steward_build.write_store(
                self.root, b"{}", generated_at="2026-12-13T00:00:00.400Z"
            )
        after = {p.name: p.read_bytes() for p in self.snapshots.iterdir()}
        self.assertEqual(before, after)

    def test_newer_wins_with_mixed_offsets(self) -> None:
        # As strings "2026-12-13T05:00:00+05:00" sorts after "...T01:00:00Z",
        # but it is the earlier instant (00:00Z).
        self.write("2026-12-13T01:00:00Z")
        written = self.write("2026-12-13T05:00:00+05:00")
        self.assertFalse(written.latest_replaced)
        self.assertEqual(_codes(written.warnings), ["latest_newer"])
        self.assertTrue(written.snapshot_path.exists())
        latest = json.loads((self.snapshots / "latest.json").read_text("utf-8"))
        self.assertEqual(latest["generated_at"], "2026-12-13T01:00:00Z")

    def test_newer_wins_with_fractional_seconds(self) -> None:
        # As strings "...T00:00:01Z" sorts after "...T00:00:01.5Z", but it is
        # the earlier instant.
        latest = self.snapshots / "latest.json"
        latest.write_bytes(self.data("2026-12-13T00:00:01.5Z"))
        written = self.write("2026-12-13T00:00:01Z")
        self.assertFalse(written.latest_replaced)
        self.assertEqual(_codes(written.warnings), ["latest_newer"])
        self.assertEqual(latest.read_bytes(), self.data("2026-12-13T00:00:01.5Z"))
        later = self.write("2026-12-13T00:00:03Z")
        self.assertTrue(later.latest_replaced)

    def test_equal_instant_replaces(self) -> None:
        self.write("2026-12-13T00:00:00Z")
        (self.snapshots / "20261213T000000Z.json").unlink()
        written = self.write("2026-12-13T05:00:00+05:00")
        self.assertTrue(written.latest_replaced)

    def test_unreadable_latest_is_replaced(self) -> None:
        (self.snapshots / "latest.json").write_text("not json", encoding="utf-8")
        written = self.write(NOW)
        self.assertTrue(written.latest_replaced)
        self.assertEqual(_codes(written.warnings), ["latest_unreadable"])

    def test_missing_store_or_snapshots(self) -> None:
        with self.assertRaises(steward_build.BuildError):
            steward_build.write_store(self.root / "nowhere", b"{}", generated_at=NOW)
        self.snapshots.rmdir()
        with self.assertRaises(steward_build.BuildError):
            self.write(NOW)

    def test_failed_latest_write_removes_the_published_file(self) -> None:
        self.write("2026-12-12T00:00:00Z")
        before = (self.snapshots / "latest.json").read_bytes()
        with mock.patch.object(
            steward_build, "write_out", side_effect=steward_build.BuildError("boom")
        ):
            with self.assertRaises(steward_build.BuildError):
                self.write(NOW)
        self.assertFalse((self.snapshots / "20261213T000000Z.json").exists())
        self.assertEqual((self.snapshots / "latest.json").read_bytes(), before)

    def test_refuses_to_overwrite_an_input(self) -> None:
        self.write("2026-12-12T00:00:00Z")
        with self.assertRaises(steward_build.BuildError):
            steward_build.write_store(
                self.root,
                self.data(NOW),
                generated_at=NOW,
                inputs=[self.snapshots / "latest.json"],
            )
        self.assertFalse((self.snapshots / "20261213T000000Z.json").exists())


class WriteOutTest(unittest.TestCase):
    def test_replaces_atomically_with_umask_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "snap.json"
            out.write_text("old", encoding="utf-8")
            steward_build.write_out(out, b"new")
            self.assertEqual(out.read_bytes(), b"new")
            mask = os.umask(0)
            os.umask(mask)
            self.assertEqual(out.stat().st_mode & 0o777, 0o666 & ~mask)
            self.assertEqual(
                sorted(p.name for p in pathlib.Path(tmp).iterdir()), ["snap.json"]
            )

    def test_unwritable_folder(self) -> None:
        with self.assertRaises(steward_build.BuildError):
            steward_build.write_out(pathlib.Path("/nonexistent-dir/x.json"), b"x")


if __name__ == "__main__":
    unittest.main()

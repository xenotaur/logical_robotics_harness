import json
import os
import tempfile
import unittest
from pathlib import Path

from lrh import prompt_workflow_sessions
from lrh.conversations import archive_ingestion, codex_archive

WHEN = "2026-12-22T01:02:03+00:00"


def _fields(**overrides):
    fields = {
        "source_adapter": "adapter",
        "operation": "import",
        "status": "imported",
        "attempt_key": "key-1",
        "imported_at": WHEN,
        "started_at": WHEN,
        "updated_at": WHEN,
    }
    fields.update(overrides)
    return fields


def _legacy_codex_record(**overrides):
    """The shape codex_archive wrote before the contract landed."""

    record = {
        "kind": "lrh_codex_export_attempt",
        "schema_version": 1,
        "source_tool": "codex",
        "source_adapter": "codex_app_server",
        "operation": "export",
        "status": "succeeded",
        "started_at": WHEN,
        "updated_at": WHEN,
        "thread_id": "thread-legacy",
        "ephemeral": False,
    }
    record.update(overrides)
    return record


class TestArchiveIngestion(unittest.TestCase):
    def test_build_record_fills_contract_fields(self) -> None:
        for kind, source_tool in (
            ("lrh_codex_export_attempt", "codex"),
            ("lrh_jules_export_attempt", "jules"),
        ):
            with self.subTest(kind=kind):
                record = archive_ingestion.build_record(kind, _fields())
                self.assertEqual(record["schema_version"], 2)
                self.assertEqual(record["source_tool"], source_tool)
                self.assertEqual(record["privacy"], "private")
                self.assertEqual(record["authority"], "non_authoritative_context")

    def test_kind_fixes_source_tool(self) -> None:
        record = archive_ingestion.build_record("lrh_jules_export_attempt", _fields())
        record["source_tool"] = "codex"
        with self.assertRaises(archive_ingestion.ArchiveIngestionRecordError):
            archive_ingestion.validate_record(record)

    def test_invalid_records_are_rejected(self) -> None:
        good = archive_ingestion.build_record("lrh_jules_export_attempt", _fields())
        cases = {
            "kind": "lrh_other_attempt",
            "schema_version": True,
            "source_adapter": " ",
            "operation": "export",
            "status": "succeeded",
            "attempt_key": "",
            "imported_at": None,
            "started_at": "2026-12-22T01:02:03",
            "updated_at": "yesterday",
            "privacy": "public",
            "authority": "authoritative",
        }
        for name, value in cases.items():
            with self.subTest(field=name):
                with self.assertRaises(archive_ingestion.ArchiveIngestionRecordError):
                    archive_ingestion.validate_record({**good, name: value})

    def test_export_must_not_carry_imported_at(self) -> None:
        with self.assertRaises(archive_ingestion.ArchiveIngestionRecordError):
            archive_ingestion.build_record(
                "lrh_codex_export_attempt",
                _fields(operation="export", status="succeeded"),
            )

    def test_legacy_codex_records_stay_valid_and_readable(self) -> None:
        archive_ingestion.validate_record(_legacy_codex_record())
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            attempt = root / "codex" / "exports" / "one" / "attempt.json"
            attempt.parent.mkdir(parents=True)
            attempt.write_text(json.dumps(_legacy_codex_record()), encoding="utf-8")
            self.assertEqual(
                prompt_workflow_sessions._archived_codex_thread_ids(root),
                {"thread-legacy"},
            )

    def test_codex_import_without_thread_id_keys_on_directory_name(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "partial-export"
            source.mkdir()
            (source / "export.md").write_text("x", encoding="utf-8")

            (result,) = codex_archive.import_codex_export_directories(
                source, archive_root=root / "archive"
            )

            record = json.loads(
                (result.destination / "attempt.json").read_text(encoding="utf-8")
            )
            archive_ingestion.validate_record(record)
            self.assertEqual(record["status"], "partial")
            self.assertEqual(record["attempt_key"], "partial-export")
            self.assertEqual(record["schema_version"], 2)

    def test_codex_import_of_current_directory_has_an_attempt_key(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "partial-here"
            source.mkdir()
            (source / "export.md").write_text("x", encoding="utf-8")
            previous = os.getcwd()
            os.chdir(source)
            self.addCleanup(os.chdir, previous)

            (result,) = codex_archive.import_codex_export_directories(
                Path("."), archive_root=root / "archive"
            )

            record = json.loads(
                (result.destination / "attempt.json").read_text(encoding="utf-8")
            )
            self.assertEqual(record["attempt_key"], "partial-here")

    def test_blank_thread_id_is_rejected_before_anything_is_reserved(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            archive = Path(temp_dir) / "archive"
            with self.assertRaises(codex_archive.CodexArchiveError):
                codex_archive.archive_codex_thread(thread_id="  ", archive_root=archive)
            self.assertFalse(archive.exists())

    def test_legacy_jules_record_stays_valid(self) -> None:
        archive_ingestion.validate_record(
            _legacy_codex_record(
                kind="lrh_jules_export_attempt",
                source_tool="jules",
                operation="import",
                status="imported",
            )
        )


if __name__ == "__main__":
    unittest.main()

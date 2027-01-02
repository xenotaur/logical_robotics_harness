import errno
import hashlib
import io
import json
import lzma
import os
import stat
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from lrh.conversations import archive_ingestion, jules_archive

try:
    from compression import zstd  # Python 3.14+
except ImportError:
    zstd = None

IMPORTED_AT = datetime(2026, 12, 21, 1, 2, 3, tzinfo=timezone.utc)
SESSION_ID = "10140245509498926565"


def _write_zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(zipfile.ZipInfo("src/"), b"")
        for name, data in members.items():
            archive.writestr(name, data)
    return path


class TestJulesArchive(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.archive = self.root / "archive"
        self.zip_path = _write_zip(
            self.root / f"jules_session_{SESSION_ID}.zip",
            {"src/a.py": b"print('a')\n", ".jules/bolt.md": b"note\n"},
        )

    def _import(self, source: Path | None = None, **kwargs):
        return jules_archive.import_jules_exports(
            source or self.zip_path,
            archive_root=self.archive,
            imported_at=IMPORTED_AT,
            **kwargs,
        )

    def test_resolve_root_appends_jules_subdir(self) -> None:
        with patch.dict(os.environ, {"LRH_SESSION_ARCHIVE_ROOT": "/tmp/lrh-archive"}):
            self.assertEqual(
                jules_archive.resolve_jules_archive_root(),
                Path("/tmp/lrh-archive/jules"),
            )

    def test_import_writes_zip_and_attempt_metadata(self) -> None:
        (result,) = self._import()

        dest = self.archive / "jules" / "imports" / SESSION_ID
        self.assertEqual(result.status, "imported")
        self.assertEqual(result.destination, dest)
        copied = dest / self.zip_path.name
        self.assertEqual(copied.read_bytes(), self.zip_path.read_bytes())
        attempt = json.loads((dest / "attempt.json").read_text())
        self.assertEqual(attempt["kind"], "lrh_jules_export_attempt")
        archive_ingestion.validate_record(attempt)
        self.assertEqual(attempt["attempt_key"], SESSION_ID)
        self.assertEqual(attempt["source_tool"], "jules")
        self.assertEqual(attempt["session_id"], SESSION_ID)
        self.assertEqual(
            attempt["zip_sha256"], hashlib.sha256(copied.read_bytes()).hexdigest()
        )
        self.assertEqual(
            sorted(m["name"] for m in attempt["members"]),
            [".jules/bolt.md", "src/a.py"],
        )
        self.assertEqual(stat.S_IMODE((dest / "attempt.json").stat().st_mode), 0o600)
        # Members are never extracted into the archive.
        self.assertEqual(
            sorted(p.name for p in dest.iterdir()),
            ["attempt.json", self.zip_path.name],
        )

    def test_reimport_same_zip_is_skipped(self) -> None:
        self._import()
        attempt_path = self.archive / "jules" / "imports" / SESSION_ID / "attempt.json"
        before = attempt_path.read_text()

        (result,) = self._import()

        self.assertEqual(result.status, "skipped_existing")
        self.assertEqual(attempt_path.read_text(), before)

    def test_changed_zip_conflicts_unless_forced(self) -> None:
        self._import()
        _write_zip(self.zip_path, {"src/a.py": b"changed\n"})

        (conflict,) = self._import()
        self.assertEqual(conflict.status, "conflict")
        dest = self.archive / "jules" / "imports" / SESSION_ID
        old = json.loads((dest / "attempt.json").read_text())
        self.assertEqual(len(old["members"]), 2)

        (updated,) = self._import(force=True)
        self.assertEqual(updated.status, "updated")
        new = json.loads((dest / "attempt.json").read_text())
        self.assertEqual([m["name"] for m in new["members"]], ["src/a.py"])

    def test_dry_run_writes_nothing(self) -> None:
        (result,) = self._import(dry_run=True)
        self.assertEqual(result.status, "imported")
        self.assertIsNone(result.destination)
        self.assertFalse(self.archive.exists())

    def test_directory_source_imports_only_matching_zips(self) -> None:
        source = self.root / "staging"
        source.mkdir()
        _write_zip(source / "jules_session_1.zip", {"a.txt": b"1"})
        _write_zip(source / "jules_session_2.zip", {"b.txt": b"2"})
        _write_zip(source / "session-export-x.zip", {"c.txt": b"3"})
        (source / "notes.txt").write_text("ignore")

        results = self._import(source)

        self.assertEqual([r.status for r in results], ["imported", "imported"])
        imports = self.archive / "jules" / "imports"
        self.assertEqual(sorted(p.name for p in imports.iterdir()), ["1", "2"])

    def test_invalid_inputs_are_reported_not_archived(self) -> None:
        bad_name = _write_zip(self.root / "other.zip", {"a": b"x"})
        not_zip = self.root / "jules_session_7.zip"
        not_zip.write_bytes(b"not a zip")
        traversal = _write_zip(self.root / "jules_session_8.zip", {"../evil": b"x"})
        empty = self.root / "jules_session_9.zip"
        with zipfile.ZipFile(empty, "w") as archive:
            archive.writestr(zipfile.ZipInfo("dir/"), b"")

        for source in (bad_name, not_zip, traversal, empty):
            with self.subTest(source=source.name):
                (result,) = self._import(source)
                self.assertEqual(result.status, "invalid")
        self.assertFalse(self.archive.exists())

    def test_unsupported_compression_is_invalid_not_a_crash(self) -> None:
        source = self.root / "jules_session_11.zip"
        _write_zip(source, {"a.txt": b"x"})
        data = bytearray(source.read_bytes())
        # Patch both the local and central header compression method to 99.
        for marker in (b"PK\x03\x04", b"PK\x01\x02"):
            offset = data.index(marker, data.index(b"a.txt") - 60)
            field = 8 if marker == b"PK\x03\x04" else 10
            data[offset + field : offset + field + 2] = (99).to_bytes(2, "little")
        source.write_bytes(bytes(data))

        (result,) = self._import(source)

        self.assertEqual(result.status, "invalid")

    def test_incomplete_destination_is_repaired(self) -> None:
        dest = self.archive / "jules" / "imports" / SESSION_ID
        dest.mkdir(parents=True)
        (dest / self.zip_path.name).write_bytes(b"partial")

        (result,) = self._import()

        self.assertEqual(result.status, "imported")
        self.assertIn("repaired incomplete destination", result.details)
        self.assertTrue((dest / "attempt.json").exists())
        self.assertEqual(
            (dest / self.zip_path.name).read_bytes(), self.zip_path.read_bytes()
        )

    def test_missing_or_corrupt_archived_zip_is_repaired(self) -> None:
        self._import()
        archived = self.archive / "jules" / "imports" / SESSION_ID / self.zip_path.name
        for damage in (lambda: archived.write_bytes(b"corrupt"), archived.unlink):
            damage()
            (result,) = self._import()
            self.assertEqual(result.status, "imported")
            self.assertIn("repaired incomplete destination", result.details)
            self.assertEqual(archived.read_bytes(), self.zip_path.read_bytes())
        (again,) = self._import()
        self.assertEqual(again.status, "skipped_existing")

    def test_intact_different_zip_without_attempt_is_not_overwritten(self) -> None:
        self._import()
        dest = self.archive / "jules" / "imports" / SESSION_ID
        (dest / "attempt.json").unlink()
        original = (dest / self.zip_path.name).read_bytes()
        _write_zip(self.zip_path, {"src/a.py": b"changed\n"})

        (result,) = self._import()
        self.assertEqual(result.status, "conflict")
        self.assertEqual((dest / self.zip_path.name).read_bytes(), original)

        (forced,) = self._import(force=True)
        self.assertEqual(forced.status, "updated")
        self.assertEqual(
            (dest / self.zip_path.name).read_bytes(), self.zip_path.read_bytes()
        )

    def test_dry_run_classifies_existing_sessions(self) -> None:
        self._import()
        (same,) = self._import(dry_run=True)
        self.assertEqual(same.status, "skipped_existing")
        _write_zip(self.zip_path, {"src/a.py": b"changed\n"})
        (changed,) = self._import(dry_run=True)
        self.assertEqual(changed.status, "conflict")

    def test_io_failure_is_reported_per_file(self) -> None:
        with patch.object(
            jules_archive.shutil, "copy2", side_effect=OSError("disk full")
        ):
            (result,) = self._import()
        self.assertEqual(result.status, "error")
        self.assertIn("disk full", result.details[0])
        imports = self.archive / "jules" / "imports"
        self.assertEqual(list(imports.iterdir()), [])

    def test_source_read_error_does_not_stop_a_directory_import(self) -> None:
        source = self.root / "incoming"
        source.mkdir()
        bad = _write_zip(source / "jules_session_1.zip", {"a.py": b"a\n"})
        _write_zip(source / "jules_session_2.zip", {"b.py": b"b\n"})
        real_sha256_file = jules_archive._sha256_file

        def failing_sha256_file(path: Path) -> str:
            if path == bad:
                raise OSError("read failed")
            return real_sha256_file(path)

        with patch.object(jules_archive, "_sha256_file", failing_sha256_file):
            first, second = self._import(source)

        self.assertEqual(first.status, "invalid")
        self.assertIn("read failed", first.details[0])
        self.assertEqual(second.status, "imported")

    def test_undecodable_zip_does_not_stop_a_directory_import(self) -> None:
        errors = (
            lzma.LZMAError("bad stream"),
            UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad name"),
        )
        for error in errors:
            with self.subTest(error=type(error).__name__):
                source = self.root / type(error).__name__
                source.mkdir()
                _write_zip(source / "jules_session_1.zip", {"a.py": b"a\n"})
                _write_zip(source / "jules_session_2.zip", {"b.py": b"b\n"})

                with patch.object(
                    zipfile.ZipFile, "testzip", side_effect=[error, None]
                ):
                    first, second = self._import(source, dry_run=True)

                self.assertEqual(first.status, "invalid")
                self.assertEqual(second.status, "imported")

    @unittest.skipIf(os.geteuid() == 0, "root ignores directory permissions")
    def test_unreadable_symlink_does_not_stop_a_directory_import(self) -> None:
        source = self.root / "incoming"
        locked = self.root / "locked"
        source.mkdir()
        locked.mkdir()
        target = _write_zip(locked / "jules_session_1.zip", {"a.py": b"a\n"})
        (source / target.name).symlink_to(target)
        _write_zip(source / "jules_session_2.zip", {"b.py": b"b\n"})
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o700)

        first, second = self._import(source)

        self.assertEqual(first.status, "invalid")
        self.assertEqual(second.status, "imported")

    @unittest.skipIf(os.geteuid() == 0, "root ignores file permissions")
    def test_unreadable_entry_is_not_overwritten_without_force(self) -> None:
        self._import()
        dest = self.archive / "jules" / "imports" / SESSION_ID
        archived = dest / self.zip_path.name
        original = archived.read_bytes()
        archived.chmod(0)
        (dest / "attempt.json").chmod(0)
        _write_zip(self.zip_path, {"src/a.py": b"print('b')\n"})

        (preview,) = self._import(dry_run=True)
        (result,) = self._import()

        self.assertEqual(preview.status, "conflict")
        self.assertEqual(result.status, "conflict")
        archived.chmod(0o600)
        self.assertEqual(archived.read_bytes(), original)
        archived.chmod(0)

        (forced,) = self._import(force=True)

        self.assertEqual(forced.status, "updated")
        self.assertEqual(archived.read_bytes(), self.zip_path.read_bytes())

    def test_source_stat_error_is_reported_not_dropped(self) -> None:
        source = self.root / "incoming"
        source.mkdir()
        bad = _write_zip(source / "jules_session_1.zip", {"a.py": b"a\n"})
        _write_zip(source / "jules_session_2.zip", {"b.py": b"b\n"})
        real_stat = Path.stat

        def failing_stat(path: Path, **kwargs):
            if path == bad:
                raise OSError(errno.EIO, "I/O error")
            return real_stat(path, **kwargs)

        with patch.object(Path, "stat", failing_stat):
            results = self._import(source)

        self.assertEqual([r.status for r in results], ["invalid", "imported"])

    @unittest.skipIf(zstd is None, "compression.zstd needs Python 3.14")
    def test_corrupt_zstd_member_does_not_stop_a_directory_import(self) -> None:
        source = self.root / "incoming"
        source.mkdir()
        _write_zip(source / "jules_session_1.zip", {"a.py": b"a\n"})
        _write_zip(source / "jules_session_2.zip", {"b.py": b"b\n"})

        with patch.object(
            zipfile.ZipFile, "testzip", side_effect=[zstd.ZstdError("bad"), None]
        ):
            results = self._import(source, dry_run=True)

        self.assertEqual([r.status for r in results], ["invalid", "imported"])

    def test_cli_marks_only_dry_run_results_as_dry_run(self) -> None:
        broken = self.root / "jules_session_1.zip"
        broken.write_bytes(b"not a zip")
        lines = {}
        for name, argv in (
            ("broken", [str(broken)]),
            ("dry_run", [str(self.zip_path), "--dry-run"]),
        ):
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                jules_archive.run_import_jules_exports_cli(
                    argv + ["--archive-root", str(self.archive)], prog="lrh"
                )
            lines[name] = stdout.getvalue().splitlines()[0]

        self.assertIn("-> (not archived)", lines["broken"])
        self.assertIn("-> (dry-run)", lines["dry_run"])

    def test_conflict_exits_nonzero(self) -> None:
        self._import()
        _write_zip(self.zip_path, {"src/a.py": b"changed\n"})
        with redirect_stdout(io.StringIO()):
            code = jules_archive.run_import_jules_exports_cli(
                [str(self.zip_path), "--archive-root", str(self.archive)], prog="p"
            )
        self.assertEqual(code, 1)

    def test_missing_source_raises(self) -> None:
        with self.assertRaises(jules_archive.JulesArchiveError):
            self._import(self.root / "missing.zip")

    def test_archive_root_inside_worktree_is_rejected(self) -> None:
        repo = self.root / "repo"
        (repo / ".git").mkdir(parents=True)
        cwd = os.getcwd()
        os.chdir(repo)
        self.addCleanup(os.chdir, cwd)
        with self.assertRaises(jules_archive.JulesArchiveError):
            jules_archive.resolve_jules_archive_root(repo / "archive")

    def test_cli_reports_status_and_exit_code(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = jules_archive.run_import_jules_exports_cli(
                [str(self.zip_path), "--archive-root", str(self.archive)],
                prog="lrh conversation import-jules-exports",
            )
        self.assertEqual(code, 0)
        self.assertIn("imported:", out.getvalue())
        self.assertIn("import summary: imported=1", out.getvalue())

        bad = self.root / "jules_session_5.zip"
        bad.write_bytes(b"nope")
        out = io.StringIO()
        with redirect_stdout(out):
            code = jules_archive.run_import_jules_exports_cli(
                [str(bad), "--archive-root", str(self.archive)],
                prog="p",
            )
        self.assertEqual(code, 1)

        err = io.StringIO()
        with redirect_stderr(err):
            code = jules_archive.run_import_jules_exports_cli(
                [str(self.root / "nope.zip"), "--archive-root", str(self.archive)],
                prog="p",
            )
        self.assertEqual(code, 1)
        self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()

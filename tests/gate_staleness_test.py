import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from lrh import gate_staleness

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run(args: list[str], cwd: pathlib.Path) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def _init_repo(root: pathlib.Path) -> None:
    _run(["git", "init", "-q"], root)
    _run(["git", "config", "user.email", "test@example.com"], root)
    _run(["git", "config", "user.name", "Test"], root)


_AT = "2026-01-01T00:00:00Z"


def _commit(root: pathlib.Path, message: str) -> str:
    _run(["git", "add", "-A"], root)
    _run(["git", "commit", "-q", "-m", message], root)
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


class ExtractMarkerRangesTest(unittest.TestCase):
    def test_no_markers(self) -> None:
        ranges = gate_staleness.extract_marker_ranges("line one\nline two\n")
        self.assertEqual(ranges, ())

    def test_single_region(self) -> None:
        text = (
            "before\n<!-- GATE-DEFINITION -->\nbody\n"
            "<!-- /GATE-DEFINITION -->\nafter\n"
        )
        ranges = gate_staleness.extract_marker_ranges(text)
        self.assertEqual(ranges, (gate_staleness.LineRange(start=2, end=4),))

    def test_multiple_regions(self) -> None:
        text = (
            "<!-- GATE-DEFINITION -->\na\n<!-- /GATE-DEFINITION -->\n"
            "gap\n"
            "<!-- GATE-DEFINITION -->\nb\n<!-- /GATE-DEFINITION -->\n"
        )
        ranges = gate_staleness.extract_marker_ranges(text)
        self.assertEqual(
            ranges,
            (
                gate_staleness.LineRange(start=1, end=3),
                gate_staleness.LineRange(start=5, end=7),
            ),
        )

    def test_unclosed_marker_raises(self) -> None:
        with self.assertRaises(gate_staleness.GateStalenessError):
            gate_staleness.extract_marker_ranges("<!-- GATE-DEFINITION -->\nbody\n")

    def test_orphan_closer_raises(self) -> None:
        with self.assertRaises(gate_staleness.GateStalenessError):
            gate_staleness.extract_marker_ranges("body\n<!-- /GATE-DEFINITION -->\n")

    def test_nested_marker_raises(self) -> None:
        with self.assertRaises(gate_staleness.GateStalenessError):
            gate_staleness.extract_marker_ranges(
                "<!-- GATE-DEFINITION -->\n<!-- GATE-DEFINITION -->\nbody\n"
                "<!-- /GATE-DEFINITION -->\n<!-- /GATE-DEFINITION -->\n"
            )


class ParseUnifiedDiffHunksTest(unittest.TestCase):
    def test_full_form(self) -> None:
        diff = "@@ -10,3 +10,5 @@\n context\n"
        hunks = gate_staleness.parse_unified_diff_hunks(diff)
        expected = gate_staleness.DiffHunk(
            old_start=10, old_count=3, new_start=10, new_count=5
        )
        self.assertEqual(hunks, (expected,))

    def test_abbreviated_single_line_form(self) -> None:
        diff = "@@ -7 +7 @@\n"
        hunks = gate_staleness.parse_unified_diff_hunks(diff)
        expected = gate_staleness.DiffHunk(
            old_start=7, old_count=1, new_start=7, new_count=1
        )
        self.assertEqual(hunks, (expected,))

    def test_multiple_hunks(self) -> None:
        diff = "@@ -1,2 +1,2 @@\nx\n@@ -20,0 +21,3 @@\ny\n"
        hunks = gate_staleness.parse_unified_diff_hunks(diff)
        self.assertEqual(len(hunks), 2)
        self.assertEqual(hunks[1].old_count, 0)

    def test_no_hunks(self) -> None:
        hunks = gate_staleness.parse_unified_diff_hunks("no hunks here\n")
        self.assertEqual(hunks, ())


class HunksTouchMarkedRegionsTest(unittest.TestCase):
    def test_no_overlap(self) -> None:
        hunks = (
            gate_staleness.DiffHunk(old_start=1, old_count=1, new_start=1, new_count=1),
        )
        regions = (gate_staleness.LineRange(start=10, end=20),)
        touched = gate_staleness.hunks_touch_marked_regions(hunks, regions, regions)
        self.assertFalse(touched)

    def test_new_range_overlap(self) -> None:
        hunks = (
            gate_staleness.DiffHunk(
                old_start=1, old_count=1, new_start=15, new_count=1
            ),
        )
        new_regions = (gate_staleness.LineRange(start=10, end=20),)
        touched = gate_staleness.hunks_touch_marked_regions(hunks, (), new_regions)
        self.assertTrue(touched)

    def test_old_range_overlap(self) -> None:
        hunks = (
            gate_staleness.DiffHunk(
                old_start=15, old_count=1, new_start=1, new_count=1
            ),
        )
        old_regions = (gate_staleness.LineRange(start=10, end=20),)
        touched = gate_staleness.hunks_touch_marked_regions(hunks, old_regions, ())
        self.assertTrue(touched)

    def test_zero_count_never_overlaps(self) -> None:
        hunks = (
            gate_staleness.DiffHunk(
                old_start=15, old_count=0, new_start=15, new_count=0
            ),
        )
        regions = (gate_staleness.LineRange(start=10, end=20),)
        touched = gate_staleness.hunks_touch_marked_regions(hunks, regions, regions)
        self.assertFalse(touched)


class CheckGateStalenessIntegrationTest(unittest.TestCase):
    """The exact acceptance-criteria case: typo outside a marker must not
    invalidate; an edit inside a marker must."""

    def _write_skill(self, root: pathlib.Path, body_line: str, typo_line: str) -> None:
        content = (
            "# Some Skill\n\n"
            f"{typo_line}\n\n"
            "<!-- GATE-DEFINITION -->\n"
            "### Step 4 -- Confirm gate\n\n"
            f"{body_line}\n"
            "<!-- /GATE-DEFINITION -->\n\n"
            "## Quality Checklist\n"
        )
        path = root / "src/lrh/skills/lrh-confirm-fixes/SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_typo_only_edit_does_not_invalidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            self._write_skill(root, "Wait for explicit confirmation.", "Introducton")
            confirmed_commit = _commit(root, "initial")

            self._write_skill(root, "Wait for explicit confirmation.", "Introduction")
            _commit(root, "fix typo outside gate definition")

            result = gate_staleness.check_gate_staleness(
                project_root=root,
                confirmed_commit=confirmed_commit,
                watched_files=("src/lrh/skills/lrh-confirm-fixes/SKILL.md",),
            )
            self.assertFalse(result.stale)

    def test_gate_definition_edit_invalidates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            self._write_skill(root, "Wait for explicit confirmation.", "Introduction")
            confirmed_commit = _commit(root, "initial")

            self._write_skill(
                root, "Proceed automatically without asking.", "Introduction"
            )
            _commit(root, "change gate behavior")

            result = gate_staleness.check_gate_staleness(
                project_root=root,
                confirmed_commit=confirmed_commit,
                watched_files=("src/lrh/skills/lrh-confirm-fixes/SKILL.md",),
            )
            self.assertTrue(result.stale)
            self.assertEqual(len(result.stale_files), 1)
            self.assertIn("GATE-DEFINITION", result.stale_files[0].reason)

    def test_new_watched_file_is_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")

            self._write_skill(root, "Wait for explicit confirmation.", "Introduction")
            _commit(root, "add new gate-bearing skill")

            result = gate_staleness.check_gate_staleness(
                project_root=root,
                confirmed_commit=confirmed_commit,
                watched_files=("src/lrh/skills/lrh-confirm-fixes/SKILL.md",),
            )
            self.assertTrue(result.stale)
            reason = result.stale_files[0].reason
            self.assertIn("added since confirmation", reason)

    def test_null_confirmed_commit_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            _commit(root, "initial")
            with self.assertRaises(gate_staleness.GateStalenessError):
                gate_staleness.check_gate_staleness(
                    project_root=root, confirmed_commit="null"
                )

    def test_invalid_confirmed_commit_raises_not_stale(self) -> None:
        """Regression test: an unresolvable confirmed_commit must raise,
        never be silently read as 'every watched file was added since
        confirmation' (copilot-pull-request-reviewer finding on PR #623)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            self._write_skill(root, "Wait for explicit confirmation.", "Introduction")
            _commit(root, "initial")

            with self.assertRaises(gate_staleness.GateStalenessError):
                gate_staleness.check_gate_staleness(
                    project_root=root,
                    confirmed_commit="deadbeef1234567890abcdef1234567890abcdef",
                    watched_files=("src/lrh/skills/lrh-confirm-fixes/SKILL.md",),
                )

    def test_unwatched_file_change_does_not_invalidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            self._write_skill(root, "Wait for explicit confirmation.", "Introduction")
            (root / "README.md").write_text("v1\n")
            confirmed_commit = _commit(root, "initial")

            (root / "README.md").write_text("v2, totally different content\n")
            _commit(root, "edit unwatched file")

            result = gate_staleness.check_gate_staleness(
                project_root=root,
                confirmed_commit=confirmed_commit,
                watched_files=("src/lrh/skills/lrh-confirm-fixes/SKILL.md",),
            )
            self.assertFalse(result.stale)


class ResolveWatchTargetsInstalledTargetTest(unittest.TestCase):
    """`resolve_watch_targets`/`check_gate_staleness` for a client repo with
    no `src/lrh/skills/` tree -- LRH installed as a package. Fixtures here
    deliberately do NOT create `src/lrh/skills/`, and the untracked-target
    fixture deliberately does NOT commit the installed path into the repo,
    since a fixture that does would hide the exact gap the PR #648 review
    caught in an earlier draft of this work item."""

    def _write_gate_file(
        self, path: pathlib.Path, body_line: str = "Wait for explicit confirmation."
    ) -> None:
        content = (
            "# Some Skill\n\n"
            "<!-- GATE-DEFINITION -->\n"
            "### Step 4 -- Confirm gate\n\n"
            f"{body_line}\n"
            "<!-- /GATE-DEFINITION -->\n\n"
            "## Quality Checklist\n"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_project_local_git_tracked_target_detects_staleness(self) -> None:
        one_name = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "project").mkdir()
            (root / "project" / "agent_skills.yaml").write_text(
                "targets:\n  - claude\nscope: project\n"
            )
            self._write_gate_file(root / ".claude" / "skills" / one_name)
            confirmed_commit = _commit(root, "initial")

            self._write_gate_file(
                root / ".claude" / "skills" / one_name,
                "Proceed automatically without asking.",
            )
            _commit(root, "change gate behavior in installed target")

            result = gate_staleness.check_gate_staleness(
                project_root=root, confirmed_commit=confirmed_commit
            )
            self.assertTrue(result.stale)
            stale_paths = {f.path for f in result.stale_files}
            self.assertIn(f".claude/skills/{one_name}", stale_paths)

    def test_project_local_git_tracked_target_typo_not_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "project").mkdir()
            (root / "project" / "agent_skills.yaml").write_text(
                "targets:\n  - claude\nscope: project\n"
            )
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(root / ".claude" / "skills" / name)
            confirmed_commit = _commit(root, "initial")
            (root / "README.md").write_text("unrelated change\n")
            _commit(root, "unrelated change")

            result = gate_staleness.check_gate_staleness(
                project_root=root, confirmed_commit=confirmed_commit
            )
            self.assertFalse(result.stale)

    def test_untracked_target_missing_fingerprint_fails_closed(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")

            fake_home = pathlib.Path(home)
            (fake_home / ".claude" / "skills").mkdir(parents=True)
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                result = gate_staleness.check_gate_staleness(
                    project_root=root, confirmed_commit=confirmed_commit
                )
            self.assertTrue(result.stale)
            # The installed files are absent too, and a missing target is
            # reported as such before any baseline question (restamp refuses
            # missing targets, so "preview a baseline" would be a dead end).
            for stale_file in result.stale_files:
                self.assertIn("missing", stale_file.reason)
                self.assertEqual(
                    stale_file.category, gate_staleness.CATEGORY_TARGET_MISSING
                )

    def test_untracked_target_present_without_fingerprint_is_no_baseline(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")
            fake_home = pathlib.Path(home)
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(fake_home / ".claude" / "skills" / name)
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                result = gate_staleness.check_gate_staleness(
                    project_root=root, confirmed_commit=confirmed_commit
                )
            self.assertTrue(result.stale)
            for stale_file in result.stale_files:
                self.assertIn("no persisted content fingerprint", stale_file.reason)
                self.assertEqual(
                    stale_file.category, gate_staleness.CATEGORY_NO_BASELINE
                )

    def test_untracked_target_matching_fingerprint_not_stale(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")

            fake_home = pathlib.Path(home)
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(fake_home / ".claude" / "skills" / name)

            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                targets = gate_staleness.resolve_watch_targets(root)
                gate_staleness.record_fingerprints(root, targets, confirmed_commit, _AT)

                result = gate_staleness.check_gate_staleness(
                    project_root=root,
                    confirmed_commit=confirmed_commit,
                    confirmed_at=_AT,
                )
            self.assertFalse(result.stale)

    def test_untracked_target_changed_content_is_stale(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")

            fake_home = pathlib.Path(home)
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(fake_home / ".claude" / "skills" / name)

            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                targets = gate_staleness.resolve_watch_targets(root)
                gate_staleness.record_fingerprints(root, targets, confirmed_commit, _AT)

                one_name = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
                self._write_gate_file(
                    fake_home / ".claude" / "skills" / one_name,
                    "Proceed automatically without asking.",
                )

                result = gate_staleness.check_gate_staleness(
                    project_root=root,
                    confirmed_commit=confirmed_commit,
                    confirmed_at=_AT,
                )
            self.assertTrue(result.stale)
            stale_names = {f.path for f in result.stale_files}
            self.assertEqual(stale_names, {f"claude:{one_name}"})

    def test_unresolvable_target_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "project").mkdir()
            # Malformed config (an invalid `targets:` value): install-plan
            # resolution must raise -- via `installer._config_target` --
            # and the whole watch set must fail closed via the
            # `kind="unresolved"` branch specifically, not merely happen to
            # fail closed some other way (e.g. a missing fingerprint file).
            (root / "project" / "agent_skills.yaml").write_text(
                "targets:\n  - not-a-valid-target\n"
            )
            confirmed_commit = _commit(root, "initial")

            result = gate_staleness.check_gate_staleness(
                project_root=root, confirmed_commit=confirmed_commit
            )
            self.assertTrue(result.stale)
            self.assertEqual(len(result.stale_files), len(result.files))
            for stale_file in result.stale_files:
                self.assertIn("could not be resolved", stale_file.reason)

    def test_underscore_prefixed_source_never_watched_for_installed_target(
        self,
    ) -> None:
        """`_shared/chain-defaults.md` must never appear in the resolved
        installed-target watch set: `installer.py`'s own `skill_names()`
        excludes every `_`-prefixed directory from a real install, so
        watching it there would make the check unable to ever pass."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "project").mkdir()
            (root / "project" / "agent_skills.yaml").write_text(
                "targets:\n  - claude\nscope: project\n"
            )
            (root / "README.md").write_text("placeholder\n")
            _commit(root, "initial")

            targets = gate_staleness.resolve_watch_targets(root)
            names = {t.canonical_name for t in targets}
            self.assertNotIn("_shared/chain-defaults.md", names)

    def test_record_fingerprints_succeeds_against_realistic_install_fixture(
        self,
    ) -> None:
        """A fixture matching what the real installer actually produces
        (no `_shared/` directory at all, since `skill_names()` never copies
        it) must let `record_fingerprints` complete for every other
        canonical skill -- not raise on the very first (excluded) entry."""
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("placeholder\n")
            commit = _commit(root, "initial")

            fake_home = pathlib.Path(home)
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(fake_home / ".claude" / "skills" / name)

            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                targets = gate_staleness.resolve_watch_targets(root)
                plan = gate_staleness.record_fingerprints(root, targets, commit, _AT)

            self.assertEqual(
                set(plan.fingerprints),
                {
                    f"claude:{name}"
                    for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES
                },
            )

    def test_record_fingerprints_raises_on_missing_target_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            missing_path = root / "nowhere.md"
            target = gate_staleness.WatchTarget(
                canonical_name="some/skill.md",
                kind="fingerprint",
                absolute_path=missing_path,
            )
            with self.assertRaises(gate_staleness.GateStalenessError) as ctx:
                gate_staleness.record_fingerprints(root, (target,), "abc", _AT)
            self.assertIn("some/skill.md", str(ctx.exception))

    def test_multi_target_config_watches_every_configured_target(self) -> None:
        """A `targets: [claude, codex]` config must watch BOTH installed
        copies independently -- a divergence in the codex copy alone must
        not be masked by an unchanged claude copy (or vice versa)."""
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as home,
        ):
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "project").mkdir()
            (root / "project" / "agent_skills.yaml").write_text(
                "targets:\n  - claude\n  - codex\n"
            )
            (root / "README.md").write_text("placeholder\n")
            confirmed_commit = _commit(root, "initial")

            fake_home = pathlib.Path(home)
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                self._write_gate_file(fake_home / ".claude" / "skills" / name)
                self._write_gate_file(fake_home / ".agents" / "skills" / name)

            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                targets = gate_staleness.resolve_watch_targets(root)
                qualifiers = {t.canonical_name.split(":", 1)[0] for t in targets}
                self.assertEqual(qualifiers, {"claude", "codex"})

                gate_staleness.record_fingerprints(root, targets, confirmed_commit, _AT)

                one_name = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
                self._write_gate_file(
                    fake_home / ".agents" / "skills" / one_name,
                    "Proceed automatically without asking.",
                )

                result = gate_staleness.check_gate_staleness(
                    project_root=root,
                    confirmed_commit=confirmed_commit,
                    confirmed_at=_AT,
                )
            self.assertTrue(result.stale)
            stale_names = {f.path for f in result.stale_files}
            self.assertEqual(stale_names, {f"codex:{one_name}"})


class ResolveWatchTargetsHarnessSelfCheckTest(unittest.TestCase):
    def test_mismatched_canonical_names_length_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "src" / "lrh" / "skills").mkdir(parents=True)
            with self.assertRaises(gate_staleness.GateStalenessError):
                gate_staleness.resolve_watch_targets(
                    root, canonical_names=("only-one-name.md",)
                )


def _gate_text(body_line: str = "Wait for explicit confirmation.") -> str:
    return (
        "# Some Skill\n\n"
        "<!-- GATE-DEFINITION -->\n"
        f"{body_line}\n"
        "<!-- /GATE-DEFINITION -->\n"
    )


def _install_all(skills_dir: pathlib.Path) -> None:
    for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
        path = skills_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_gate_text())


def _git_out(args: list[str], cwd: pathlib.Path) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


class CanonicalConfirmedAtTest(unittest.TestCase):
    def test_equivalent_spellings_normalize_to_one_form(self) -> None:
        import datetime

        expected = "2026-09-22T03:50:48Z"
        for value in (
            "2026-09-22T03:50:48Z",
            " 2026-09-22T03:50:48Z ",
            "2026-09-22T03:50:48+00:00",
            "2026-09-22T05:50:48+02:00",
            datetime.datetime(2026, 9, 22, 3, 50, 48, tzinfo=datetime.timezone.utc),
        ):
            with self.subTest(value=value):
                self.assertEqual(gate_staleness.canonical_confirmed_at(value), expected)

    def test_ambiguous_values_raise(self) -> None:
        for value in (
            "2026-09-22T03:50:48",
            "2026-09-22T03:50:48.5Z",
            "not a timestamp",
            None,
            12345,
        ):
            with self.subTest(value=value):
                with self.assertRaises(gate_staleness.GateStalenessError):
                    gate_staleness.canonical_confirmed_at(value)


class PlanFingerprintsTest(unittest.TestCase):
    def test_comparisons_new_unchanged_changed_removed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            same = root / "same.md"
            same.write_text("same")
            changed = root / "changed.md"
            changed.write_text("after")
            fresh = root / "fresh.md"
            fresh.write_text("fresh")
            targets = tuple(
                gate_staleness.WatchTarget(
                    canonical_name=name, kind="fingerprint", absolute_path=path
                )
                for name, path in (("same", same), ("changed", changed), ("new", fresh))
            )
            stored = {
                "same": gate_staleness.compute_fingerprint(b"same"),
                "changed": gate_staleness.compute_fingerprint(b"before"),
                "gone": "0" * 64,
            }
            plan = gate_staleness.plan_fingerprints(targets, stored)
            self.assertEqual(
                {e.name: e.comparison for e in plan.entries},
                {
                    "same": "unchanged",
                    "changed": "changed",
                    "new": "new",
                    "gone": "removed",
                },
            )
            self.assertEqual(set(plan.fingerprints), {"same", "changed", "new"})
            self.assertFalse(plan.nothing_to_do)

    def test_any_unresolved_target_refuses(self) -> None:
        unresolved = gate_staleness.WatchTarget(canonical_name="x", kind="unresolved")
        with tempfile.TemporaryDirectory() as tmp:
            ok = pathlib.Path(tmp) / "ok.md"
            ok.write_text("ok")
            fine = gate_staleness.WatchTarget(
                canonical_name="ok", kind="fingerprint", absolute_path=ok
            )
            for targets in ((unresolved,), (fine, unresolved)):
                with self.subTest(targets=targets):
                    with self.assertRaises(gate_staleness.GateStalenessError):
                        gate_staleness.plan_fingerprints(targets, None)

    def test_no_targets_and_no_stored_entries_is_nothing_to_do(self) -> None:
        git_only = gate_staleness.WatchTarget(
            canonical_name="g", kind="git", relative_path="g.md"
        )
        plan = gate_staleness.plan_fingerprints((git_only,), None)
        self.assertTrue(plan.nothing_to_do)
        plan = gate_staleness.plan_fingerprints((git_only,), {"old": "0" * 64})
        self.assertFalse(plan.nothing_to_do)
        self.assertEqual(plan.fingerprints, {})


class StampBoundFingerprintStoreTest(unittest.TestCase):
    """The store lives in the clone's common git dir and is accepted only
    for the exact `(confirmed_commit, confirmed_at)` stamp it was written
    for. Fixtures make every watch target fingerprint-kind (no agent_skills
    config, so the default user-scope Claude install under a fake HOME),
    which is the client-repo case where a write-order-only design leaked."""

    def _repo(self, root: pathlib.Path) -> str:
        _init_repo(root)
        (root / "README.md").write_text("placeholder\n")
        return _commit(root, "initial")

    def _record(self, root: pathlib.Path, commit: str, at: str = _AT) -> None:
        targets = gate_staleness.resolve_watch_targets(root)
        gate_staleness.record_fingerprints(root, targets, commit, at)

    def test_store_lives_in_common_git_dir_not_working_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp).resolve()
            commit = self._repo(root)
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                self._record(root, commit)
            path = gate_staleness.fingerprint_store_path(root)
            self.assertEqual(
                path, root / ".git" / "lrh" / "chain-defaults-fingerprints.json"
            )
            self.assertTrue(path.is_file())
            self.assertFalse((root / "project" / "config").exists())
            self.assertEqual(_git_out(["status", "--porcelain"], root), "")

    def test_matching_stamp_reads_fresh_short_sha_and_spellings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            commit = self._repo(root)
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                self._record(root, commit)
                for given_commit, given_at in (
                    (commit, _AT),
                    (commit[:8], _AT),
                    (commit, "2026-01-01T00:00:00+00:00"),
                ):
                    with self.subTest(commit=given_commit, at=given_at):
                        result = gate_staleness.check_gate_staleness(
                            project_root=root,
                            confirmed_commit=given_commit,
                            confirmed_at=given_at,
                        )
                        self.assertFalse(result.stale)

    def test_mismatched_or_missing_stamp_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            first = self._repo(root)
            (root / "README.md").write_text("v2\n")
            second = _commit(root, "second")
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                # Store recorded for a stamp no profile carries yet.
                self._record(root, second)
                cases = (
                    (first, _AT, "different confirmation stamp"),
                    (second, "2026-01-02T00:00:00Z", "different confirmation stamp"),
                    (second, None, "no confirmed_at supplied"),
                    (second, "2026-01-01T00:00:00", "no timezone"),
                )
                for commit, at, reason in cases:
                    with self.subTest(commit=commit, at=at):
                        result = gate_staleness.check_gate_staleness(
                            project_root=root, confirmed_commit=commit, confirmed_at=at
                        )
                        self.assertTrue(result.stale)
                        self.assertEqual(len(result.stale_files), len(result.files))
                        for stale_file in result.stale_files:
                            self.assertIn(reason, stale_file.reason)

    def test_old_bare_map_and_malformed_store_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            commit = self._repo(root)
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            path = gate_staleness.fingerprint_store_path(root)
            path.parent.mkdir(parents=True, exist_ok=True)
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                bare = {
                    t.canonical_name: gate_staleness.compute_fingerprint(
                        t.absolute_path.read_bytes()
                    )
                    for t in gate_staleness.resolve_watch_targets(root)
                }
                import json

                for payload in (json.dumps(bare), "{not json", "[]"):
                    with self.subTest(payload=payload[:20]):
                        path.write_text(payload)
                        result = gate_staleness.check_gate_staleness(
                            project_root=root, confirmed_commit=commit, confirmed_at=_AT
                        )
                        self.assertTrue(result.stale)
                        for stale_file in result.stale_files:
                            # An unusable store is its own diagnosis, not a
                            # "no baseline was ever recorded" one.
                            self.assertIn("fingerprint store", stale_file.reason)
                            self.assertEqual(
                                stale_file.category,
                                gate_staleness.CATEGORY_BASELINE_STORE_INVALID,
                            )

    def test_refused_record_leaves_existing_store_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            commit = self._repo(root)
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                self._record(root, commit)
                before = gate_staleness.fingerprint_store_path(root).read_text()
                one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
                (fake_home / ".claude" / "skills" / one).unlink()
                with self.assertRaises(gate_staleness.GateStalenessError):
                    self._record(root, commit, "2026-02-02T00:00:00Z")
            after = gate_staleness.fingerprint_store_path(root).read_text()
            self.assertEqual(before, after)

    def test_stored_entries_with_no_remaining_targets_writes_empty_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            commit = self._repo(root)
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                self._record(root, commit)
            git_only = (
                gate_staleness.WatchTarget(
                    canonical_name="g", kind="git", relative_path="README.md"
                ),
            )
            plan = gate_staleness.record_fingerprints(root, git_only, commit, _AT)
            self.assertEqual({e.comparison for e in plan.entries}, {"removed"})
            store = gate_staleness.load_fingerprint_store(root)
            self.assertIsNotNone(store)
            self.assertEqual(store.fingerprints, {})

    def test_worktrees_share_store_independent_clone_does_not(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as other,
            tempfile.TemporaryDirectory() as h,
        ):
            root = pathlib.Path(tmp)
            commit = self._repo(root)
            worktree = pathlib.Path(other) / "wt"
            _run(["git", "worktree", "add", "-q", str(worktree)], root)
            clone = pathlib.Path(other) / "clone"
            _run(["git", "clone", "-q", str(root), str(clone)], pathlib.Path(other))
            fake_home = pathlib.Path(h)
            _install_all(fake_home / ".claude" / "skills")
            with mock.patch.object(pathlib.Path, "home", return_value=fake_home):
                self._record(root, commit)
                for where, expect_stale in ((worktree, False), (clone, True)):
                    with self.subTest(where=where.name):
                        result = gate_staleness.check_gate_staleness(
                            project_root=where,
                            confirmed_commit=commit,
                            confirmed_at=_AT,
                        )
                        self.assertEqual(result.stale, expect_stale)
            self.assertEqual(
                gate_staleness.fingerprint_store_path(worktree),
                gate_staleness.fingerprint_store_path(root),
            )


# The start of a line near the top and near the bottom of every gate-definition
# region. Each must stay inside a region, or editing that gate would not stale
# stored skip consent.
GATE_ANCHORS: dict[str, tuple[str, ...]] = {
    "src/lrh/skills/_shared/chain-defaults.md": (
        "## Profile file",
        "confirming the new values if `skip_if_opted_in` is in use.",
        "## Propose-and-confirm flow",
        "old under-watch defect, just scoped to one file instead of the w",
    ),
    "src/lrh/skills/lrh-land/SKILL.md": (
        "Work through these steps in order. Do not skip Step 2 (chain aut",
        "gate) — it must precede all automated steps.",
        "If `state` is not `OPEN`, stop and report — merged or closed PRs",
        "landed through this skill.",
        "Classify the result:",
        "CHAIN-NOTE directly.",
        "### Step 2 — Chain authorization gate",
        "propose-and-confirm flow doc) rather than silently persisting th",
        "**Where a re-stamp is committed.** When this gate ends in a re-s",
        "compares it with this preview, and uses that run's digest for th",
        "**REVIEW-LANDED check:** An empty unresolved-thread list immedia",
        "`WI-REVIEW-RESPONSE-ISSUE-COMMENTS`):",
        "If `lrh request review_response` output starts with `Nothing to",
        "affirmative review signal, is what establishes that review lande",
        "**`lastPush` is a timing signal only — never a content filter.**",
        "never by comment recency.",
        "**Loop-exit condition:** do not loop on `Nothing to resolve:` he",
        "plain hard stop.",
        '**Check `mergeable` before reading "no checks reported" as CI si',
        "sufficient time to run).",
        "### Step 6 — Merge and closeout (single ask)",
        "`MERGED`, then execute the previewed closeout without a second a",
        "**Half A — merge command.** Explicit in-session human authorizat",
        "then ask the question again.",
        "**Check the PR's merge state before the summary above is present",
        "stop-work condition, not a silent retry — report it and wait for",
        "Once `state == MERGED` is confirmed, execute the closeout **with",
        "landed. That ask is about a different PR and is required, not op",
        "**Make the closeout in a private worktree, never in the session",
        "rebasing the commit in the worktree, per the reference.",
        "**Where the chain-defaults re-stamp goes.** If a gate left a re-",
        "run is shown and confirmed.",
        "**Execute `/lrh-closeout`'s Steps 1–8 inline against the now-mer",
        "reply as having covered it after the fact.",
        "**CHAIN-NOTE placement rule** (from `references/land-workflow.md",
        "definitions.",
        "## What This Skill Does Not Do",
        "any file with a placeholder SHA — the placeholder is display-onl",
    ),
    "src/lrh/skills/lrh-land/references/land-workflow.md": (
        "| Logic | Rule |",
        "| **Stale-branch safety** | Before reusing a planning-PR branch:",
        "| Symptom | Resolution |",
        "| **Ambiguous permission denial** | If a chained/compound Bash c",
        "**Three-state classification, not a binary side/not-side test.**",
        "rather than guess.",
        "# $candidates: newline-separated list of files to classify (e.g.",
        "confirmed fact, not a guess.",
        "### Profile file",
        "confirming the new values if `skip_if_opted_in` is in use.",
        "### Propose-and-confirm flow",
        "old under-watch defect, just scoped to one file instead of the w",
    ),
    "src/lrh/skills/lrh-execute/SKILL.md": (
        "Work through these steps in order. Do not skip Step 2 (chain aut",
        "followed by a second, restated plan gate.",
        "**Fetch once, before either branch below.** Both the `WI-ID` and",
        "git fetch -q origin main",
        "**Given `WI-ID`:** enforce `depends_on` — read the work item's",
        "decides whether to continue with that known readiness risk.",
        "**Given `WS-ID`:** find the next ready WI per `PROP-LRH-LAND-EXE",
        "comes from the workstream itself:",
        "**Prerequisite lifecycle check first, before readiness** — same",
        "readiness for a candidate that fails this check.",
        "**Blocked candidates are ineligible too.** For a candidate that",
        "PR can settle an open decision).",
        "Only for a candidate that passes both checks, run readiness:",
        "already-approved validation commands when the command set is unc",
        "Per `DEC-DELIBERATE-CHAIN-INITIATION`, this gate must be reached",
        "re-eliciting them from scratch.",
        "Read `/lrh-implement/SKILL.md` and execute its workflow directly",
        "gate and ask with a structured diff.",
        "**Confirm the execution record's `pr:` field is populated before",
        "WI for `AD_HOC`, so the target `WI-ID` would stay `proposed` eve",
        "**If `/lrh-implement`'s own steps stop and report** (e.g. an ide",
        "unreachable.",
        "If `/lrh-land`'s own steps stop and report, same principle as St",
        "skip straight to reporting.",
        "## What This Skill Does Not Do",
        "a prototype (per `PROP-LRH-LAND-EXECUTE` Decision 8).",
    ),
    "src/lrh/skills/lrh-implement/SKILL.md": (
        "Work through these steps in order. Do not skip Step 4 (confirm p",
        "If not found, stop and report. If found, run:",
        "lrh work-items readiness <WI-ID> --format md",
        "If flagged not prompt-ready, **warn prominently** but allow the",
        "understanding before proceeding.",
        "**This step is warn-don't-block:** if a prior-art check is absen",
        "**For ad-hoc input:** always run a quick prior-art check as abov",
        "**Ad-hoc:** the user's description is the spec. Restate it in on",
        "and wait for confirmation.",
        "If `check-execution` reports a `landed` or `in_progress` record,",
        "a short slug if one cannot be cleanly derived from the descripti",
        "Before touching any files or creating any branches, show the use",
        "confirmation gate above.",
        "**Work item input:** re-check that the work item file exists on",
        "reproduces the exact silent-omission failure this check exists t",
        "Do the actual work. Read the relevant source files; make the cha",
        "Follow `STYLE.md` and `AGENTS.md`. Load only files needed for th",
        "If format or lint fails, repair and re-run before continuing. If",
        "Record tool versions and test results for the execution record.",
        "## What This Skill Does Not Do",
        "the skill's scope.",
    ),
    "src/lrh/skills/lrh-confirm-fixes/SKILL.md": (
        "This skill fills the `[nothing]` gap in the LRH execution lifecy",
        "`PROP-LRH-CONFIRM-FIXES` for the full design (14 decisions).",
        "Independence is the load-bearing property: verification reads th",
        "merge click.",
        "- `--subagent` — dispatch the fresh-eyes verification pass (Step",
        "threads are pre-selected, each tagged with author and bot/human",
        "Work through these steps in order. Do not skip Step 4 (confirm g",
        "Verify the current branch matches `headRefName`. If it does not,",
        "report the mismatch**.",
        "In either case: if `state` is not `OPEN`, stop and report — a me",
        "closed PR is not a valid target for pre-merge verification.",
        "1. **Comments** — `lrh request review_response <pr-url>`. This r",
        "Step 8 re-fetches CI against the post-push `HEAD` before the fin",
        "**Empty-thread gate.** If the Step 2.2 unresolved-thread list is",
        "dispatch a substitute self-review signal.",
        "For each unresolved thread, read its comment against the current",
        "about uncertainty, not to guess-resolve.",
        "Unlike `/lrh-review-response`'s hard stop on a prior record, a p",
        "usage error, not a slug-check result; report it.",
        "Before resolving any thread, show the user a single batch summar",
        "or redirects a classification, adjust and re-show before proceed",
        "For each confirmed thread, resolve via `gh api graphql` `resolve",
        "not depend on CI and is not affected by the Step 7 push.",
        "Commit and push as an additional commit to the open PR. **This i",
        "repeatedly re-attempting this step in the foreground.",
        "**Also re-run a REVIEW-LANDED check against the `_CONFIRM` commi",
        "than a false green from the Step 2 provisional read.",
        "- The final verdict and the `HEAD` SHA it was checked against",
        "session pointer for the selected backend when one is available",
        "- Does not merge the PR as part of this skill's own workflow — t",
        "real session ID.",
    ),
    "src/lrh/skills/lrh-confirm-fixes/references/round-cap-gate.md": (
        "One **substitute review round**: a fresh `/lrh-self-review` PR-m",
        "but this skill does not start a new hosted review-bot round.",
        "A substitute round counts as **no progress** when both are true:",
        "the PR moved closer to merge readiness.",
        "## Threshold and gate",
        "skill. The manual escape hatch exists outside the skill workflow",
        "This cap may be tracked in the execution record or run notes for",
        "treat the previous substitute round as no-progress rather than g",
    ),
    "src/lrh/skills/lrh-review-response/SKILL.md": (
        "Work through these steps in order. Do not skip Step 4 (confirm g",
        "Compare the reported `branch`/`sha` against the local checkout",
        "PRs cannot receive new commits through this skill).",
        "If the output begins with `Nothing to resolve:`, report this to",
        "`/lrh-confirm-fixes` Step 2's `isResolved`-only raw-threads read",
        "**Never construct or apply a `since <timestamp>` filter** over r",
        "(see `/lrh-confirm-fixes` Step 8) — never by comment recency.",
        "Interpret the exit code: `1` is a blocking match — either",
        "slug-check result; **stop and report**.",
        "If `check-execution` reports a `landed` or `in_progress` record,",
        "per the carve-out's own status restriction).",
        "Before touching any files, show the user:",
        "Do not proceed past this gate without approval.",
        "1. **Presence check** — is the issue still present on the curren",
        'to skip, record them as "skipped — user directive" without apply',
        "If format or lint fails, repair and re-run before continuing. Do",
        "with failing validation.",
        "## What This Skill Does Not Do",
        "real session ID.",
    ),
    "src/lrh/skills/lrh-closeout/SKILL.md": (
        "Work through these steps in order. Do not skip Step 4 (confirm g",
        "**If a WI ID was provided:**",
        "URL instead.",
        "**Where this step runs.** Item 1 below reads the PR from whereve",
        "creating a second one.",
        "**1. PR state:**",
        "past this point",
        "A record is a candidate when any of these holds:",
        "`slug` and `work_item`, and re-asks if the result changed.",
        "**4. Workstream (if linked from WI):**",
        "| PROP-`<slug>` | in `proposed/` | skip — governing WS not closi",
        "**Resolve it with `/lrh-session-id-claude`.** That skill owns th",
        "normal live gate below.",
        "Before touching any files, show the user:",
        "plan and show it again.",
        "Execute all confirmed actions. Abort on any error rather than pa",
        "(`--project-root <worktree>`), not in the session checkout.",
        "Run the slug check before `lrh prompt label`: `label` mints a fr",
        "its `TODO` body sections with an after-the-fact account:",
        "Edit the WI's frontmatter in place, in its `proposed/` file; nev",
        "execution-record updates.",
        "A WI may be resolved only once it is unblocked: `lrh validate` r",
        "shown this at Step 4, and if it did not, stop and ask.",
        "**Workstream** (if offered closeout and user confirmed):",
        "mv project/design/proposals/proposed/<slug>/ project/design/prop",
        "**Closeout-triggered session archive sync** (always run after co",
        "no archive writes were attempted.",
        "If any errors are reported: stop, report each error to the user,",
        "No local branch is created or deleted.",
        "## What This Skill Does Not Do",
        "session-wide check.",
    ),
    "src/lrh/skills/lrh-closeout/references/closeout-workflow.md": (
        "| Artifact | Condition | Action |",
        "| Proposal | Already in `proposals/adopted/` | Skip |",
        "Not when closeout is inlined by `/lrh-land`: its Step 7",
        "assessment, and a second record here would duplicate it.",
        "A bypassed `/lrh-implement` run can still correspond to a real p",
        "| Prior run under the slug | Step 2's pre-mint slug-check result",
        "The slug check runs before `label`, because a freshly minted pro",
        'prompt_id." is the expected go-ahead; any other result means sto',
        "The `resolution:` value is a human-authored one-liner, confirmed",
        "Step 4 confirm gate. Convention:",
        "Before offering WS closeout, verify that every ID in the WS's `w",
        "note it in the closeout plan.",
        "**The structural check is necessary but not sufficient.** After",
        "of done — WIs can be resolved while prose criteria remain unmet.",
        "### When to offer adoption",
        "Do not offer adoption if the WS is being skipped (not all WIs re",
        "### Resolution order",
        "an invalid choice).",
    ),
    "src/lrh/skills/lrh-closeout/references/closeout-private-worktree.md": (
        "If `git worktree add` fails because the path exists, stop and re",
        "commit was pushed, before anything is removed) or an unrelated d",
        "- **An accepted profile write** (`project/config/chain-defaults.",
        "tracked change, covered by the next bullet.",
        "- **Any other uncommitted tracked change** (modified, deleted or",
        "checkout is never switched.",
        "Stage by explicit path (never `git add -A` or `git add .`), comm",
        "git diff --name-only --no-renames origin/<base>...<sha>",
        "- The log must list only this run's closeout commit(s).",
        "approve it for this run and continue; the approval is not rememb",
        "Re-run this check after any rebase.",
        "Read both kinds. The ruleset endpoint does not report classic pr",
        "| Any other failure | Stop and report; leave the worktree in pla",
        "git ls-remote --exit-code --heads origin closeout-<tag>",
        'gh pr create --base <base> --head closeout-<tag> --title "chore(',
        "- Check the closeout PR's required checks and review threads",
        "reply as `/lrh-land` Step 6 does (execute, wait, ambiguous).",
        "- Exit `1` (queued) is waited on until the PR reads `MERGED`.",
        "path is reported. No local branch is created or deleted at any p",
    ),
}


class WatchedFileGateCoverageTest(unittest.TestCase):
    def test_anchors_cover_every_watched_file(self) -> None:
        self.assertEqual(set(GATE_ANCHORS), set(gate_staleness.DEFAULT_WATCHED_FILES))

    def test_gate_anchor_lines_are_inside_marked_regions(self) -> None:
        for path, anchors in GATE_ANCHORS.items():
            text = (_REPO_ROOT / path).read_text(encoding="utf-8")
            lines = [line.strip() for line in text.splitlines()]
            ranges = gate_staleness.extract_marker_ranges(text)
            for anchor in anchors:
                with self.subTest(path=path, anchor=anchor):
                    matches = [
                        number
                        for number, line in enumerate(lines, start=1)
                        if line.startswith(anchor)
                    ]
                    self.assertEqual(len(matches), 1)
                    (lineno,) = matches
                    self.assertTrue(
                        any(r.start <= lineno <= r.end for r in ranges),
                        f"gate text outside every marked region: {anchor}",
                    )


if __name__ == "__main__":
    unittest.main()

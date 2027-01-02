import dataclasses
import datetime
import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from lrh import chain_defaults_status, gate_staleness

_PROFILE_TEMPLATE = """\
completion_condition: "done"
stop_work_condition: "stop"
chain_init_confirmation: skip_if_opted_in
closeout_with_merge: true
confirm_fixes_batch: always_confirm
confirmed_commit: {confirmed_commit}
confirmed_at: "2026-01-01T00:00:00Z"
"""


def _run(args: list[str], cwd: pathlib.Path) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def _init_repo(root: pathlib.Path) -> None:
    _run(["git", "init", "-q"], root)
    _run(["git", "config", "user.email", "test@example.com"], root)
    _run(["git", "config", "user.name", "Test"], root)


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


def _write_profile(root: pathlib.Path, confirmed_commit: str) -> None:
    path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_PROFILE_TEMPLATE.format(confirmed_commit=confirmed_commit))


class LoadProfileTest(unittest.TestCase):
    def test_missing_file_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.assertIsNone(chain_defaults_status.load_profile(root))

    def test_non_mapping_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            path.parent.mkdir(parents=True)
            path.write_text("- just\n- a\n- list\n")
            with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                chain_defaults_status.load_profile(root)

    def test_invalid_yaml_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            path.parent.mkdir(parents=True)
            path.write_text("key: [unclosed\n")
            with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                chain_defaults_status.load_profile(root)


class ComputeStatusTest(unittest.TestCase):
    def test_missing_profile_reports_absent_not_raise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("v1\n")
            _commit(root, "initial")
            status = chain_defaults_status.compute_status(project_root=root)
            self.assertFalse(status.profile_exists)
            self.assertEqual(
                status.fields,
                {name: None for name in chain_defaults_status.HUMAN_DECIDABLE_FIELDS},
            )
            self.assertIsNone(status.consent.stored_hash)
            self.assertFalse(status.consent.valid)

    def test_no_confirmed_commit_yields_staleness_error_not_raise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            _write_profile(root, confirmed_commit="null")
            _commit(root, "initial")
            status = chain_defaults_status.compute_status(project_root=root)
            self.assertTrue(status.profile_exists)
            self.assertIsNone(status.staleness)
            self.assertIn("no prior confirmation", status.staleness_error)

    def test_valid_confirmed_commit_computes_staleness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("v1\n")
            first_commit = _commit(root, "initial")
            _write_profile(root, confirmed_commit=first_commit)
            _commit(root, "add profile")

            status = chain_defaults_status.compute_status(project_root=root)
            self.assertIsNotNone(status.staleness)
            self.assertIsNone(status.staleness_error)
            self.assertEqual(
                status.fields["chain_init_confirmation"], "skip_if_opted_in"
            )
            self.assertEqual(
                status.read_only_fields[chain_defaults_status.READ_ONLY_FIELD], True
            )


class FormatTest(unittest.TestCase):
    def test_format_text_missing_profile(self) -> None:
        status = chain_defaults_status.ChainDefaultsStatus(
            profile_exists=False,
            fields={
                name: None for name in chain_defaults_status.HUMAN_DECIDABLE_FIELDS
            },
            read_only_fields={chain_defaults_status.READ_ONLY_FIELD: None},
            consent=chain_defaults_status.ConsentStatus(
                stored_hash=None, current_hash="", valid=False
            ),
            staleness=None,
            staleness_error=None,
        )
        text = chain_defaults_status.format_text(status)
        self.assertIn("does not exist", text)

    def test_format_json_includes_all_files_not_just_stale(self) -> None:
        """Regression test: format_json must report every watched file with
        its own stale flag, matching gate_staleness.format_json()'s shape --
        not just the stale subset (copilot-pull-request-reviewer finding on
        PR #636)."""
        staleness = gate_staleness.StalenessResult(
            confirmed_commit="abc123",
            head="def456",
            stale=True,
            files=(
                gate_staleness.FileStaleness(
                    "src/lrh/skills/lrh-land/SKILL.md", stale=True, reason="touched"
                ),
                gate_staleness.FileStaleness(
                    "src/lrh/skills/lrh-execute/SKILL.md",
                    stale=False,
                    reason="no change",
                ),
            ),
        )
        status = chain_defaults_status.ChainDefaultsStatus(
            profile_exists=True,
            fields={name: "x" for name in chain_defaults_status.HUMAN_DECIDABLE_FIELDS},
            read_only_fields={chain_defaults_status.READ_ONLY_FIELD: True},
            consent=chain_defaults_status.ConsentStatus(
                stored_hash="a", current_hash="a", valid=True
            ),
            staleness=staleness,
            staleness_error=None,
        )
        parsed = json.loads(chain_defaults_status.format_json(status))
        self.assertEqual(len(parsed["staleness"]["files"]), 2)
        by_path = {f["path"]: f for f in parsed["staleness"]["files"]}
        self.assertTrue(by_path["src/lrh/skills/lrh-land/SKILL.md"]["stale"])
        self.assertFalse(by_path["src/lrh/skills/lrh-execute/SKILL.md"]["stale"])


_FIXED_NOW = datetime.datetime(2026, 3, 4, 5, 6, 7, tzinfo=datetime.timezone.utc)


def _install_user_scope(home: pathlib.Path, body: str = "Wait.") -> None:
    for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
        path = home / ".claude" / "skills" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "<!-- GATE-DEFINITION -->\n" + body + "\n<!-- /GATE-DEFINITION -->\n"
        )


def _grant_consent(root: pathlib.Path) -> None:
    chain_defaults_status.grant_consent(root)


def _set_config(root: pathlib.Path, key: str, value: str) -> None:
    _run(["git", "config", "--local", key, value], root)


class PolicyConsentTest(unittest.TestCase):
    """Skip consent binds to the policy values, so only a change to one of them
    may invalidate it, and nothing but the grant may make it valid."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        _init_repo(self.root)
        (self.root / "README.md").write_text("v1\n")
        _write_profile(self.root, confirmed_commit=_commit(self.root, "initial"))
        _commit(self.root, "add profile")
        self.profile_path = self.root / chain_defaults_status.CHAIN_DEFAULTS_PATH

    def _consent(self) -> chain_defaults_status.ConsentStatus:
        return chain_defaults_status.compute_status(self.root).consent

    def _config_text(self) -> str:
        return (self.root / ".git" / "config").read_text()

    def test_grant_makes_consent_valid(self) -> None:
        self.assertFalse(self._consent().valid)
        granted = chain_defaults_status.grant_consent(self.root)
        consent = self._consent()
        self.assertTrue(consent.valid)
        self.assertEqual((consent.stored_hash, consent.current_hash), (granted,) * 2)
        self.assertRegex(granted, r"^[0-9a-f]{64}$")

    def test_policy_hash_is_the_documented_serialization(self) -> None:
        profile = {"b": "x", "a": True, "confirmed_commit": "c", "confirmed_at": "t"}
        expected = hashlib.sha256(b'{"a": true, "b": "x"}').hexdigest()
        self.assertEqual(chain_defaults_status.policy_hash(profile), expected)

    def test_comments_order_and_stamp_do_not_change_the_hash(self) -> None:
        _grant_consent(self.root)
        lines = self.profile_path.read_text().splitlines()
        edits = {
            "comment": ["# a note", *lines],
            "order": list(reversed(lines)),
            "stamp": [
                "confirmed_commit: other" if x.startswith("confirmed_commit") else x
                for x in lines
            ],
            "no stamp": [x for x in lines if not x.startswith("confirmed_")],
            "unquoted date stamp": [
                (
                    "confirmed_at: 2027-01-01T00:00:00Z"
                    if x.startswith("confirmed_at")
                    else x
                )
                for x in lines
            ],
        }
        for name, edited in edits.items():
            with self.subTest(edit=name):
                self.assertNotEqual(edited, lines)
                self.profile_path.write_text("\n".join(edited) + "\n")
                self.assertTrue(self._consent().valid)

    def test_any_policy_field_change_invalidates(self) -> None:
        _grant_consent(self.root)
        original = self.profile_path.read_text()
        profile = chain_defaults_status.load_profile(self.root)
        policy_fields = set(profile) - set(chain_defaults_status.STAMP_FIELDS)
        self.assertEqual(
            policy_fields,
            {
                *chain_defaults_status.HUMAN_DECIDABLE_FIELDS,
                chain_defaults_status.READ_ONLY_FIELD,
            },
        )
        edits = {
            name: "".join(
                f"{name}: changed\n" if line.startswith(f"{name}:") else line
                for line in original.splitlines(keepends=True)
            )
            for name in policy_fields
        }
        edits["unknown field"] = original + "added_later: 1\n"
        edits["unknown date field"] = original + "review_by: 2027-01-01\n"
        edits["removed field"] = original.replace("closeout_with_merge: true\n", "")
        for name, text in edits.items():
            with self.subTest(edit=name):
                self.assertNotEqual(text, original)
                self.profile_path.write_text(text)
                self.assertFalse(self._consent().valid)
        self.profile_path.write_text(original)
        self.assertTrue(self._consent().valid)

    def test_date_values_hash_and_differ(self) -> None:
        hashes = {
            chain_defaults_status.policy_hash({"review_by": value})
            for value in (datetime.date(2027, 1, 1), datetime.date(2027, 1, 2))
        }
        self.assertEqual(len(hashes), 2)

    def test_legacy_key_alone_is_never_valid_and_is_reported(self) -> None:
        legacy = chain_defaults_status.LEGACY_CONSENT_HASH_CONFIG_KEY
        profile = chain_defaults_status.load_profile(self.root)
        blob = subprocess.run(
            ["git", "hash-object", str(self.profile_path)],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        for value in (blob, chain_defaults_status.policy_hash(profile)):
            with self.subTest(value=value):
                _set_config(self.root, legacy, value)
                status = chain_defaults_status.compute_status(self.root)
                self.assertFalse(status.consent.valid)
                self.assertIsNone(status.consent.stored_hash)
                payload = json.loads(chain_defaults_status.format_json(status))
                self.assertIs(payload["consent"]["legacy_hash_present"], True)
                text = chain_defaults_status.format_text(status)
                self.assertIn("no longer counts", text)
                self.assertIn("grant it once more", text)

    def test_legacy_note_goes_away_after_the_regrant(self) -> None:
        legacy = chain_defaults_status.LEGACY_CONSENT_HASH_CONFIG_KEY
        _set_config(self.root, legacy, "old")
        _grant_consent(self.root)
        status = chain_defaults_status.compute_status(self.root)
        self.assertTrue(status.consent.valid)
        self.assertNotIn("no longer counts", chain_defaults_status.format_text(status))

    def test_grant_replaces_duplicate_entries(self) -> None:
        key = chain_defaults_status.CONSENT_HASH_CONFIG_KEY
        for value in ("one", "two"):
            _run(["git", "config", "--local", "--add", key, value], self.root)
        _grant_consent(self.root)
        self.assertTrue(self._consent().valid)
        self.assertEqual(self._config_text().count("skipConsentPolicyHash"), 1)

    def test_grant_refuses_a_missing_or_invalid_profile(self) -> None:
        before = self._config_text()
        bad = {
            "not a mapping": b"- a\n",
            "bad yaml": b"a: [\n",
            "not text": b"\xff\xfe\x00",
            "unhashable": b"a: !!binary aGk=\n",
            "mixed keys": b"a: 1\n2: b\n",
        }
        for name, content in bad.items():
            with self.subTest(profile=name):
                self.profile_path.write_bytes(content)
                with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                    chain_defaults_status.grant_consent(self.root)
        self.profile_path.unlink()
        with self.assertRaisesRegex(
            chain_defaults_status.ChainDefaultsStatusError, "does not exist"
        ):
            chain_defaults_status.grant_consent(self.root)
        self.assertEqual(self._config_text(), before)

    def test_inherited_git_dir_does_not_redirect_consent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            other = pathlib.Path(tmp)
            _init_repo(other)
            before = (other / ".git" / "config").read_text()
            with mock.patch.dict("os.environ", {"GIT_DIR": str(other / ".git")}):
                granted = chain_defaults_status.grant_consent(self.root)
                seen = chain_defaults_status.read_consent_hash(self.root)
            self.assertEqual(seen, granted)
            self.assertEqual((other / ".git" / "config").read_text(), before)
        self.assertTrue(self._consent().valid)

    def test_grant_outside_a_git_repository_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _write_profile(root, confirmed_commit="null")
            with self.assertRaisesRegex(
                chain_defaults_status.ChainDefaultsStatusError, "could not write"
            ):
                chain_defaults_status.grant_consent(root)


class RestampTest(unittest.TestCase):
    """`lrh chain-defaults restamp` in a client repo where every watch
    target is a user-scope (fingerprint-kind) install under a fake HOME."""

    def _client_repo(self, root: pathlib.Path) -> str:
        _init_repo(root)
        (root / "README.md").write_text("v1\n")
        first = _commit(root, "initial")
        _write_profile(root, confirmed_commit=first)
        _commit(root, "add profile")
        return first

    def test_dry_run_writes_nothing_and_previews_stale_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            profile_before = (
                root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            ).read_text()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertTrue(plan.staleness.stale)
            self.assertEqual(
                {e.comparison for e in plan.fingerprint_plan.entries}, {"new"}
            )
            self.assertEqual(plan.new_confirmed_at, "2026-03-04T05:06:07Z")
            self.assertEqual(len(plan.new_confirmed_commit), 40)
            self.assertFalse(gate_staleness.fingerprint_store_path(root).exists())
            self.assertEqual(
                (root / chain_defaults_status.CHAIN_DEFAULTS_PATH).read_text(),
                profile_before,
            )
            payload = json.loads(chain_defaults_status.format_restamp_json(plan, True))
            self.assertTrue(payload["dry_run"])
            self.assertTrue(payload["staleness"]["stale_files"])

    def test_restamp_reads_fresh_and_keeps_consent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            _grant_consent(root)
            profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            before_lines = profile_path.read_text().splitlines()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                self.assertTrue(
                    chain_defaults_status.compute_status(root).staleness.stale
                )
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                status = chain_defaults_status.compute_status(root)
            self.assertFalse(status.staleness.stale)
            self.assertTrue(status.consent.valid)
            self.assertNotIn(
                "onsent", chain_defaults_status.format_restamp_text(plan, False)
            )
            after_lines = profile_path.read_text().splitlines()
            changed = [(a, b) for a, b in zip(before_lines, after_lines) if a != b]
            self.assertEqual(len(before_lines), len(after_lines))
            self.assertEqual(
                [b for _, b in changed],
                [
                    f"confirmed_commit: {plan.new_confirmed_commit}",
                    "confirmed_at: 2026-03-04T05:06:07Z",
                ],
            )

    def test_missing_installed_target_refuses_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
            (home / ".claude" / "skills" / one).unlink()
            profile_before = (
                root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            ).read_text()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                    chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertFalse(gate_staleness.fingerprint_store_path(root).exists())
            self.assertEqual(
                (root / chain_defaults_status.CHAIN_DEFAULTS_PATH).read_text(),
                profile_before,
            )

    def test_store_without_committed_profile_fails_closed(self) -> None:
        """A failed profile write or a declined push leaves the new store
        beside the old profile. In a fingerprint-only repo that must read
        stale, with the old consent untouched -- not fresh."""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            _grant_consent(root)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                _run(
                    [
                        "git",
                        "checkout",
                        "--",
                        chain_defaults_status.CHAIN_DEFAULTS_PATH,
                    ],
                    root,
                )
                status = chain_defaults_status.compute_status(root)
            self.assertTrue(status.staleness.stale)
            self.assertTrue(status.consent.valid)
            for stale_file in status.staleness.stale_files:
                self.assertIn("different confirmation stamp", stale_file.reason)

    def test_status_and_raw_text_paths_agree_on_confirmed_at(self) -> None:
        """`status` reads confirmed_at through yaml.safe_load (a datetime);
        the shell snippet passes the raw text. Both must accept the store."""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                profile = chain_defaults_status.load_profile(root)
                self.assertIsInstance(profile["confirmed_at"], datetime.datetime)
                self.assertFalse(
                    chain_defaults_status.compute_status(root).staleness.stale
                )
                for raw in ("2026-03-04T05:06:07Z", "2026-03-04T05:06:07+00:00"):
                    with self.subTest(raw=raw):
                        result = gate_staleness.check_gate_staleness(
                            project_root=root,
                            confirmed_commit=plan.new_confirmed_commit,
                            confirmed_at=raw,
                        )
                        self.assertFalse(result.stale)

                # A hand-quoted profile value loads as a str, not a datetime.
                profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
                profile_path.write_text(
                    profile_path.read_text().replace(
                        "confirmed_at: 2026-03-04T05:06:07Z",
                        'confirmed_at: "2026-03-04T05:06:07Z"',
                    )
                )
                self.assertIsInstance(
                    chain_defaults_status.load_profile(root)["confirmed_at"], str
                )
                self.assertFalse(
                    chain_defaults_status.compute_status(root).staleness.stale
                )

    def test_second_worktree_with_old_profile_reads_stale(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as other,
            tempfile.TemporaryDirectory() as h,
        ):
            root = pathlib.Path(tmp)
            self._client_repo(root)
            worktree = pathlib.Path(other) / "wt"
            _run(["git", "worktree", "add", "-q", "--detach", str(worktree)], root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                self.assertFalse(
                    chain_defaults_status.compute_status(root).staleness.stale
                )
                self.assertTrue(
                    chain_defaults_status.compute_status(worktree).staleness.stale
                )

    def test_profile_without_stamp_lines_refuses_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            profile_path.write_text(
                "\n".join(
                    line
                    for line in profile_path.read_text().splitlines()
                    if not line.startswith("confirmed_at:")
                )
                + "\n"
            )
            home = pathlib.Path(h)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                    chain_defaults_status.apply_restamp(root, plan)
            self.assertFalse(gate_staleness.fingerprint_store_path(root).exists())

    def test_harness_repo_restamps_profile_without_writing_store(self) -> None:
        """With every watch target git-tracked (a repo carrying its own
        src/lrh/skills tree) and nothing stored, the stamp is still written
        but no fingerprint store is created."""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            for path in gate_staleness.DEFAULT_WATCHED_FILES:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("# skill\n")
            first = _commit(root, "initial")
            _write_profile(root, confirmed_commit=first)
            _commit(root, "add profile")
            plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertTrue(plan.fingerprint_plan.nothing_to_do)
            chain_defaults_status.apply_restamp(root, plan)
            profile = chain_defaults_status.load_profile(root)
            self.assertEqual(profile["confirmed_commit"], plan.new_confirmed_commit)
            self.assertFalse(gate_staleness.fingerprint_store_path(root).exists())

    def test_expect_digest_mismatch_refuses_and_match_applies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            before = profile_path.read_text()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                preview = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
                (home / ".claude" / "skills" / one).write_text("changed after preview")
                current = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                self.assertNotEqual(preview.digest, current.digest)
                with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                    chain_defaults_status.apply_restamp(
                        root, current, expect_digest=preview.digest
                    )
                self.assertEqual(profile_path.read_text(), before)
                self.assertFalse(gate_staleness.fingerprint_store_path(root).exists())

                later = datetime.datetime(
                    2026, 3, 4, 5, 6, 8, tzinfo=datetime.timezone.utc
                )
                again = chain_defaults_status.plan_restamp(root, now=later)
                self.assertEqual(again.digest, current.digest)  # time excluded
                chain_defaults_status.apply_restamp(
                    root, again, expect_digest=current.digest
                )
                self.assertFalse(
                    chain_defaults_status.compute_status(root).staleness.stale
                )

    def test_failed_staleness_check_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            profile = chain_defaults_status.load_profile(root)
            profile_path.write_text(
                profile_path.read_text().replace(
                    profile["confirmed_commit"], "deadbeef" * 5
                )
            )
            home = pathlib.Path(h)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                with self.assertRaises(
                    chain_defaults_status.ChainDefaultsStatusError
                ) as ctx:
                    chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertIn("staleness check failed", str(ctx.exception))

    def test_unreadable_installed_target_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            real_read = pathlib.Path.read_bytes

            def flaky_read(path: pathlib.Path) -> bytes:
                if path.is_relative_to(home):
                    raise PermissionError("unreadable")
                return real_read(path)

            with (
                mock.patch.object(pathlib.Path, "home", return_value=home),
                mock.patch.object(pathlib.Path, "read_bytes", flaky_read),
            ):
                with self.assertRaises(
                    chain_defaults_status.ChainDefaultsStatusError
                ) as ctx:
                    chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertIn("cannot read installed target", str(ctx.exception))

    def test_unreadable_target_with_existing_store_fails_closed(self) -> None:
        """With a store already recorded, the staleness check itself reads
        each installed file. An unreadable file must read stale in status
        and make restamp refuse -- never escape as a raw OSError."""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            real_read = pathlib.Path.read_bytes

            def flaky_read(path: pathlib.Path) -> bytes:
                if path.is_relative_to(home):
                    raise PermissionError("unreadable")
                return real_read(path)

            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                _run(["git", "add", "-A"], root)
                _run(["git", "commit", "-q", "-m", "restamp"], root)
                self.assertFalse(
                    chain_defaults_status.compute_status(root).staleness.stale
                )
                with mock.patch.object(pathlib.Path, "read_bytes", flaky_read):
                    status = chain_defaults_status.compute_status(root)
                    later = datetime.datetime(
                        2026, 3, 4, 5, 7, 0, tzinfo=datetime.timezone.utc
                    )
                    with self.assertRaises(
                        chain_defaults_status.ChainDefaultsStatusError
                    ) as ctx:
                        chain_defaults_status.plan_restamp(root, now=later)
            self.assertTrue(status.staleness.stale)
            for stale_file in status.staleness.stale_files:
                self.assertIn("unreadable", stale_file.reason)
            self.assertIn("cannot read installed target", str(ctx.exception))

    def test_identical_stamp_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                    chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)

    def test_profile_replace_failure_after_store_write_fails_closed(self) -> None:
        """The store is written, then replacing the profile fails: the
        error is raised cleanly, the old profile and consent stay intact,
        and user-scope targets stay fail-closed (store stamp matches no
        profile)."""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            home = pathlib.Path(h)
            _install_user_scope(home)
            _grant_consent(root)
            profile_path = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            before = profile_path.read_text()
            real_replace = chain_defaults_status.os.replace

            def failing_replace(src, dst, *args, **kwargs):
                if pathlib.Path(dst).name == profile_path.name:
                    raise OSError("disk full")
                return real_replace(src, dst, *args, **kwargs)

            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                with mock.patch.object(
                    chain_defaults_status.os, "replace", failing_replace
                ):
                    with self.assertRaises(
                        chain_defaults_status.ChainDefaultsStatusError
                    ) as ctx:
                        chain_defaults_status.apply_restamp(root, plan)
                self.assertIn("fail-closed", str(ctx.exception))
                self.assertTrue(gate_staleness.fingerprint_store_path(root).exists())
                self.assertEqual(profile_path.read_text(), before)
                status = chain_defaults_status.compute_status(root)
            self.assertTrue(status.consent.valid)
            self.assertTrue(status.staleness.stale)
            for stale_file in status.staleness.stale_files:
                self.assertIn("different confirmation stamp", stale_file.reason)

    def test_missing_profile_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("v1\n")
            _commit(root, "initial")
            with self.assertRaises(chain_defaults_status.ChainDefaultsStatusError):
                chain_defaults_status.plan_restamp(root)


class StalenessCategoryTest(unittest.TestCase):
    """Each stale entry carries a machine-readable `category` so a missing
    baseline is never mistaken for a real content change."""

    def _client_repo(self, root: pathlib.Path) -> None:
        _init_repo(root)
        (root / "README.md").write_text("v1\n")
        first = _commit(root, "initial")
        _write_profile(root, confirmed_commit=first)
        _commit(root, "add profile")

    def _categories(self, root: pathlib.Path, home: pathlib.Path) -> set[str]:
        with mock.patch.object(pathlib.Path, "home", return_value=home):
            status = chain_defaults_status.compute_status(root)
        return {f.category for f in status.staleness.files}

    def _restamped(self, root: pathlib.Path, home: pathlib.Path) -> None:
        with mock.patch.object(pathlib.Path, "home", return_value=home):
            plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            chain_defaults_status.apply_restamp(root, plan)

    def test_no_baseline_is_not_reported_as_a_content_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self.assertEqual(
                self._categories(root, home), {gate_staleness.CATEGORY_NO_BASELINE}
            )
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            text = chain_defaults_status.format_text(status)
            self.assertIn("next step:", text)
            self.assertIn("does not mean it changed", text)
            payload = json.loads(chain_defaults_status.format_json(status))
            self.assertEqual(
                {f["category"] for f in payload["staleness"]["files"]},
                {"no_baseline"},
            )

    def test_after_restamp_everything_is_fresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self._restamped(root, home)
            self.assertEqual(
                self._categories(root, home), {gate_staleness.CATEGORY_FRESH}
            )

    def test_edited_installed_file_is_content_changed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self._restamped(root, home)
            one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
            (home / ".claude" / "skills" / one).write_text("edited\n")
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            by_path = {f.path: f.category for f in status.staleness.files}
            self.assertEqual(by_path[f"claude:{one}"], "content_changed")
            self.assertEqual(
                {c for p, c in by_path.items() if p != f"claude:{one}"}, {"fresh"}
            )

    def test_store_for_a_different_stamp_is_baseline_stamp_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self._restamped(root, home)
            profile = root / chain_defaults_status.CHAIN_DEFAULTS_PATH
            profile.write_text(
                profile.read_text().replace(
                    "confirmed_at: 2026-03-04T05:06:07Z",
                    'confirmed_at: "2026-01-01T00:00:00Z"',
                )
            )
            self.assertEqual(
                self._categories(root, home),
                {gate_staleness.CATEGORY_BASELINE_STAMP_MISMATCH},
            )

    def test_missing_target_is_target_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self._restamped(root, home)
            one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
            (home / ".claude" / "skills" / one).unlink()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            by_path = {f.path: f.category for f in status.staleness.files}
            self.assertEqual(by_path[f"claude:{one}"], "target_missing")

    def test_git_tracked_gate_change_is_gate_definition_changed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            skill = root / "src" / "lrh" / "skills" / "lrh-land" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                "<!-- GATE-DEFINITION -->\nold\n<!-- /GATE-DEFINITION -->\n"
            )
            first = _commit(root, "initial")
            skill.write_text(
                "<!-- GATE-DEFINITION -->\nnew\n<!-- /GATE-DEFINITION -->\n"
            )
            _commit(root, "change gate")
            result = gate_staleness.check_gate_staleness(
                root, first, watched_files=("src/lrh/skills/lrh-land/SKILL.md",)
            )
            self.assertEqual(
                [f.category for f in result.stale_files],
                [gate_staleness.CATEGORY_GATE_DEFINITION_CHANGED],
            )
            self.assertIn("next step:", gate_staleness.format_text(result))
            payload = json.loads(gate_staleness.format_json(result))
            self.assertEqual(payload["files"][0]["category"], "gate_definition_changed")

    def test_every_stale_category_has_a_next_step(self) -> None:
        stale = [
            value
            for name, value in vars(gate_staleness).items()
            if name.startswith("CATEGORY_")
            and isinstance(value, str)
            and name != "CATEGORY_FRESH"
        ]
        self.assertTrue(stale)
        for category in stale:
            self.assertIn(category, gate_staleness.CATEGORY_NEXT_STEPS)

    def test_restamp_digest_ignores_category(self) -> None:
        # The digest binds [path, reason]; adding `category` must not change
        # what an approved preview's --expect-digest covers.
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            payload = json.loads(chain_defaults_status.format_restamp_json(plan, True))
            self.assertEqual(
                {f["category"] for f in payload["staleness"]["stale_files"]},
                {"no_baseline"},
            )
            self.assertEqual(len(plan.digest), 64)
            relabeled = dataclasses.replace(
                plan,
                staleness=dataclasses.replace(
                    plan.staleness,
                    files=tuple(
                        dataclasses.replace(f, category="content_changed")
                        for f in plan.staleness.files
                    ),
                ),
            )
            self.assertEqual(relabeled.digest, plan.digest)

    def test_unreadable_target_is_target_unreadable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            self._restamped(root, home)
            real_read = pathlib.Path.read_bytes

            def flaky_read(self_path: pathlib.Path) -> bytes:
                if self_path.parent.parent.parent == home / ".claude":
                    raise PermissionError("denied")
                return real_read(self_path)

            with mock.patch.object(pathlib.Path, "home", return_value=home):
                with mock.patch.object(pathlib.Path, "read_bytes", flaky_read):
                    status = chain_defaults_status.compute_status(root)
            self.assertTrue(status.staleness.stale_files)
            self.assertEqual(
                {f.category for f in status.staleness.stale_files},
                {gate_staleness.CATEGORY_TARGET_UNREADABLE},
            )

    def test_unresolved_target_is_target_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            result = gate_staleness.check_target_staleness(
                root,
                "HEAD",
                "HEAD",
                gate_staleness.WatchTarget("claude:x/SKILL.md", kind="unresolved"),
                None,
            )
            self.assertEqual(result.category, gate_staleness.CATEGORY_TARGET_UNRESOLVED)
            self.assertIsNotNone(result.next_step)

    def test_absent_strict_path_is_unverifiable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("x\n")
            first = _commit(root, "initial")
            result = gate_staleness.check_file_staleness(
                root, first, first, "missing.md", fail_closed_if_absent=True
            )
            self.assertEqual(result.category, gate_staleness.CATEGORY_UNVERIFIABLE)


class CliProvenanceTest(unittest.TestCase):
    def test_status_json_reports_cli_capabilities_including_restamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text("v1\n")
            first = _commit(root, "initial")
            _write_profile(root, confirmed_commit=first)
            _commit(root, "add profile")
            payload = json.loads(
                chain_defaults_status.format_json(
                    chain_defaults_status.compute_status(root)
                )
            )
        cli = payload["cli"]
        self.assertIn("restamp", cli["chain_defaults_capabilities"])
        self.assertTrue(cli["version"])
        self.assertTrue(pathlib.Path(cli["module_path"]).is_dir())

    def test_capability_mismatch_hint_does_not_blame_gate_files(self) -> None:
        hint = chain_defaults_status.capability_mismatch_hint()
        self.assertIn("older than the installed skills", hint)
        self.assertIn("which -a lrh", hint)
        self.assertIn("does not mean any gate file changed", hint)


class WatchCoverageTest(unittest.TestCase):
    """A clean result covers only the configured targets; installs outside
    them must be reported rather than silently treated as verified."""

    def _client_repo(self, root: pathlib.Path) -> None:
        _init_repo(root)
        (root / "README.md").write_text("v1\n")
        first = _commit(root, "initial")
        _write_profile(root, confirmed_commit=first)
        _commit(root, "add profile")

    def _install(self, home: pathlib.Path, *relative_dirs: str) -> None:
        for rel in relative_dirs:
            for name in gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES:
                path = home / rel / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(
                    "<!-- GATE-DEFINITION -->\nWait.\n<!-- /GATE-DEFINITION -->\n"
                )

    def _status(self, root: pathlib.Path, home: pathlib.Path):
        with mock.patch.object(pathlib.Path, "home", return_value=home):
            return chain_defaults_status.compute_status(root)

    def test_default_claude_only_reports_unwatched_codex_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            self._install(home, ".claude/skills", ".agents/skills")
            status = self._status(root, home)
            cov = status.coverage
            self.assertFalse(cov["targets_from_project_config"])
            self.assertEqual(
                [r["target"] for r in cov["watched_installations"]], ["claude"]
            )
            self.assertEqual(
                [r["target"] for r in cov["unwatched_installations"]], ["codex"]
            )
            self.assertEqual(cov["verification_scope"], "configured_targets_only")
            text = chain_defaults_status.format_text(status)
            self.assertIn("NOT watched, but LRH skills are installed there", text)
            self.assertIn("not all installations", text)
            payload = json.loads(chain_defaults_status.format_json(status))
            self.assertEqual(payload["coverage"], cov)

    def test_configuring_both_targets_watches_and_verifies_both(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            self._install(home, ".claude/skills", ".agents/skills")
            (root / "project" / "agent_skills.yaml").write_text(
                "schema_version: 1\ntargets:\n  - claude\n  - codex\nscope: user\n"
            )
            status = self._status(root, home)
            cov = status.coverage
            self.assertTrue(cov["targets_from_project_config"])
            self.assertEqual(cov["unwatched_installations"], [])
            self.assertEqual(cov["verification_scope"], "all_installations")
            prefixes = {f.path.split(":")[0] for f in status.staleness.files}
            self.assertEqual(prefixes, {"claude", "codex"})
            self.assertNotIn("NOT watched", chain_defaults_status.format_text(status))

    def test_restamp_baselines_every_configured_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            self._install(home, ".claude/skills", ".agents/skills")
            (root / "project" / "agent_skills.yaml").write_text(
                "schema_version: 1\ntargets:\n  - claude\n  - codex\nscope: user\n"
            )
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                names = {e.name.split(":")[0] for e in plan.fingerprint_plan.entries}
                self.assertEqual(names, {"claude", "codex"})
                payload = json.loads(
                    chain_defaults_status.format_restamp_json(plan, True)
                )
                self.assertEqual(
                    payload["coverage"]["verification_scope"], "all_installations"
                )
                chain_defaults_status.apply_restamp(root, plan)
                # Drift in the Codex install alone is now detected.
                one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
                (home / ".agents" / "skills" / one).write_text("drifted\n")
                status = chain_defaults_status.compute_status(root)
            by_path = {f.path: f.category for f in status.staleness.files}
            self.assertEqual(by_path[f"codex:{one}"], "content_changed")
            self.assertEqual(by_path[f"claude:{one}"], "fresh")

    def test_coverage_does_not_change_restamp_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            self._install(home, ".claude/skills")
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
            self.assertIsNotNone(plan.coverage)
            stripped = dataclasses.replace(plan, coverage=None)
            self.assertEqual(stripped.digest, plan.digest)

    def test_harness_repo_has_no_coverage_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "src" / "lrh" / "skills").mkdir(parents=True)
            self.assertIsNone(gate_staleness.describe_watch_coverage(root))
            self.assertEqual(chain_defaults_status.coverage_lines(None), [])


class InvokerWatchedTest(unittest.TestCase):
    """`skip_if_opted_in` may apply only when the installation the invoking
    agent runs from is watched, so anything unproven must read False."""

    def setUp(self) -> None:
        for attr in ("root", "home"):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            setattr(self, attr, pathlib.Path(tmp.name))
        _init_repo(self.root)
        (self.root / "README.md").write_text("v1\n")
        first = _commit(self.root, "initial")
        _write_profile(self.root, confirmed_commit=first)
        _commit(self.root, "add profile")

    def _configure(self, text: str) -> None:
        (self.root / "project" / "agent_skills.yaml").write_text(
            "schema_version: 1\n" + text
        )

    def _check(self, target: str, **kwargs: object) -> gate_staleness.InvokerCheck:
        with mock.patch.object(pathlib.Path, "home", return_value=self.home):
            return gate_staleness.check_invoker(self.root, target, **kwargs)

    def test_default_config_watches_only_user_scope_claude(self) -> None:
        self.assertIs(self._check("claude").watched, True)
        self.assertIs(self._check("claude", scope="project").watched, False)
        for target in ("codex", "antigravity"):
            with self.subTest(target=target):
                check = self._check(target)
                self.assertIs(check.watched, False)
                self.assertIn(target, check.reason)

    def test_configured_targets_and_scope_decide(self) -> None:
        self._configure("targets:\n  - codex\n  - antigravity\nscope: project\n")
        self.assertIs(self._check("antigravity", scope="project").watched, True)
        self.assertIs(self._check("antigravity").watched, False)
        self.assertIs(self._check("claude", scope="project").watched, False)

    def test_skills_dir_contradicting_a_watched_target_is_not_watched(self) -> None:
        plugin = self.home / "plugin-cache" / "lrh" / "skills"
        plugin.mkdir(parents=True)
        check = self._check("claude", skills_dir=plugin)
        self.assertIs(check.watched, False)
        self.assertIn(str(plugin), check.reason)

    def test_skills_dir_decides_over_scope(self) -> None:
        self._configure("targets:\n  - claude\nscope: project\n")
        project_dir = self.root / ".claude" / "skills"
        self.assertIs(self._check("claude", skills_dir=project_dir).watched, True)
        user_dir = self.home / ".claude" / "skills"
        self.assertIs(
            self._check("claude", scope="project", skills_dir=user_dir).watched, False
        )

    def test_skills_dir_is_compared_after_resolving_symlinks(self) -> None:
        real = self.home / ".claude" / "skills"
        real.mkdir(parents=True)
        link = self.home / "link"
        link.symlink_to(real, target_is_directory=True)
        self.assertIs(self._check("claude", skills_dir=link).watched, True)

    def test_a_skills_own_folder_is_not_its_skills_dir(self) -> None:
        own = self.home / ".claude" / "skills" / "lrh-land"
        self.assertIs(self._check("claude", skills_dir=own).watched, False)

    def test_unresolvable_skills_dir_is_false_not_an_error(self) -> None:
        bad = pathlib.Path("~no-such-user-for-lrh-tests/skills")
        check = self._check("claude", skills_dir=bad)
        self.assertIs(check.watched, False)
        self.assertIn("could not be resolved", check.reason)

    def test_harness_repo_is_null_even_with_a_skills_dir(self) -> None:
        (self.root / "src" / "lrh" / "skills").mkdir(parents=True)
        for skills_dir in (None, self.home / "anywhere"):
            with self.subTest(skills_dir=skills_dir):
                check = self._check("claude", skills_dir=skills_dir)
                self.assertIsNone(check.watched)
                self.assertIn("harness", check.reason)

    def test_failed_target_resolution_is_false_not_null(self) -> None:
        self._configure("targets:\n  - no-such-agent\n")
        user_dir = self.home / ".claude" / "skills"
        for skills_dir in (None, user_dir):
            with self.subTest(skills_dir=skills_dir):
                check = self._check("claude", skills_dir=skills_dir)
                self.assertIs(check.watched, False)
                self.assertIn("could not be resolved", check.reason)

    def _status(self, **kwargs: object) -> chain_defaults_status.ChainDefaultsStatus:
        with mock.patch.object(pathlib.Path, "home", return_value=self.home):
            return chain_defaults_status.compute_status(self.root, **kwargs)

    def test_status_reports_invoker_in_json_and_text(self) -> None:
        status = self._status(invoker="antigravity")
        payload = json.loads(chain_defaults_status.format_json(status))
        self.assertIs(payload["invoker_watched"], False)
        self.assertEqual(payload["invoker"]["target"], "antigravity")
        self.assertIn(
            "invoker_watched: false", chain_defaults_status.format_text(status)
        )

    def test_status_omits_invoker_when_not_asked(self) -> None:
        status = self._status()
        payload = json.loads(chain_defaults_status.format_json(status))
        self.assertNotIn("invoker_watched", payload)
        self.assertNotIn("invoker", payload)
        self.assertNotIn("invoker_watched", chain_defaults_status.format_text(status))

    def test_null_and_missing_profile_are_both_printed(self) -> None:
        (self.root / "src" / "lrh" / "skills").mkdir(parents=True)
        (self.root / chain_defaults_status.CHAIN_DEFAULTS_PATH).unlink()
        status = self._status(invoker="claude")
        payload = json.loads(chain_defaults_status.format_json(status))
        self.assertIsNone(payload["invoker_watched"])
        text = chain_defaults_status.format_text(status)
        self.assertIn("does not exist", text)
        self.assertIn("invoker_watched: null", text)


class LegacyDistributionTest(unittest.TestCase):
    class _FakeDist:
        def __init__(self, name: str, version: str) -> None:
            self.metadata = {"Name": name}
            self.version = version
            self._path = pathlib.Path("/site-packages") / f"{name}.dist-info"

    def test_legacy_distribution_is_reported_without_touching_current_one(
        self,
    ) -> None:
        fakes = [
            self._FakeDist("lrh", "0.2.5"),
            self._FakeDist("logical_robotics_harness", "0.2.3.dev173"),
        ]
        with mock.patch("importlib.metadata.distributions", return_value=iter(fakes)):
            found = chain_defaults_status.legacy_distributions()
        self.assertEqual([d["name"] for d in found], ["logical-robotics-harness"])
        self.assertEqual(found[0]["version"], "0.2.3.dev173")

    def test_no_legacy_distribution_reports_empty_and_no_warning(self) -> None:
        with mock.patch(
            "importlib.metadata.distributions",
            return_value=iter([self._FakeDist("lrh", "0.2.5")]),
        ):
            self.assertEqual(chain_defaults_status.legacy_distributions(), [])

    def test_status_text_warns_when_legacy_distribution_found(self) -> None:
        status = chain_defaults_status.ChainDefaultsStatus(
            profile_exists=True,
            fields={n: "x" for n in chain_defaults_status.HUMAN_DECIDABLE_FIELDS},
            read_only_fields={chain_defaults_status.READ_ONLY_FIELD: True},
            consent=chain_defaults_status.ConsentStatus(None, "h", False),
            staleness=None,
            staleness_error="n/a",
        )
        legacy = [
            {"name": "logical-robotics-harness", "version": "0.2.3", "path": "/p"}
        ]
        with mock.patch.object(
            chain_defaults_status, "legacy_distributions", return_value=legacy
        ):
            text = chain_defaults_status.format_text(status)
            payload = json.loads(chain_defaults_status.format_json(status))
        self.assertIn("legacy distribution metadata", text)
        self.assertEqual(payload["cli"]["legacy_distributions"], legacy)


class StoreDiagnosisTest(unittest.TestCase):
    """Review findings on PR 844: the category must follow the actual cause."""

    def _client_repo(self, root: pathlib.Path) -> str:
        _init_repo(root)
        (root / "README.md").write_text("v1\n")
        first = _commit(root, "initial")
        _write_profile(root, confirmed_commit=first)
        _commit(root, "add profile")
        return first

    def test_no_store_plus_missing_target_is_target_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            one = gate_staleness.INSTALLED_CANONICAL_SKILL_NAMES[0]
            (home / ".claude" / "skills" / one).unlink()
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            by_path = {f.path: f.category for f in status.staleness.files}
            self.assertEqual(by_path[f"claude:{one}"], "target_missing")
            others = {c for p, c in by_path.items() if p != f"claude:{one}"}
            self.assertEqual(others, {"no_baseline"})
            text = chain_defaults_status.format_text(status)
            self.assertIn("Reinstall skills", text)

    def test_omitted_confirmed_at_with_store_is_not_a_stamp_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            first = self._client_repo(root)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                plan = chain_defaults_status.plan_restamp(root, now=_FIXED_NOW)
                chain_defaults_status.apply_restamp(root, plan)
                result = gate_staleness.check_gate_staleness(
                    project_root=root, confirmed_commit=first
                )
            self.assertTrue(result.stale_files)
            self.assertEqual(
                {f.category for f in result.stale_files},
                {gate_staleness.CATEGORY_CONFIRMED_AT_NOT_SUPPLIED},
            )
            text = gate_staleness.format_text(result)
            self.assertIn("--confirmed-at", text)
            self.assertNotIn("re-stamp", text.split("next step:", 1)[1])

    def test_corrupt_store_is_baseline_store_invalid_not_no_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            store = gate_staleness.fingerprint_store_path(root)
            store.parent.mkdir(parents=True, exist_ok=True)
            store.write_text("{not json")
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            self.assertEqual(
                {f.category for f in status.staleness.files},
                {"baseline_store_invalid"},
            )
            text = chain_defaults_status.format_text(status)
            self.assertIn("do not edit the store by hand", text)
            self.assertNotIn("no fingerprint was ever recorded", text)

    def test_absent_store_stays_no_baseline_with_unchanged_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as h:
            root, home = pathlib.Path(tmp), pathlib.Path(h)
            self._client_repo(root)
            _install_user_scope(home)
            with mock.patch.object(pathlib.Path, "home", return_value=home):
                status = chain_defaults_status.compute_status(root)
            for f in status.staleness.files:
                self.assertEqual(f.category, "no_baseline")
                self.assertEqual(
                    f.reason,
                    "no persisted content fingerprint on record for this "
                    "untracked installed target -- failing closed",
                )

    def test_read_fingerprint_store_reports_why(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._client_repo(root)
            self.assertEqual(gate_staleness.read_fingerprint_store(root), (None, None))
            store = gate_staleness.fingerprint_store_path(root)
            store.parent.mkdir(parents=True, exist_ok=True)
            for payload, expect in (
                ("{not json", "not valid JSON"),
                ("[]", "not a JSON object"),
                ('{"fingerprints": {}}', "no confirmed_commit"),
            ):
                store.write_text(payload)
                found, problem = gate_staleness.read_fingerprint_store(root)
                self.assertIsNone(found)
                self.assertIn(expect, problem)
                self.assertIsNone(gate_staleness.load_fingerprint_store(root))


if __name__ == "__main__":
    unittest.main()

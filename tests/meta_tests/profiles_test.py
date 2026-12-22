import json
import os
import pathlib
import tempfile
import tomllib
import unittest
from unittest import mock

from lrh.assist import template_resolver
from lrh.meta import profiles, workspace

_FIXTURE = (
    pathlib.Path(__file__).resolve().parents[1]
    / "fixtures"
    / "meta"
    / "profile_layout.json"
)
_PATH_FIELDS = ("config_path", "state_dir", "cache_dir", "templates_dir")


def _layout() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


class TestProfileLayoutFixture(unittest.TestCase):
    def test_fixture_profiles_resolve_to_the_expected_paths(self) -> None:
        for case in _layout()["profiles"]:
            with self.subTest(case["case"]):
                paths = profiles.resolve_profile(case["name"], case["environ"])
                root = None if paths.root is None else str(paths.root)
                self.assertEqual(root, case["root"])
                for field in _PATH_FIELDS:
                    self.assertEqual(str(getattr(paths, field)), case[field], field)

    def test_fixture_names_are_accepted_or_rejected(self) -> None:
        environ = {"HOME": "/lrh-fixture/home"}
        for name in _layout()["valid_names"]:
            with self.subTest(name=name):
                self.assertEqual(profiles.resolve_profile(name, environ).name, name)
        for name in _layout()["invalid_names"]:
            with self.subTest(name=name):
                with self.assertRaises(profiles.MetaProfileError):
                    profiles.resolve_profile(name, environ)


class TestDefaultProfile(unittest.TestCase):
    def test_no_name_and_empty_name_mean_default(self) -> None:
        environ = {"HOME": "/lrh-fixture/home"}
        expected = profiles.resolve_profile("default", environ)
        self.assertEqual(profiles.resolve_profile(None, environ), expected)
        self.assertEqual(profiles.resolve_profile("", environ), expected)

    def test_default_keeps_a_relative_xdg_config_home(self) -> None:
        environ = {"HOME": "/lrh-fixture/home", "XDG_CONFIG_HOME": "relative"}

        paths = profiles.resolve_profile(None, environ)

        expected = pathlib.Path("relative/lrh/config.toml").resolve()
        self.assertEqual(paths.config_path, expected)
        self.assertEqual(paths.templates_dir, pathlib.Path("relative/lrh/templates"))

    def test_default_matches_what_a_global_workspace_uses_today(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            environ = {
                "HOME": str(root / "home"),
                "XDG_CONFIG_HOME": str(root / "config"),
                "XDG_STATE_HOME": str(root / "state"),
                "XDG_CACHE_HOME": str(root / "cache"),
            }

            paths = profiles.resolve_profile(None, environ)
            today = workspace.resolve_meta_workspace(
                cwd=root,
                options=workspace.MetaWorkspaceResolveOptions(mode="global"),
                environ=environ,
            )

            self.assertEqual(paths.config_path, today.config_path)
            self.assertEqual(paths.state_dir, today.state_dir)
            self.assertEqual(paths.cache_dir, today.cache_dir)
            resolver = template_resolver.TemplateResolver(environ=environ)
            self.assertIn(("user", paths.templates_dir), resolver._filesystem_sources())


class TestNamedProfilePaths(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = pathlib.Path(temporary.name).resolve()
        self.environ = {"XDG_CONFIG_HOME": str(self.base / "config")}
        self.root = self.base / "config" / "lrh" / "profiles" / "work"
        self.root.mkdir(parents=True)
        self.outside = self.base / "outside"
        self.outside.mkdir()

    def _paths(self) -> profiles.ProfilePaths:
        return profiles.resolve_profile("work", self.environ)

    def test_missing_keys_stay_inside_the_profile(self) -> None:
        resolved = profiles.profile_workspace_paths(self._paths(), {})

        self.assertEqual(resolved.config_dir, self.root)
        self.assertEqual(resolved.catalog_root, self.root)
        self.assertEqual(resolved.projects_dir, self.root / "projects")
        self.assertEqual(resolved.state_dir, self.root / "state")
        self.assertEqual(resolved.cache_dir, self.root / "cache")

    def test_relative_values_are_taken_from_the_profile_directory(self) -> None:
        parsed = tomllib.loads(
            '[paths]\ncatalog_root = "catalog"\nstate_dir = "var/state"\n'
        )

        resolved = profiles.profile_workspace_paths(self._paths(), parsed)

        self.assertEqual(resolved.catalog_root, self.root / "catalog")
        self.assertEqual(resolved.projects_dir, self.root / "catalog" / "projects")
        self.assertEqual(resolved.state_dir, self.root / "var" / "state")

    def test_paths_leading_outside_are_rejected(self) -> None:
        for key in (
            "config_dir",
            "catalog_root",
            "projects_dir",
            "state_dir",
            "cache_dir",
        ):
            for value in (str(self.outside), "..", "../other", "a/../../other"):
                with self.subTest(key=key, value=value):
                    with self.assertRaisesRegex(profiles.MetaProfileError, key):
                        profiles.profile_workspace_paths(
                            self._paths(), {"paths": {key: value}}
                        )

    def test_a_symlink_leading_outside_is_rejected(self) -> None:
        (self.root / "link").symlink_to(self.outside)

        with self.assertRaisesRegex(profiles.MetaProfileError, "state_dir"):
            profiles.profile_workspace_paths(
                self._paths(), {"paths": {"state_dir": "link/state"}}
            )

    def test_a_profile_file_or_directory_linked_outside_is_rejected(self) -> None:
        for name in ("config.toml", "state", "cache", "templates"):
            with self.subTest(name=name):
                link = self.root / name
                link.symlink_to(self.outside / name)
                self.addCleanup(link.unlink, missing_ok=True)

                with self.assertRaisesRegex(profiles.MetaProfileError, name):
                    self._paths()
                link.unlink()

    def test_a_linked_projects_directory_is_rejected_without_a_key(self) -> None:
        (self.root / "projects").symlink_to(self.outside)

        with self.assertRaisesRegex(profiles.MetaProfileError, "projects_dir"):
            profiles.profile_workspace_paths(self._paths(), {})

    def test_unusable_path_values_raise_the_profile_error(self) -> None:
        (self.root / "loop").symlink_to(self.root / "loop")
        for value in ("~no-such-user-lrh/x", "a\x00b", "loop", "loop/x"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(profiles.MetaProfileError, "state_dir"):
                    profiles.profile_workspace_paths(
                        self._paths(), {"paths": {"state_dir": value}}
                    )

    def test_a_symlinked_profile_directory_is_rejected(self) -> None:
        (self.root.parent / "linked").symlink_to(self.outside)

        with self.assertRaisesRegex(profiles.MetaProfileError, "must not be a symlink"):
            profiles.resolve_profile("linked", self.environ)

    def test_a_symlink_loop_above_the_profile_is_rejected(self) -> None:
        loop = self.base / "loop"
        loop.symlink_to(loop)
        lrh_loop = self.base / "other" / "lrh"
        lrh_loop.parent.mkdir()
        lrh_loop.symlink_to(lrh_loop)

        for config_home in (loop, lrh_loop.parent):
            with self.subTest(config_home=config_home):
                with self.assertRaisesRegex(
                    profiles.MetaProfileError, "profiles directory is unusable"
                ):
                    profiles.resolve_profile(
                        "work", {"XDG_CONFIG_HOME": str(config_home)}
                    )

    def test_a_symlinked_config_home_is_followed(self) -> None:
        link = self.base / "config-link"
        link.symlink_to(self.base / "config")

        paths = profiles.resolve_profile("work", {"XDG_CONFIG_HOME": str(link)})

        self.assertEqual(paths.root, self.root)

    def test_default_profile_has_no_workspace_paths(self) -> None:
        default = profiles.resolve_profile(None, self.environ)

        with self.assertRaises(profiles.MetaProfileError):
            profiles.profile_workspace_paths(default, {})

    def test_a_relative_home_falls_back_to_the_process_home(self) -> None:
        with mock.patch.dict(os.environ, {"HOME": str(self.base / "process-home")}):
            paths = profiles.resolve_profile("work", {"HOME": "relative"})

        self.assertEqual(
            paths.root,
            self.base / "process-home" / ".config" / "lrh" / "profiles" / "work",
        )


if __name__ == "__main__":
    unittest.main()

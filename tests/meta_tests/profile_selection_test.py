"""Selecting a named profile with ``--profile`` and ``LRH_PROFILE``."""

import contextlib
import io
import os
import pathlib
import tempfile
import tomllib
import unittest
from unittest import mock

from lrh import desktop_protocol, serve
from lrh.assist import template_resolver
from lrh.cli import main as cli_main
from lrh.meta import profiles, workspace


class _ThrowawayHome:
    """A throwaway home with no workspace, and a cwd outside any checkout."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = pathlib.Path(temporary.name).resolve()
        self.cwd = self.home / "cwd"
        self.cwd.mkdir()
        self.environ = {"HOME": str(self.home)}
        for name in ("CONFIG", "STATE", "CACHE"):
            self.environ[f"XDG_{name}_HOME"] = str(self.home / name.lower())
        self.profiles_dir = self.home / "config" / "lrh" / "profiles"
        self.default_config = self.home / "config" / "lrh" / "config.toml"

    def _create(self, name: str = "work") -> pathlib.Path:
        workspace.init_profile_workspace(
            name,
            spec=workspace.MetaWorkspaceSpec(workspace_name=name),
            environ=self.environ,
        )
        return self.profiles_dir / name

    def _local_workspace(self) -> None:
        workspace.init_workspace(
            self.cwd, spec=workspace.MetaWorkspaceSpec(workspace_name="local")
        )

    def _resolve(self, environ=None, **options) -> workspace.MetaWorkspace:
        return workspace.resolve_meta_workspace(
            cwd=self.cwd,
            options=workspace.MetaWorkspaceResolveOptions(**options),
            environ={**self.environ, **(environ or {})},
        )


class TestSelectedName(unittest.TestCase):
    def test_the_flag_wins_and_default_or_empty_select_nothing(self) -> None:
        environ = {"LRH_PROFILE": "env"}

        self.assertEqual(profiles.selected_name("flag", environ), "flag")
        self.assertEqual(profiles.selected_name(None, environ), "env")
        for flag in ("", "default"):
            with self.subTest(flag=flag):
                self.assertIsNone(profiles.selected_name(flag, environ))
        self.assertIsNone(profiles.selected_name(None, {"LRH_PROFILE": "default"}))


class TestInitProfile(_ThrowawayHome, unittest.TestCase):
    def test_creates_a_self_contained_global_profile(self) -> None:
        root = self._create()

        config = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["workspace"]["mode"], "global")
        for key, value in config["paths"].items():
            with self.subTest(key=key):
                self.assertFalse(pathlib.Path(value).is_absolute())
        self.assertEqual(
            sorted(path.name for path in self.home.iterdir()), ["config", "cwd"]
        )
        self.assertFalse(self.default_config.exists())

    def test_a_copied_profile_resolves_inside_the_copy(self) -> None:
        self._create().rename(self.profiles_dir / "moved")

        resolved = self._resolve(profile="moved")

        self.assertEqual(resolved.projects_dir, self.profiles_dir / "moved/projects")
        self.assertEqual(resolved.state_dir, self.profiles_dir / "moved/state")

    def test_an_unreadable_config_is_an_init_error(self) -> None:
        (self._create() / "config.toml").write_bytes(b"\xff")

        with self.assertRaisesRegex(workspace.MetaInitError, "unable to write"):
            self._create()

    def test_an_invalid_name_is_an_init_error(self) -> None:
        with self.assertRaisesRegex(workspace.MetaInitError, "invalid profile name"):
            self._create("Bad!")


class TestResolution(_ThrowawayHome, unittest.TestCase):
    def test_flag_and_environment_select_the_profile(self) -> None:
        root = self._create()

        for kwargs in (
            {"profile": "work"},
            {"environ": {"LRH_PROFILE": "work"}},
            {"profile": "work", "mode": "global"},
        ):
            with self.subTest(kwargs=kwargs):
                resolved = self._resolve(**kwargs)
                self.assertEqual(resolved.config_path, root / "config.toml")
                self.assertEqual(resolved.cache_dir, root / "cache")
                self.assertTrue(resolved.profile_in_use)

    def test_a_missing_profile_never_falls_back_to_the_default(self) -> None:
        workspace.init_global_workspace(
            spec=workspace.MetaWorkspaceSpec(workspace_name="d"), environ=self.environ
        )

        for options in ({}, {"mode": "global"}):
            with self.subTest(options=options):
                with self.assertRaisesRegex(
                    workspace.MetaWorkspaceResolutionError,
                    "lrh meta init --profile work",
                ):
                    self._resolve(profile="work", **options)

    def test_the_flag_rejects_flags_that_choose_another_workspace(self) -> None:
        self._create()

        for options in (
            {"config_path": self.cwd / "config.toml"},
            {"workspace_path": self.cwd},
            {"mode": "local"},
            {"mode": "hybrid"},
        ):
            with self.subTest(options=options):
                with self.assertRaisesRegex(
                    workspace.MetaWorkspaceResolutionError, "cannot be combined"
                ):
                    self._resolve(profile="work", **options)

    def test_an_environment_profile_gives_way_to_those_flags(self) -> None:
        self._create()
        self._local_workspace()

        resolved = self._resolve(
            environ={"LRH_PROFILE": "work"}, workspace_path=self.cwd
        )

        self.assertEqual((resolved.mode, resolved.profile), ("local", "work"))
        self.assertFalse(resolved.profile_in_use)
        self.assertIn(
            "flag(--workspace)", workspace.profile_not_in_use_warning(resolved)
        )

    def test_a_local_config_and_lrh_config_still_win(self) -> None:
        self._create()
        self._local_workspace()
        local_config = str(self.cwd / ".lrh" / "config.toml")

        for environ in ({}, {"LRH_CONFIG": local_config}):
            with self.subTest(environ=environ):
                resolved = self._resolve(environ=environ, profile="work")
                self.assertEqual(resolved.mode, "local")
                self.assertFalse(resolved.profile_in_use)

    def test_lrh_config_naming_the_profile_is_the_profile(self) -> None:
        root = self._create()
        config = root / "config.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace('"state"', '"../../escape"'),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            workspace.MetaWorkspaceResolutionError, "leads outside"
        ):
            self._resolve(environ={"LRH_CONFIG": str(config)}, profile="work")

    def test_a_config_that_is_not_utf8_is_a_resolution_error(self) -> None:
        (self._create() / "config.toml").write_bytes(b"\xff")

        with self.assertRaisesRegex(
            workspace.MetaWorkspaceResolutionError, "unable to read"
        ):
            self._resolve(profile="work")


class TestSymlinkCheckFailure(_ThrowawayHome, unittest.TestCase):
    def test_an_os_error_is_a_profile_error(self) -> None:
        real = pathlib.Path.is_symlink

        def is_symlink(path: pathlib.Path) -> bool:
            if path.name == "work":
                raise PermissionError("denied")
            return real(path)

        with mock.patch.object(pathlib.Path, "is_symlink", is_symlink):
            with self.assertRaisesRegex(
                profiles.MetaProfileError, "profiles directory is unusable: denied"
            ):
                profiles.resolve_profile("work", self.environ)


class TestTemplates(_ThrowawayHome, unittest.TestCase):
    def _user_dir(self, profile: str | None) -> pathlib.Path | None:
        environ = dict(self.environ)
        if profile is not None:
            environ["LRH_PROFILE"] = profile
        resolver = template_resolver.TemplateResolver(environ=environ)
        return dict(resolver._filesystem_sources())["user"]

    def test_a_profile_has_its_own_templates(self) -> None:
        self.assertEqual(self._user_dir(None), self.home / "config/lrh/templates")
        self.assertEqual(self._user_dir("work"), self.profiles_dir / "work/templates")

    def test_a_bad_profile_is_a_value_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "invalid profile name"):
            self._user_dir("Bad!")


class TestCommandLine(_ThrowawayHome, unittest.TestCase):
    def _run(self, *argv: str, environ=None) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with (
            mock.patch.dict(
                os.environ, {**self.environ, **(environ or {})}, clear=True
            ),
            mock.patch("pathlib.Path.cwd", return_value=self.cwd),
            mock.patch("sys.argv", ["lrh", *argv]),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            try:
                cli_main.main()
            except SystemExit as error:
                code = error.code
        return code, out.getvalue(), err.getvalue()

    def test_init_then_where_reports_the_profile(self) -> None:
        code, out, _ = self._run("meta", "init", "--profile", "work")
        self.assertEqual((code, "profile 'work'" in out), (0, True))

        code, out, err = self._run("meta", "where", environ={"LRH_PROFILE": "work"})

        self.assertEqual((code, err), (0, ""))
        self.assertIn("profile: work (in use)", out)

    def test_where_warns_when_the_profile_is_not_in_use(self) -> None:
        self._local_workspace()

        code, out, err = self._run("meta", "where", "--profile", "work")

        self.assertEqual(code, 0)
        self.assertIn("profile: work (not in use)", out)
        self.assertIn("warning: profile 'work' is not in use", err)

    def test_init_rejects_other_modes_and_a_root_argument(self) -> None:
        for argv in (["--mode", "hybrid"], ["--mode", "local"], [str(self.cwd)]):
            for flag, environ in (
                (["--profile", "work"], {}),
                ([], {"LRH_PROFILE": "work"}),
            ):
                with self.subTest(argv=argv, flag=flag):
                    code, out, _ = self._run(
                        "meta", "init", *flag, *argv, environ=environ
                    )
                    self.assertEqual(code, 1)
                    self.assertIn("error: profile 'work'", out)
        self.assertFalse((self.home / "config").exists())

    def test_a_registered_project_stays_in_the_profile(self) -> None:
        root = self._create()
        project = self.cwd / "repo"
        (project / "project").mkdir(parents=True)

        for argv in (
            ("register", str(project)),
            ("set", "repo", "--local-repo-path", str(project)),
            ("inspect", "repo"),
        ):
            with self.subTest(argv=argv):
                code, out, err = self._run("meta", *argv, "--profile", "work")
                self.assertEqual(code, 0, out + err)

        self.assertTrue(list((root / "projects").iterdir()))
        self.assertEqual(
            sorted(path.name for path in self.home.iterdir()), ["config", "cwd"]
        )
        self.assertEqual(
            sorted(path.name for path in (self.home / "config/lrh").iterdir()),
            ["profiles"],
        )


class TestServe(_ThrowawayHome, unittest.TestCase):
    def _serve(self, *argv: str, environ=None) -> tuple[int, str]:
        err = io.StringIO()
        with (
            mock.patch.dict(
                os.environ, {**self.environ, **(environ or {})}, clear=True
            ),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(err),
        ):
            code = serve.run_serve_cli(
                [*argv, "--project-root", str(self.cwd), "--show-config"]
            )
        return code, err.getvalue()

    def test_a_bad_or_missing_profile_fails_at_startup(self) -> None:
        for name, message in (("Bad!", "invalid profile name"), ("gone", "init")):
            with self.subTest(name=name):
                code, err = self._serve("--profile", name)
                self.assertEqual(code, 1)
                self.assertIn(message, err)

    def test_an_overridden_profile_warns_on_stderr(self) -> None:
        self._local_workspace()

        code, err = self._serve(environ={"LRH_PROFILE": "work"})

        self.assertEqual(code, 0)
        self.assertIn("warning: profile 'work' is not in use", err)

    def test_the_server_reads_the_profile_registry(self) -> None:
        self._create()
        config = serve.ServeConfig(project_root=self.cwd, profile="work")

        with mock.patch.dict(os.environ, self.environ, clear=True):
            payload = serve.meta_dashboard_payload(config)

        self.assertEqual(payload["workspace"]["resolution_source"], "profile")

    def test_desktop_server_factory_reports_a_bad_profile(self) -> None:
        with mock.patch.dict(os.environ, self.environ, clear=True):
            with self.assertRaisesRegex(
                desktop_protocol.ProfileUnavailableError, "init --profile gone"
            ):
                serve._desktop_server_factory(self.cwd, profile="gone")

    def test_desktop_server_factory_reports_a_broken_profile_config(self) -> None:
        self._create()
        config_path = profiles.resolve_profile("work", self.environ).config_path
        config_path.write_text("not = = toml\n", encoding="utf-8")

        with mock.patch.dict(os.environ, self.environ, clear=True):
            with self.assertRaises(desktop_protocol.ProfileUnavailableError):
                serve._desktop_server_factory(self.cwd, profile="work")


if __name__ == "__main__":
    unittest.main()

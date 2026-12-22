import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from lrh.meta import local_state_model, workspace


class TestMetaConfig(unittest.TestCase):
    def _workspace(self, root: pathlib.Path) -> workspace.MetaWorkspace:
        workspace.init_workspace(
            root,
            spec=workspace.MetaWorkspaceSpec(workspace_name="Demo"),
        )
        return workspace.resolve_meta_workspace(cwd=root)

    def test_default_value_is_false(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            self.assertFalse(
                workspace.get_meta_config_value(ws, "trusted-persistent-local-state")
            )

    def test_set_get_list_unset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            value = workspace.set_meta_config_value(
                ws, "trusted-persistent-local-state", "yes"
            )
            self.assertTrue(value)
            self.assertTrue(
                workspace.get_meta_config_value(ws, "trusted-persistent-local-state")
            )
            values = workspace.read_meta_config(ws)
            self.assertTrue(values["trusted_persistent_local_state"])
            workspace.unset_meta_config_value(ws, "trusted-persistent-local-state")
            self.assertFalse(
                workspace.get_meta_config_value(ws, "trusted-persistent-local-state")
            )

    def test_underscore_alias(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            workspace.set_meta_config_value(ws, "trusted_persistent_local_state", "1")
            self.assertTrue(
                workspace.get_meta_config_value(ws, "trusted-persistent-local-state")
            )

    def test_set_writes_key_inside_meta_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            ws = self._workspace(root)
            ws.config_path.write_text(
                "\n".join(
                    [
                        "[workspace]",
                        'name = "Demo"',
                        'mode = "local"',
                        "",
                        "[paths]",
                        f'catalog_root = "{root}"',
                        f'projects_dir = "{root / "projects"}"',
                        "",
                        "[meta]",
                        "",
                        "[extra]",
                        "flag = true",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            workspace.set_meta_config_value(
                ws, "trusted-persistent-local-state", "true"
            )

            config_text = ws.config_path.read_text(encoding="utf-8")
            self.assertIn("[meta]", config_text)
            self.assertIn("trusted_persistent_local_state = true", config_text)
            self.assertLess(
                config_text.index("trusted_persistent_local_state = true"),
                config_text.index("[extra]"),
            )
            self.assertTrue(
                workspace.get_meta_config_value(ws, "trusted-persistent-local-state")
            )

    def test_invalid_key_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            with self.assertRaises(workspace.MetaRegistryError):
                workspace.get_meta_config_value(ws, "trusted-persistnt-local-state")

    def test_invalid_boolean_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            with self.assertRaises(workspace.MetaRegistryError):
                workspace.set_meta_config_value(
                    ws, "trusted-persistent-local-state", "maybe"
                )

    def test_storage_policy_reads_setting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ws = self._workspace(pathlib.Path(tmp_dir))
            policy = workspace.storage_policy_for_workspace(ws)
            self.assertEqual(policy, local_state_model.MetaStoragePolicy())
            workspace.set_meta_config_value(
                ws, "trusted-persistent-local-state", "true"
            )
            trusted_policy = workspace.storage_policy_for_workspace(ws)
            self.assertTrue(trusted_policy.trusted_persistent_local_state)


class TestMetaConfigCli(unittest.TestCase):
    _KEY = "trusted-persistent-local-state"

    def _run_lrh(
        self, args: list[str], cwd: pathlib.Path
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        src_path = pathlib.Path("src").resolve()
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            str(src_path) if not existing else f"{src_path}{os.pathsep}{existing}"
        )
        # Keep workspace resolution inside the temporary root.
        for name in ("LRH_CONFIG", "LRH_WORKSPACE", "LRH_PROFILE"):
            env.pop(name, None)
        env["XDG_CONFIG_HOME"] = str(cwd / "xdg-config")
        env["XDG_STATE_HOME"] = str(cwd / "xdg-state")
        env["XDG_CACHE_HOME"] = str(cwd / "xdg-cache")
        return subprocess.run(
            [sys.executable, "-m", "lrh.cli.main", *args],
            check=False,
            capture_output=True,
            text=True,
            cwd=cwd,
            env=env,
        )

    def _resolve(self, root: pathlib.Path) -> workspace.MetaWorkspace:
        # An empty environ keeps LRH_CONFIG and LRH_WORKSPACE from redirecting
        # the in-process lookup to the developer's own workspace.
        return workspace.resolve_meta_workspace(cwd=root, environ={})

    def _init_workspace(self, root: pathlib.Path) -> None:
        workspace.init_workspace(
            root,
            spec=workspace.MetaWorkspaceSpec(workspace_name="Demo"),
        )

    def test_config_list_prints_default_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)

            result = self._run_lrh(["meta", "config", "list"], root)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(
                result.stdout.splitlines(),
                ["trusted_persistent_local_state=false"],
            )

    def test_config_get_prints_default_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)

            result = self._run_lrh(["meta", "config", "get", self._KEY], root)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout.strip(), "false")

    def test_config_set_prints_and_persists_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)

            set_result = self._run_lrh(
                ["meta", "config", "set", self._KEY, "true"], root
            )
            get_result = self._run_lrh(["meta", "config", "get", self._KEY], root)

            self.assertEqual(
                set_result.returncode, 0, set_result.stdout + set_result.stderr
            )
            self.assertEqual(set_result.stdout.strip(), "true")
            self.assertEqual(get_result.returncode, 0)
            self.assertEqual(get_result.stdout.strip(), "true")
            ws = self._resolve(root)
            self.assertTrue(workspace.get_meta_config_value(ws, self._KEY))

    def test_config_unset_prints_false_and_restores_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)
            ws = self._resolve(root)
            workspace.set_meta_config_value(ws, self._KEY, "true")

            unset_result = self._run_lrh(["meta", "config", "unset", self._KEY], root)
            get_result = self._run_lrh(["meta", "config", "get", self._KEY], root)

            self.assertEqual(
                unset_result.returncode, 0, unset_result.stdout + unset_result.stderr
            )
            self.assertEqual(unset_result.stdout.strip(), "false")
            self.assertEqual(get_result.returncode, 0)
            self.assertEqual(get_result.stdout.strip(), "false")
            self.assertFalse(workspace.get_meta_config_value(ws, self._KEY))

    def test_config_get_unknown_key_exits_with_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)

            result = self._run_lrh(["meta", "config", "get", "bogus"], root)

            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stdout.startswith("error: "), result.stdout)

    def test_config_set_invalid_boolean_exits_with_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            self._init_workspace(root)

            result = self._run_lrh(["meta", "config", "set", self._KEY, "maybe"], root)

            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stdout.startswith("error: "), result.stdout)
            ws = self._resolve(root)
            self.assertFalse(workspace.get_meta_config_value(ws, self._KEY))


if __name__ == "__main__":
    unittest.main()

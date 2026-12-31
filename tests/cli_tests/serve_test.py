import datetime
import html
import http.client
import io
import json
import os
import pathlib
import re
import shutil
import socket
import struct
import sys
import tempfile
import threading
import types
import unittest
import unittest.mock
import urllib.error
import urllib.parse
import urllib.request

from lrh import serve
from lrh.assist import run_packet, work_item_prompt_core
from lrh.cli import main as cli_main
from lrh.conversations import codex_file_export
from lrh.dependency_maps import snapshot as dependency_map_snapshot
from lrh.ux import tokens
from tests import testing_support


class TestLrhServeCli(unittest.TestCase):
    def test_lrh_serve_help_documents_safe_defaults(self) -> None:
        with unittest.mock.patch("sys.argv", ["lrh", "serve", "--help"]):
            with testing_support.capture_output() as captured:
                with self.assertRaises(SystemExit) as err_ctx:
                    cli_main.main()

        self.assertEqual(err_ctx.exception.code, 0)
        self.assertEqual(captured.stderr.getvalue(), "")
        output = captured.stdout.getvalue()
        self.assertIn("safe-default LRH local read-only viewer", output)
        self.assertIn("--host", output)
        self.assertIn("--port", output)
        self.assertIn("--codex-archive-root", output)
        self.assertIn("--allow-nonlocal-host", output)
        self.assertIn("not an autonomous runner", " ".join(output.split()))

    def test_default_config_binds_to_localhost(self) -> None:
        parser = serve.build_parser("lrh serve")
        args = parser.parse_args([])
        config = serve.config_from_args(args)

        self.assertEqual(config.host, "127.0.0.1")
        self.assertEqual(config.port, 8765)
        self.assertFalse(config.allow_nonlocal_host)
        self.assertEqual(config.codex_archive_roots, ())

    def test_codex_archive_roots_are_explicit_repeatable_configuration(self) -> None:
        parser = serve.build_parser("lrh serve")
        args = parser.parse_args(
            [
                "--codex-archive-root",
                "private/codex",
                "--codex-archive-root",
                "/tmp/codex-exports",
            ]
        )
        config = serve.config_from_args(args)

        self.assertEqual(
            config.codex_archive_roots,
            (
                pathlib.Path("private/codex"),
                pathlib.Path("/tmp/codex-exports"),
            ),
        )

    def test_show_config_reports_no_write_or_agent_capabilities(self) -> None:
        with testing_support.capture_output() as captured:
            exit_code = serve.run_serve_cli(["--show-config"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(captured.stderr.getvalue(), "")
        payload = json.loads(captured.stdout.getvalue())
        self.assertEqual(payload["host"], "127.0.0.1")
        self.assertEqual(payload["codex_archive_root_count"], 0)
        self.assertEqual(payload["codex_archive_root_names"], [])
        self.assertFalse(payload["capabilities"]["write_routes"])
        self.assertFalse(payload["capabilities"]["agent_dispatch"])
        self.assertFalse(payload["capabilities"]["branch_mutation"])
        self.assertFalse(payload["capabilities"]["pull_request_mutation"])
        self.assertFalse(payload["capabilities"]["arbitrary_file_serving"])

    def test_theme_defaults_to_system_and_accepts_light_and_dark(self) -> None:
        parser = serve.build_parser("lrh serve")

        self.assertEqual(serve.config_from_args(parser.parse_args([])).theme, "system")
        for theme in ("light", "dark", "system"):
            with self.subTest(theme=theme):
                args = parser.parse_args(["--theme", theme])
                self.assertEqual(serve.config_from_args(args).theme, theme)

    def test_show_config_reports_the_theme(self) -> None:
        with testing_support.capture_output() as captured:
            exit_code = serve.run_serve_cli(["--theme", "dark", "--show-config"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(captured.stdout.getvalue())["theme"], "dark")

    def test_interactive_is_off_by_default_and_reported(self) -> None:
        parser = serve.build_parser("lrh serve")
        self.assertFalse(serve.config_from_args(parser.parse_args([])).interactive)
        self.assertTrue(
            serve.config_from_args(parser.parse_args(["--interactive"])).interactive
        )
        with testing_support.capture_output() as captured:
            serve.run_serve_cli(["--interactive", "--show-config"])
        self.assertTrue(json.loads(captured.stdout.getvalue())["interactive"])
        self.assertEqual(
            serve._desktop_protocol_conflicts(
                "lrh serve", ["--desktop-protocol", "--interactive"]
            ),
            [],
        )

    def test_unknown_theme_is_rejected(self) -> None:
        with testing_support.capture_output(capture_stderr=True) as captured:
            with self.assertRaises(SystemExit) as err_ctx:
                serve.run_serve_cli(["--theme", "sepia", "--show-config"])

        self.assertEqual(err_ctx.exception.code, 2)
        self.assertIn("invalid choice: 'sepia'", captured.stderr.getvalue())

    def test_desktop_protocol_accepts_theme(self) -> None:
        self.assertEqual(
            serve._desktop_protocol_conflicts(
                "lrh serve", ["--desktop-protocol", "--theme", "dark"]
            ),
            [],
        )

    def test_apply_theme_pins_only_explicit_themes(self) -> None:
        page = '<!doctype html>\n<html lang="en">\n<head></head></html>'

        self.assertEqual(serve.apply_theme(page, "system"), page)
        self.assertIn(
            '<html lang="en" data-theme="dark">', serve.apply_theme(page, "dark")
        )
        self.assertIn(
            '<html lang="en" data-theme="light">', serve.apply_theme(page, "light")
        )
        with self.assertRaises(ValueError):
            serve.apply_theme(page, "sepia")

    def test_unsafe_host_requires_explicit_opt_in(self) -> None:
        with testing_support.capture_output(capture_stderr=True) as captured:
            with self.assertRaises(SystemExit) as err_ctx:
                serve.run_serve_cli(["--host", "0.0.0.0", "--show-config"])

        self.assertEqual(err_ctx.exception.code, 2)
        self.assertIn("refusing to bind to '0.0.0.0'", captured.stderr.getvalue())
        self.assertIn("--allow-nonlocal-host", captured.stderr.getvalue())

    def test_unsafe_host_can_be_explicitly_opted_in_for_configuration(self) -> None:
        with testing_support.capture_output(capture_stderr=False) as captured:
            exit_code = serve.run_serve_cli(
                [
                    "--host",
                    "0.0.0.0",
                    "--allow-nonlocal-host",
                    "--show-config",
                ]
            )

        self.assertEqual(exit_code, 0)
        payload = json.loads(captured.stdout.getvalue())
        self.assertEqual(payload["host"], "0.0.0.0")

    def test_ipv6_loopback_uses_ipv6_server_class(self) -> None:
        self.assertEqual(serve._address_family_for_host("::1"), socket.AF_INET6)

    @unittest.skipUnless(socket.has_ipv6, "IPv6 is unavailable")
    def test_ipv6_loopback_server_can_be_created(self) -> None:
        httpd = serve.create_http_server(serve.ServeConfig(host="::1", port=0))
        self.addCleanup(httpd.server_close)

        self.assertEqual(httpd.address_family, socket.AF_INET6)

    def test_server_bind_never_does_a_reverse_dns_lookup(self) -> None:
        # HTTPServer.server_bind calls socket.getfqdn(), which can block for
        # tens of seconds on a slow resolver before the port is bound.
        with unittest.mock.patch.object(
            socket, "getfqdn", side_effect=AssertionError("reverse DNS lookup")
        ):
            httpd = serve.create_http_server(
                serve.ServeConfig(host="127.0.0.1", port=0)
            )
        self.addCleanup(httpd.server_close)

        self.assertEqual(httpd.server_name, "127.0.0.1")
        self.assertEqual(httpd.server_port, httpd.server_address[1])
        self.assertGreater(httpd.server_port, 0)

    def test_project_root_status_uses_name_not_file_contents(self) -> None:
        config = serve.ServeConfig(project_root=pathlib.Path("/tmp/example-project"))
        payload = serve.status_payload(config)

        self.assertEqual(payload["project_root_name"], "example-project")
        self.assertNotIn("project_root", payload)

    def test_status_reports_resolved_deduplicated_codex_archive_roots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            config = serve.ServeConfig(
                project_root=root,
                codex_archive_roots=(
                    pathlib.Path("private/codex"),
                    archive,
                ),
            )

            payload = serve.status_payload(config)

        self.assertEqual(payload["codex_archive_root_count"], 1)
        self.assertEqual(payload["codex_archive_root_names"], ["codex"])


class TestBlockedWorkItemCount(unittest.TestCase):
    def test_counts_blocked_true_with_empty_blocked_by_and_active_status(
        self,
    ) -> None:
        work_items = {
            "items": [
                {
                    "id": "WI-BLOCKED-FLAG",
                    "status": "active",
                    "blocked": True,
                    "blocked_by": [],
                }
            ]
        }

        self.assertEqual(serve._blocked_work_item_count(work_items), 1)

    def test_does_not_count_unblocked_active_item(self) -> None:
        work_items = {
            "items": [
                {
                    "id": "WI-ACTIVE",
                    "status": "active",
                    "blocked": False,
                    "blocked_by": [],
                }
            ]
        }

        self.assertEqual(serve._blocked_work_item_count(work_items), 0)


class TestDependencyMapViewErrorsStayScoped(unittest.TestCase):
    """A bad dependency-map view fails ``lrh validate`` and its own map page
    without blanking the unrelated work-item and workbench pages."""

    def _project_with_broken_view(self) -> pathlib.Path:
        tmp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp_dir, True)
        root = pathlib.Path(tmp_dir)
        _write_viewer_project(root)
        _write(
            root / "project" / "views" / "dependency_maps" / "broken.md",
            '---\nid: "broken"\ntitle: "Broken"\n---\n',
        )
        return root

    def test_work_item_and_workbench_pages_still_render(self) -> None:
        config = serve.ServeConfig(project_root=self._project_with_broken_view())

        status, body = serve.render_project_work_item_page(config, "main", "WI-A")
        artifact = serve.render_workbench_artifact(config, "prompt", "WI-A")

        self.assertEqual(status, 200)
        self.assertIn("WI-A", body)
        self.assertEqual(artifact.work_item_id, "WI-A")
        self.assertIn("WI-A", artifact.markdown)

    def test_map_page_still_explains_the_invalid_view(self) -> None:
        config = serve.ServeConfig(project_root=self._project_with_broken_view())

        status, body = serve.render_dependency_map_page(config, "main", "broken", {})

        self.assertEqual(status, 422)
        self.assertIn("invalid view", body)

    def test_lrh_validate_still_fails(self) -> None:
        root = self._project_with_broken_view()
        argv = ["lrh", "validate", "--project-dir", str(root / "project")]

        with unittest.mock.patch("sys.argv", argv):
            with testing_support.capture_output() as captured:
                with self.assertRaises(SystemExit) as exit_ctx:
                    cli_main.main()

        self.assertEqual(exit_ctx.exception.code, 1)
        self.assertIn("DEPENDENCY_MAP_VIEW_INVALID", captured.stdout.getvalue())


# HTML routes that render with no project fixtures.
_HTML_ROUTES = (
    "/",
    "/meta",
    "/meta/project",
    "/style",
    "/workbench",
    "/conversations/codex",
)


class TestStatusboardHtml(unittest.TestCase):
    """The statusboard's band and card HTML, without a server."""

    def _card(self, **fields: object) -> dict[str, object]:
        card: dict[str, object] = {
            "display_name": "Alpha",
            "project_id": "alpha",
            "registry_name": "alpha",
            "source_state": "live",
            "validation_status": "valid",
        }
        card.update(fields)
        return card

    def test_card_text_from_project_files_is_escaped(self) -> None:
        hostile = '<b onmouseover="x">focus</b>'
        page = serve._meta_card_html(
            self._card(
                display_name=hostile,
                current_focus_summary=hostile,
                validation_next_action=hostile,
            )
        )

        self.assertNotIn("<b ", page)
        # Name, focus, next action, and the next action again under Details.
        self.assertEqual(page.count("&lt;b onmouseover=&quot;x&quot;&gt;"), 4)

    def test_freshness_says_why_a_card_was_not_read(self) -> None:
        unread = serve._meta_card_html(
            self._card(source_state="needs_local_checkout"), "2026-10-09T05:00:00+00:00"
        )
        live = serve._meta_card_html(self._card(), "2026-10-09T05:00:00+00:00")

        self.assertIn(
            '<span class="lrh-chip">Not read: needs local checkout</span>', unread
        )
        self.assertIn("<dd>Set a local checkout path</dd>", unread)
        self.assertIn(
            '<span class="lrh-chip">Read live 2026-10-09 05:00:00 UTC</span>', live
        )
        self.assertIn('<span class="lrh-chip">Validation: passing</span>', live)

    def test_html_bands_follow_the_payload_order_with_each_project_once(self) -> None:
        payload_lanes = [
            {
                "status": status.value,
                "label": serve.dashboard.status_label(status),
                "description": "d",
                "count": 1,
                "projects": [
                    self._card(
                        display_name=f"P-{status.value}", project_id=status.value
                    )
                ],
            }
            for status in serve.dashboard.OPERATIONAL_LANE_ORDER
        ]
        page = "".join(serve._meta_lane_html(lane) for lane in payload_lanes)

        positions = [
            page.index(f'id="band-{status.value}"')
            for status in serve.dashboard.OPERATIONAL_LANE_ORDER
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(page.startswith('<details class="lrh-band lrh-band--blocked"'))
        for status in serve.dashboard.OPERATIONAL_LANE_ORDER:
            with self.subTest(band=status):
                self.assertEqual(page.count(f">P-{status.value}</a>"), 1)


class TestLrhServeRoutes(unittest.TestCase):
    def _start_server(
        self,
        project_root: pathlib.Path | None = None,
        *,
        codex_archive_roots: tuple[pathlib.Path, ...] = (),
        theme: str = serve.DEFAULT_THEME,
    ) -> tuple[serve.ThreadingHTTPServer, str]:
        config = serve.ServeConfig(
            port=0,
            project_root=project_root or pathlib.Path("."),
            codex_archive_roots=codex_archive_roots,
            theme=theme,
        )
        httpd = serve.create_http_server(config)
        host, port = httpd.server_address[:2]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)
        return httpd, f"http://{host}:{port}"

    def _read(self, url: str) -> tuple[int, str, str]:
        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read().decode("utf-8")
            content_type = response.headers.get("Content-Type", "")
            return response.status, content_type, body

    def _head(self, url: str) -> tuple[int, str]:
        request = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(request, timeout=5) as response:
            content_type = response.headers.get("Content-Type", "")
            return response.status, content_type

    def test_style_specimen_renders_shared_tokens_in_the_system_theme(self) -> None:
        _httpd, base_url = self._start_server()

        status, content_type, body = self._read(base_url + "/style")
        head_status, head_type = self._head(base_url + "/style")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Style specimen", body)
        self.assertEqual(head_status, 200)
        self.assertIn("text/html", head_type)
        self.assertNotIn("data-theme=", body.split("<head>", 1)[0])
        for key, label, _icon, shape in serve._SPECIMEN_STATES:
            if shape == "struck":
                self.assertIn(f'<span class="lrh-pill-struck">{label}</span>', body)
            else:
                self.assertIn(f"</span> {label}</span>", body)
            self.assertIn(f"lrh-pill--{shape}", body)
            for part in ("fg", "line") if shape == "outlined" else ("fg", "bg", "line"):
                self.assertIn(f"var(--lrh-color-status-{key}-{part})", body)
        # Outlined pills show the surface beneath them, never a fill.
        self.assertNotIn("var(--lrh-color-status-unblocked-bg)", body)
        self.assertIn('<div class="lrh-card lrh-card--abandoned"', body)
        for key, label in serve._SPECIMEN_BANDS:
            self.assertIn(f"<h3>{label} ", body)
            for part in ("fg", "bg", "line"):
                self.assertIn(f"var(--lrh-color-band-{key}-{part})", body)

    def test_pages_follow_the_system_theme_by_default(self) -> None:
        # A minimal project and an empty Meta registry keep page builds fast
        # and independent of this machine; the live checkout can exceed the
        # read timeout on slow CI runners.
        with (
            tempfile.TemporaryDirectory() as tmp_dir,
            unittest.mock.patch.dict(
                "os.environ",
                {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
            ),
        ):
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            for route in _HTML_ROUTES:
                with self.subTest(route=route):
                    _status, _type, body = self._read(base_url + route)
                    self.assertIn('<html lang="en">', body)
                    self.assertNotIn("data-theme=", body.split("<head>", 1)[0])

    def test_explicit_theme_pins_every_page(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp_dir,
            unittest.mock.patch.dict(
                "os.environ",
                {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
            ),
        ):
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            for theme in ("light", "dark"):
                _httpd, base_url = self._start_server(root, theme=theme)
                for route in _HTML_ROUTES:
                    with self.subTest(theme=theme, route=route):
                        _status, _type, body = self._read(base_url + route)
                        self.assertIn(f'<html lang="en" data-theme="{theme}">', body)

    def test_desktop_server_factory_passes_the_theme(self) -> None:
        httpd = serve._desktop_server_factory(pathlib.Path("."), theme="light")
        host, port = httpd.server_address[:2]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)

        _status, _type, body = self._read(f"http://{host}:{port}/style")

        self.assertIn('<html lang="en" data-theme="light">', body)

    def _isolated_server(self) -> str:
        tmp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp_dir, True)
        patcher = unittest.mock.patch.dict(
            "os.environ",
            {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        root = pathlib.Path(tmp_dir)
        _write_viewer_project(root)
        _httpd, base_url = self._start_server(root)
        return base_url

    def test_every_html_page_is_framed(self) -> None:
        base_url = self._isolated_server()

        detail_routes = (
            "/settings",
            "/project/main/work-items/WI-A",
            "/project/main/work-items/WI-A/prompt",
            "/workbench/prompt?work_item=WI-A",
            "/workbench/run-packet?work_item=WI-A",
            "/workbench/run-report?work_item=WI-A",
        )
        for route in _HTML_ROUTES + detail_routes:
            with self.subTest(route=route):
                _status, _type, body = self._read(base_url + route)
                self.assertIn('<a class="lrh-home" href="/meta">', body)
                self.assertIn('<nav class="lrh-sidebar"', body)
                self.assertIn('class="lrh-main" id="lrh-content"', body)
                self.assertEqual(body.count("<main"), 1, "one main landmark")
                self.assertIn('<a class="lrh-skip" href="#lrh-content">', body)
                self.assertIn(
                    '<meta name="viewport" content="width=device-width, '
                    'initial-scale=1">',
                    body.split("</head>", 1)[0],
                )
                self.assertNotIn("<script", body.lower())

    def test_content_security_policy_allows_only_same_origin_images_and_fonts(
        self,
    ) -> None:
        base_url = self._isolated_server()

        with urllib.request.urlopen(base_url + "/style", timeout=5) as response:
            policy = response.headers.get("Content-Security-Policy")

        self.assertEqual(
            policy,
            "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; "
            "font-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'none'",
        )

    def _interactive_server(self, interactive: bool) -> str:
        """Serve a viewer project with one valid view; returns the base URL.

        No invalid view is written here: any validation error empties the
        core project state, which would hide work items from other pages.
        """
        tmp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp_dir, True)
        patcher = unittest.mock.patch.dict(
            "os.environ",
            {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        root = pathlib.Path(tmp_dir)
        _write_viewer_project(root)
        views = root / "project" / "views" / "dependency_maps"
        _write(
            views / "main.md",
            '---\nid: "main"\ntitle: "Main"\nlanes:\n- workstream: "WS-A"\n'
            'phases:\n- id: "one"\n  title: "One"\n  work_items: ["WI-A"]\n'
            "---\nBody.\n",
        )
        httpd = serve.create_http_server(
            serve.ServeConfig(port=0, project_root=root, interactive=interactive)
        )
        host, port = httpd.server_address[:2]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)
        return f"http://{host}:{port}"

    def test_interactive_mode_adds_only_same_origin_scripts(self) -> None:
        static_url = self._interactive_server(False)
        live_url = self._interactive_server(True)
        script = "/static/lrh-interactive.js"
        inline = re.compile(r"<script(?![^>]*\bsrc=)", re.IGNORECASE)

        with urllib.request.urlopen(live_url + "/style", timeout=5) as response:
            live_policy = response.headers["Content-Security-Policy"]
            live_body = response.read().decode("utf-8")
        with urllib.request.urlopen(static_url + "/style", timeout=5) as response:
            static_policy = response.headers["Content-Security-Policy"]
            static_body = response.read().decode("utf-8")

        self.assertEqual(
            live_policy,
            "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; "
            "font-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'none'; script-src 'self'",
        )
        self.assertNotIn("script-src", static_policy)
        self.assertNotIn("unsafe-eval", live_policy)
        head = live_body.split("</head>", 1)[0]
        self.assertIn(f'<script src="{script}" defer></script>', head)
        self.assertTrue(
            head.split("<head>", 1)[1].startswith(
                '<script src="/static/lrh-theme-early.js"></script>'
            ),
            "the early theme script runs before any style",
        )
        self.assertNotIn("<script", static_body)
        for route in _HTML_ROUTES + (
            "/settings",
            "/workbench/prompt?work_item=WI-A",
            "/project/main/work-items/WI-A",
            "/project/main/dependency-maps",
            "/project/main/dependency-maps/main",
            "/project/main/dependency-maps/main?tab=table&item=WI-A",
            "/project/main/dependency-maps/main?tab=blockers",
        ):
            with self.subTest(route=route):
                _s, _t, body = self._read(live_url + route)
                self.assertEqual(body.count("<script"), 2)
                self.assertIsNone(inline.search(body))
        views = pathlib.Path(os.environ["XDG_CONFIG_HOME"]) / "project/views"
        _write(
            views / "dependency_maps" / "broken.md",
            '---\nid: "broken"\ntitle: "Broken"\n---\n',
        )
        with self.assertRaises(urllib.error.HTTPError) as invalid_ctx:
            self._read(live_url + "/project/main/dependency-maps/broken")
        invalid = invalid_ctx.exception.read().decode("utf-8")
        self.assertEqual(invalid_ctx.exception.code, 422)
        self.assertIsNone(inline.search(invalid))
        with urllib.request.urlopen(live_url + script, timeout=5) as response:
            self.assertIn("text/javascript", response.headers["Content-Type"])
        for name in (script, "/static/lrh-theme-early.js"):
            with self.subTest(static=name):
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    self._read(static_url + name)
                self.assertEqual(err_ctx.exception.code, 404)
                # HEAD keeps the 404 but, like every HEAD, sends no body.
                # http.client never reads a HEAD body, so Content-Length is
                # the observable signal that one was written.
                parts = urllib.parse.urlsplit(static_url)
                connection = http.client.HTTPConnection(
                    parts.hostname, parts.port, timeout=5
                )
                self.addCleanup(connection.close)
                connection.request("HEAD", name)
                response = connection.getresponse()
                self.assertEqual(response.status, 404)
                self.assertIsNone(response.getheader("Content-Length"))
        with urllib.request.urlopen(live_url + script, timeout=5) as response:
            self.assertEqual(response.headers["Cache-Control"], "no-cache")

    def test_interactive_with_a_pinned_theme_keeps_the_pin(self) -> None:
        for theme, pinned in (("dark", True), ("system", False)):
            config = serve.ServeConfig(port=0, theme=theme, interactive=True)
            httpd = serve.create_http_server(config)
            host, port = httpd.server_address[:2]
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            self.addCleanup(httpd.shutdown)
            self.addCleanup(httpd.server_close)
            with self.subTest(theme=theme):
                _s, _t, body = self._read(f"http://{host}:{port}/style")
                root = re.search(r"<html[^>]*>", body).group(0)
                self.assertEqual('data-theme="dark"' in root, pinned)
                self.assertIn("data-lrh-theme-slot", body)
                self.assertIn("/static/lrh-interactive.js", body)

    def test_desktop_server_factory_passes_interactive(self) -> None:
        httpd = serve._desktop_server_factory(pathlib.Path("."), interactive=True)
        host, port = httpd.server_address[:2]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)

        with urllib.request.urlopen(f"http://{host}:{port}/style", timeout=5) as resp:
            self.assertIn("script-src 'self'", resp.headers["Content-Security-Policy"])

    def test_static_serves_only_allowlisted_assets(self) -> None:
        base_url = self._isolated_server()

        for name, content_type in (
            ("lrh-icon-64.png", "image/png"),
            ("fonts/montserrat-latin.woff2", "font/woff2"),
            ("fonts/OFL-montserrat.txt", "text/plain"),
            ("icons/LICENSE-lucide.txt", "text/plain"),
        ):
            with self.subTest(name=name):
                with urllib.request.urlopen(
                    f"{base_url}/static/{name}", timeout=5
                ) as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn(content_type, response.headers["Content-Type"])
                    self.assertTrue(response.read())
                head_status, head_type = self._head(f"{base_url}/static/{name}")
                self.assertEqual(head_status, 200)
                self.assertIn(content_type, head_type)
        for name in ("icons/settings.svg", "../serve.py", "tokens.py", ""):
            with self.subTest(name=name):
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    self._read(f"{base_url}/static/{name}")
                self.assertEqual(err_ctx.exception.code, 404)

    def test_settings_page_explains_the_theme_and_licenses(self) -> None:
        base_url = self._isolated_server()

        status, content_type, body = self._read(base_url + "/settings")
        head_status, _head_type = self._head(base_url + "/settings")

        self.assertEqual(status, 200)
        self.assertEqual(head_status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("This server uses the <strong>system</strong> theme", body)
        self.assertIn("lrh serve --theme light", body)
        self.assertIn('href="/static/fonts/OFL-montserrat.txt"', body)
        self.assertIn('href="/static/icons/LICENSE-lucide.txt"', body)

    def test_a_broken_registry_still_serves_framed_pages(self) -> None:
        base_url = self._isolated_server()

        with (
            unittest.mock.patch.object(
                serve.meta_workspace,
                "list_registered_project_loads_in_workspace",
                side_effect=PermissionError("denied"),
            ),
            unittest.mock.patch.object(
                serve.meta_workspace, "resolve_meta_workspace", return_value=object()
            ),
        ):
            status, _type, body = self._read(base_url + "/")

        self.assertEqual(status, 200)
        self.assertIn('<nav class="lrh-sidebar"', body)

    def test_scope_switcher_lists_projects_whose_records_fail_to_load(self) -> None:
        loads = (
            serve.meta_workspace.MetaProjectLoadResult(
                registry_name="good",
                record=serve.meta_workspace.MetaProjectRecord(
                    registry_name="good",
                    short_name="good",
                    display_name="Good Project",
                    project_id=None,
                    repo_locator=None,
                    project_dir=None,
                    setup_state=None,
                ),
            ),
            serve.meta_workspace.MetaProjectLoadResult(
                registry_name="broken", record=None, error="bad toml"
            ),
        )
        with (
            unittest.mock.patch.object(
                serve.meta_workspace, "resolve_meta_workspace", return_value=object()
            ),
            unittest.mock.patch.object(
                serve.meta_workspace,
                "list_registered_project_loads_in_workspace",
                return_value=loads,
            ),
        ):
            projects = serve._frame_projects(serve.ServeConfig())

        self.assertEqual(
            projects,
            (
                serve.frame.Project(selector="good", label="Good Project"),
                serve.frame.Project(selector="broken", label="broken"),
            ),
        )

    def test_frame_and_pinned_theme_combine(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp_dir,
            unittest.mock.patch.dict(
                "os.environ",
                {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
            ),
        ):
            _write_viewer_project(pathlib.Path(tmp_dir))
            _httpd, base_url = self._start_server(pathlib.Path(tmp_dir), theme="dark")
            _status, _type, body = self._read(base_url + "/meta")

        self.assertIn('<html lang="en" data-theme="dark">', body)
        self.assertIn('<nav class="lrh-sidebar"', body)

    def test_item_query_opens_the_drawer(self) -> None:
        base_url = self._isolated_server()

        _status, _type, body = self._read(base_url + "/meta?item=WI-ONE")

        self.assertIn('<aside class="lrh-drawer"', body)
        self.assertIn(">WI-ONE</h2>", body)

    def _dependency_map_server(self) -> tuple[pathlib.Path, str]:
        tmp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp_dir, True)
        patcher = unittest.mock.patch.dict(
            "os.environ",
            {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        root = pathlib.Path(tmp_dir)
        _write_reviewing_workstream_project(root)
        _write(
            root / "project" / "views" / "dependency_maps" / "main.md",
            '---\nid: "main"\ntitle: "Main"\nlanes:\n- workstream: "WS-A"\n'
            'phases:\n- id: "one"\n  title: "One"\n  work_items: ["WI-A"]\n'
            "---\nBody.\n",
        )
        _write(
            root / "project" / "views" / "dependency_maps" / "broken.md",
            '---\nid: "broken"\ntitle: "Broken"\n---\n',
        )
        _httpd, base_url = self._start_server(root)
        return root, base_url

    def test_dependency_map_route_returns_the_snapshot(self) -> None:
        root, base_url = self._dependency_map_server()

        status, content_type, body = self._read(
            base_url + "/api/project/main/dependency-maps/main"
        )
        head_status, _head_type = self._head(
            base_url + "/api/project/main/dependency-maps/main"
        )

        self.assertEqual(status, 200)
        self.assertEqual(head_status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        expected = json.loads(
            dependency_map_snapshot.build_snapshot(root, "main").to_json()
        )
        payload.pop("generated_at")
        expected.pop("generated_at")
        self.assertEqual(payload, expected)
        self.assertEqual({node["id"] for node in payload["nodes"]}, {"WI-A", "WI-B"})

    def test_dependency_map_route_reports_read_errors_as_500(self) -> None:
        _root, base_url = self._dependency_map_server()
        url = base_url + "/api/project/main/dependency-maps/main"

        with unittest.mock.patch.object(
            serve.dependency_map_view,
            "parse_markdown_file",
            side_effect=PermissionError("denied"),
        ):
            with self.assertRaises(urllib.error.HTTPError) as get_ctx:
                self._read(url)
            with self.assertRaises(urllib.error.HTTPError) as head_ctx:
                self._head(url)

        self.assertEqual(get_ctx.exception.code, 500)
        self.assertEqual(head_ctx.exception.code, 500)

    def test_dependency_map_page_renders_in_the_frame(self) -> None:
        _root, base_url = self._dependency_map_server()
        url = base_url + "/project/main/dependency-maps/main"

        status, content_type, body = self._read(url)
        _s, _t, selected = self._read(url + "?item=WI-A")
        _s, _t, table = self._read(url + "?tab=table")
        _s, _t, blockers = self._read(url + "?tab=blockers")
        head_status, _head_type = self._head(url)

        self.assertEqual(status, 200)
        self.assertEqual(head_status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn('<nav class="lrh-sidebar"', body)
        self.assertIn('class="lrh-map"', body)
        self.assertIn("Layout: outline.", body)
        self.assertIn("Dependency maps</span>", body)
        self.assertNotIn("<script", body.lower())
        self.assertEqual(selected.count('<aside class="lrh-drawer"'), 1)
        _s, _t, unknown = self._read(url + "?item=WI-NOPE")
        self.assertNotIn('<aside class="lrh-drawer"', unknown)
        self.assertIn("WI-NOPE is not in this view.", unknown)
        self.assertIn("Not modeled yet", selected)
        self.assertIn('class="lrh-map-table"', table)
        self.assertIn("Nothing in this view is waiting or blocked.", blockers)

    def test_dependency_map_hide_query_collapses_the_server_page(self) -> None:
        _root, base_url = self._dependency_map_server()
        url = base_url + "/project/main/dependency-maps/main"

        every = "done,blocked,in_progress,waiting,unblocked,abandoned,unknown"
        _s, _t, full = self._read(url)
        status, _t, hidden = self._read(url + "?hide=" + every)
        _s, _t, bogus = self._read(url + "?hide=nope")
        _s, _t, table = self._read(url + "?tab=table&hide=done")

        self.assertEqual(status, 200)
        self.assertIn('class="lrh-card', full)
        self.assertNotIn('class="lrh-card', hidden)
        self.assertIn("The filters hide every item in this view.", hidden)
        self.assertIn('<nav class="lrh-filters"', hidden)

        def map_section(page: str) -> str:
            return page.split('<section class="lrh-map-scroll"', 1)[1].split(
                "</section>", 1
            )[0]

        # An unknown state hides nothing.
        self.assertEqual(map_section(bogus), map_section(full))
        self.assertIn('href="?tab=table&amp;item=WI-A&amp;hide=done"', table)

    def test_dependency_map_layout_query_chooses_the_layout(self) -> None:
        _root, base_url = self._dependency_map_server()
        url = base_url + "/project/main/dependency-maps/main"

        _s, _t, grid = self._read(url + "?layout=layered-grid")
        _s, _t, unknown = self._read(url + "?layout=nope")
        _s, _t, table = self._read(url + "?tab=table&layout=layered-grid")

        self.assertIn("Layout: layered-grid.", grid)
        self.assertIn('<span aria-current="true">Grid</span>', grid)
        # An unknown name falls back to the default, the outline.
        self.assertIn("Layout: outline.", unknown)
        # The table's Map tab link keeps the layout.
        self.assertIn('<a href="?layout=layered-grid">Map</a>', table)

    def test_dependency_map_head_agrees_with_get_on_source_errors(self) -> None:
        _root, base_url = self._dependency_map_server()

        with unittest.mock.patch.object(
            dependency_map_snapshot.loader,
            "load_project",
            side_effect=ValueError("bad control file"),
        ):
            for path in (
                "/project/main/dependency-maps/main",
                "/api/project/main/dependency-maps/main",
            ):
                with self.subTest(path=path):
                    with self.assertRaises(urllib.error.HTTPError) as get_ctx:
                        self._read(base_url + path)
                    with self.assertRaises(urllib.error.HTTPError) as head_ctx:
                        self._head(base_url + path)
                    self.assertEqual(get_ctx.exception.code, 500)
                    self.assertEqual(head_ctx.exception.code, 500)

    def test_dependency_map_index_and_errors(self) -> None:
        _root, base_url = self._dependency_map_server()
        base = base_url + "/project/main/dependency-maps"

        _status, _type, index = self._read(base)
        self.assertIn('href="/project/main/dependency-maps/main"', index)
        self.assertIn("Invalid declaration", index)
        for path, code in (("/missing", 404), ("/broken", 422)):
            with self.subTest(path=path):
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    self._read(base + path)
                self.assertEqual(err_ctx.exception.code, code)
                with self.assertRaises(urllib.error.HTTPError) as head_ctx:
                    self._head(base + path)
                self.assertEqual(head_ctx.exception.code, code)
        with self.assertRaises(urllib.error.HTTPError) as err_ctx:
            self._read(base + "/broken")
        page = err_ctx.exception.read().decode("utf-8")
        self.assertIn("invalid view", page)
        self.assertIn("lanes must be a non-empty list", page)

    def test_dependency_map_index_without_views_explains_how_to_add_one(self) -> None:
        base_url = self._isolated_server()

        _status, _type, body = self._read(base_url + "/project/main/dependency-maps")

        self.assertIn("No dependency-map views", body)
        self.assertIn("project/views/dependency_maps/&lt;name&gt;.md", body)

    def test_dependency_map_route_errors(self) -> None:
        _root, base_url = self._dependency_map_server()

        for path, code in (
            ("/api/project/main/dependency-maps/missing", 404),
            ("/api/project/main/dependency-maps/broken", 422),
            ("/api/project/main/dependency-maps/..%2Fx", 422),
            ("/api/project/main/other/main", 404),
            ("/api/project/main", 404),
        ):
            with self.subTest(path=path):
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    self._read(base_url + path)
                self.assertEqual(err_ctx.exception.code, code)
                with self.assertRaises(urllib.error.HTTPError) as head_ctx:
                    self._head(base_url + path)
                self.assertEqual(head_ctx.exception.code, code)

    def _registered_selector_server(self) -> tuple[pathlib.Path, str]:
        """Serve a dependency-map project inside a Meta workspace.

        The workspace registers ``served`` (the served checkout itself) and
        ``remote-only`` (a repo locator with no local checkout).
        """

        root, _base_url = self._dependency_map_server()
        _write_local_meta_workspace(root)
        _write_project_record(root, "served", str(root), display_name="Served")
        _write_project_record(
            root,
            "remote-only",
            "https://example.test/team/remote-only",
            display_name="Remote Only",
        )
        _httpd, base_url = self._start_server(root)
        return root, base_url

    def _read_error(self, url: str, *, head: bool = False) -> tuple[int, str, str]:
        with self.assertRaises(urllib.error.HTTPError) as err_ctx:
            if head:
                self._head(url)
            else:
                self._read(url)
        error = err_ctx.exception
        content_type = error.headers.get("Content-Type", "")
        return error.code, content_type, error.read().decode("utf-8")

    def test_project_routes_refuse_a_registered_project_without_a_checkout(
        self,
    ) -> None:
        _root, base_url = self._registered_selector_server()

        for route in (
            "/project/remote-only/dependency-maps",
            "/project/remote-only/dependency-maps/main",
            "/project/remote-only/work-items/WI-A",
            "/project/remote-only/work-items/WI-A/prompt",
        ):
            with self.subTest(route=route):
                status, content_type, body = self._read_error(base_url + route)
                self.assertEqual(status, 409)
                self.assertIn("text/html", content_type)
                self.assertIn("No local checkout", body)
                self.assertIn("lrh meta set remote-only --local-repo-path PATH", body)
                self.assertIn('<div class="lrh-frame">', body)
                # Never the served project's data under another project's name.
                self.assertNotIn("Alpha", body)
                self.assertNotIn("<h1>Dependency maps</h1>", body)
                self.assertNotIn("<title>Main</title>", body)
        for route in (
            "/project/remote-only/dependency-maps",
            "/project/remote-only/dependency-maps/main",
        ):
            with self.subTest(head=route):
                status, content_type, _body = self._read_error(
                    base_url + route, head=True
                )
                self.assertEqual(status, 409)
                self.assertIn("text/html", content_type)

        api_url = base_url + "/api/project/remote-only/dependency-maps/main"
        status, content_type, body = self._read_error(api_url)
        self.assertEqual(status, 409)
        self.assertIn("application/json", content_type)
        self.assertEqual(
            json.loads(body),
            {
                "error": "no_local_checkout",
                "project": "remote-only",
                "message": (
                    "Project 'remote-only' is registered but has no local "
                    "checkout, so its project files cannot be read."
                ),
                "next_action": "lrh meta set remote-only --local-repo-path PATH",
            },
        )
        self.assertEqual(self._read_error(api_url, head=True)[0], 409)

    def test_project_routes_return_404_for_an_unknown_selector(self) -> None:
        _root, registered_url = self._registered_selector_server()
        _root, unregistered_url = self._dependency_map_server()

        for base_url in (registered_url, unregistered_url):
            for route in (
                "/project/nope/dependency-maps",
                "/project/nope/dependency-maps/main",
                "/project/nope/work-items/WI-A",
                "/project/nope/work-items/WI-A/prompt",
            ):
                with self.subTest(base_url=base_url, route=route):
                    status, content_type, body = self._read_error(base_url + route)
                    self.assertEqual(status, 404)
                    self.assertIn("text/html", content_type)
                    self.assertIn("Project not found", body)
                    self.assertNotIn("lrh meta set", body)
            with self.subTest(base_url=base_url, head="dependency-maps"):
                self.assertEqual(
                    self._read_error(
                        base_url + "/project/nope/dependency-maps/main", head=True
                    )[0],
                    404,
                )
            api_url = base_url + "/api/project/nope/dependency-maps/main"
            status, content_type, body = self._read_error(api_url)
            self.assertEqual(status, 404)
            self.assertIn("application/json", content_type)
            self.assertEqual(json.loads(body)["error"], "project_not_found")
            self.assertIn("'nope'", json.loads(body)["message"])
            self.assertEqual(self._read_error(api_url, head=True)[0], 404)

    def test_main_does_not_fall_back_when_the_registry_cannot_decide(self) -> None:
        root, base_url = self._registered_selector_server()
        _write_project_record(
            root, "main", "https://example.test/team/main", display_name="Main"
        )
        _write_project_record(
            root, "other", "https://example.test/team/other", display_name="Other"
        )
        other_record = root / "projects" / "other" / "project.toml"
        other_record.write_text(
            other_record.read_text(encoding="utf-8").replace(
                'project_id = "proj-other"', 'project_id = "main"'
            ),
            encoding="utf-8",
        )

        status, _content_type, body = self._read_error(
            base_url + "/project/main/dependency-maps/main"
        )
        self.assertEqual(status, 404)
        self.assertIn("ambiguous project selector", body)
        status, _content_type, body = self._read_error(
            base_url + "/api/project/main/dependency-maps/main"
        )
        self.assertEqual(status, 404)
        self.assertIn("ambiguous project selector", json.loads(body)["message"])

        shutil.rmtree(root / "projects" / "main")
        shutil.rmtree(root / "projects" / "other")
        _write(root / "projects" / "broken" / "project.toml", "not = [valid toml\n")
        status, _content_type, body = self._read_error(
            base_url + "/api/project/main/dependency-maps/main"
        )
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body)["error"], "project_not_found")

    def test_project_routes_default_a_record_without_project_dir(self) -> None:
        root, _base_url = self._registered_selector_server()
        alpha = root / "repos" / "alpha"
        _write_viewer_project(alpha)
        _write_project_record(
            root, "alpha", str(alpha), display_name="Alpha", project_dir=None
        )
        _httpd, base_url = self._start_server(root)

        status, _content_type, body = self._read(
            base_url + "/project/alpha/work-items/WI-A"
        )
        self.assertEqual(status, 200)
        self.assertIn("Project: alpha", body)
        status, _content_type, body = self._read(
            base_url + "/project/alpha/dependency-maps"
        )
        self.assertEqual(status, 200)
        self.assertIn("No dependency-map views", body)

    def _alpha_selector_server(self) -> tuple[pathlib.Path, str]:
        """Serve a project whose registry also binds a distinct ``alpha``."""

        root, _base_url = self._registered_selector_server()
        alpha = root / "repos" / "alpha"
        _write_viewer_project(alpha)
        work_item = alpha / "project" / "work_items" / "active" / "WI-A.md"
        work_item.write_text(
            work_item.read_text(encoding="utf-8").replace(
                "- Render prompt previews.", "- Render the alpha-only marker."
            ),
            encoding="utf-8",
        )
        _write_project_record(root, "alpha", str(alpha), display_name="Alpha")
        _httpd, base_url = self._start_server(root)
        return root, base_url

    def test_project_work_item_pages_link_and_download_within_the_project(
        self,
    ) -> None:
        _root, base_url = self._alpha_selector_server()

        _status, _type, detail = self._read(base_url + "/project/alpha/work-items/WI-A")
        self.assertIn('href="/project/alpha/work-items/WI-A/prompt?download=1"', detail)
        self.assertNotIn("/workbench/prompt?work_item=", detail)

        _status, _type, preview = self._read(
            base_url + "/project/alpha/work-items/WI-A/prompt"
        )
        self.assertIn(
            'href="/project/alpha/work-items/WI-A">Back to workbench', preview
        )
        self.assertIn('href="/project/alpha">Back to viewer context', preview)
        self.assertIn(
            'href="/project/alpha/work-items/WI-A/prompt?download=1"', preview
        )
        self.assertNotIn('href="/workbench', preview)

        url = base_url + "/project/alpha/work-items/WI-A/prompt?download=1"
        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("text/markdown", response.headers["Content-Type"])
            self.assertIn("attachment;", response.headers["Content-Disposition"])
        self.assertIn("alpha-only marker", body)
        status, content_type = self._head(url)
        self.assertEqual(status, 200)
        self.assertIn("text/markdown", content_type)

        # The served project's own workbench page keeps its existing links.
        _status, _type, workbench = self._read(
            base_url + "/workbench/prompt?work_item=WI-A"
        )
        self.assertIn('href="/workbench">Back to workbench', workbench)
        self.assertIn('href="/#work-item-WI-A">Back to viewer context', workbench)
        self.assertIn(
            'href="/workbench/prompt?work_item=WI-A&amp;download=1"', workbench
        )
        self.assertNotIn("alpha-only marker", workbench)

    def test_project_routes_refuse_a_missing_bound_checkout(self) -> None:
        root, base_url = self._registered_selector_server()
        missing = root / "repos" / "moved-away"
        _write_project_record(root, "gone", str(missing), display_name="Gone")

        for route in (
            "/project/gone/dependency-maps",
            "/project/gone/dependency-maps/main",
            "/project/gone/work-items",
            "/project/gone/work-items/WI-A",
            "/project/gone/work-items/WI-A/prompt",
        ):
            with self.subTest(route=route):
                status, content_type, body = self._read_error(base_url + route)
                self.assertEqual(status, 409)
                self.assertIn("text/html", content_type)
                self.assertIn("No local checkout", body)
                self.assertIn(html.escape(str(missing)), body)
                self.assertIn("no longer exists", body)
                self.assertIn("lrh meta set gone --local-repo-path PATH", body)
                head_status, head_type, _ = self._read_error(
                    base_url + route, head=True
                )
                self.assertEqual(head_status, 409)
                self.assertIn("text/html", head_type)

        status, content_type, body = self._read_error(
            base_url + "/api/project/gone/dependency-maps/main"
        )
        payload = json.loads(body)
        self.assertEqual(status, 409)
        self.assertIn("application/json", content_type)
        self.assertEqual(payload["error"], "no_local_checkout")
        self.assertIn(str(missing), payload["message"])
        self.assertEqual(
            payload["next_action"], "lrh meta set gone --local-repo-path PATH"
        )
        self.assertNotIn("next_actions", payload)
        status, _content_type, body = self._read_error(
            base_url + "/api/project/gone/work-items"
        )
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["error"], "no_local_checkout")

    def test_work_item_browser_routes_answer_head_like_get(self) -> None:
        _root, base_url = self._alpha_selector_server()

        for route, expected_status, expected_type in (
            ("/project/alpha/work-items", 200, "text/html"),
            ("/project/alpha/work-items?status=active", 200, "text/html"),
            ("/api/project/alpha/work-items", 200, "application/json"),
            ("/api/project/alpha/work-items/", 200, "application/json"),
            ("/project/nope/work-items", 404, "text/html"),
            ("/api/project/nope/work-items", 404, "application/json"),
            ("/project/remote-only/work-items", 409, "text/html"),
            ("/api/project/remote-only/work-items", 409, "application/json"),
        ):
            with self.subTest(route=route):
                if expected_status == 200:
                    get_status, get_type, _ = self._read(base_url + route)
                    head_status, head_type = self._head(base_url + route)
                else:
                    get_status, get_type, _ = self._read_error(base_url + route)
                    head_status, head_type, _ = self._read_error(
                        base_url + route, head=True
                    )
                self.assertEqual(get_status, expected_status)
                self.assertEqual(head_status, expected_status)
                self.assertIn(expected_type, get_type)
                self.assertEqual(head_type, get_type)

        _status, _type, body = self._read(
            base_url + "/api/project/alpha/work-items?status=active&type=deliverable"
        )
        payload = json.loads(body)
        self.assertEqual(payload["project"], "alpha")
        self.assertEqual(
            payload["filters"], {"status": "active", "type": "deliverable"}
        )
        self.assertEqual(
            [item["id"] for group in payload["groups"] for item in group["work_items"]],
            ["WI-A", "WI-B"],
        )
        self.assertEqual(
            payload["groups"][0]["work_items"][0]["detail_url"],
            "/project/alpha/work-items/WI-A",
        )

    def test_work_item_browser_escapes_hostile_query_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)
            hostile = urllib.parse.quote('"><script>alert(1)</script>')

            status, _content_type, body = self._read(
                base_url + f"/project/main/work-items?status={hostile}&type={hostile}"
            )
            _api_status, _api_type, api_body = self._read(
                base_url + f"/api/project/main/work-items?type={hostile}"
            )

        self.assertEqual(status, 200)
        self.assertNotIn("<script>alert", body)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", body)
        self.assertIn("No work item matches", body)
        self.assertEqual(json.loads(api_body)["groups"], [])

    def test_work_item_browser_adds_no_capability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)
            with urllib.request.urlopen(
                base_url + "/project/main/work-items", timeout=5
            ) as response:
                csp = response.headers["Content-Security-Policy"]
                body = response.read().decode("utf-8")
            for route in ("/project/main/work-items", "/api/project/main/work-items"):
                with self.subTest(route=route):
                    request = urllib.request.Request(
                        base_url + route, data=b"", method="POST"
                    )
                    with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                        urllib.request.urlopen(request, timeout=5)
                    self.assertEqual(err_ctx.exception.code, 405)
                    err_ctx.exception.close()
            _status, _type, workbench = self._read(base_url + "/workbench")

        self.assertEqual(csp, serve.content_security_policy(serve.ServeConfig()))
        self.assertIn("form-action 'none'", csp)
        self.assertNotIn("<form", body)
        self.assertNotIn("<script", body)
        self.assertEqual(
            serve._safe_capabilities(),
            {
                "write_routes": False,
                "agent_dispatch": False,
                "branch_mutation": False,
                "pull_request_mutation": False,
                "arbitrary_file_serving": False,
                "external_network_calls": False,
                "packet_generation": False,
                "report_generation": False,
                "meta_dashboard": True,
                "prompt_workbench": True,
                "in_memory_downloads": True,
                "packet_preview": True,
                "report_preview": True,
                "codex_archive_viewer": True,
            },
        )
        self.assertIn('href="/project/main/work-items"', workbench)

    def test_project_routes_explain_a_checkout_without_a_project_directory(
        self,
    ) -> None:
        root, _base_url = self._registered_selector_server()
        cases = {}
        for name, project_dir in (
            ("bare", None),
            ("explicit", "project"),
            ("custom", "control"),
        ):
            repo = root / "repos" / name
            repo.mkdir(parents=True)
            _write_project_record(
                root, name, str(repo), display_name=name, project_dir=project_dir
            )
            # The registry reports resolved paths (/var is /private/var on macOS).
            cases[name] = repo.resolve()
        _httpd, base_url = self._start_server(root)

        for name, repo in cases.items():
            init = f"lrh project init --project-root {repo}"
            repoint = f"lrh meta set {name} --project-dir DIR"
            directory = repo / ("control" if name == "custom" else "project")
            for route in (
                f"/project/{name}/dependency-maps",
                f"/project/{name}/dependency-maps/main",
                f"/project/{name}/work-items",
                f"/project/{name}/work-items/WI-A",
                f"/project/{name}/work-items/WI-A/prompt",
            ):
                with self.subTest(project=name, route=route):
                    status, content_type, body = self._read_error(base_url + route)
                    self.assertEqual(status, 409)
                    self.assertIn("text/html", content_type)
                    self.assertIn("No LRH project directory", body)
                    self.assertIn(html.escape(str(directory)), body)
                    self.assertIn(f"<code>{repoint}</code>", body)
                    if name == "custom":
                        # init alone would still leave <repo>/control missing.
                        self.assertNotIn(f"<code>{init}</code>", body)
                        self.assertIn(
                            html.escape(
                                f"{init} && lrh meta set {name} --project-dir project"
                            ),
                            body,
                        )
                    else:
                        self.assertIn(f"<code>{init}</code>", body)
                    head_status, head_type, _ = self._read_error(
                        base_url + route, head=True
                    )
                    self.assertEqual(head_status, 409)
                    self.assertIn("text/html", head_type)

            with self.subTest(project=name, api=True):
                status, content_type, body = self._read_error(
                    base_url + f"/api/project/{name}/dependency-maps/main"
                )
                payload = json.loads(body)
                self.assertEqual(status, 409)
                self.assertIn("application/json", content_type)
                self.assertEqual(payload["error"], "no_project_directory")
                self.assertIn(str(directory), payload["message"])
                expected = (
                    [repoint, f"{init} && lrh meta set {name} --project-dir project"]
                    if name == "custom"
                    else [init, repoint]
                )
                self.assertEqual(payload["next_actions"], expected)
                self.assertEqual(payload["next_action"], expected[0])

            with self.subTest(project=name, api="work-items"):
                status, _content_type, body = self._read_error(
                    base_url + f"/api/project/{name}/work-items"
                )
                self.assertEqual(status, 409)
                self.assertEqual(json.loads(body)["error"], "no_project_directory")

    def _assert_project_path_unreadable(
        self, base_url: str, name: str, *, expected_actions: list[str], reason: str
    ) -> None:
        for route in (
            f"/project/{name}/dependency-maps",
            f"/project/{name}/dependency-maps/main",
            f"/project/{name}/work-items/WI-A",
            f"/project/{name}/work-items/WI-A/prompt",
        ):
            with self.subTest(project=name, route=route):
                status, content_type, body = self._read_error(base_url + route)
                self.assertEqual(status, 409)
                self.assertIn("text/html", content_type)
                self.assertIn("Project path can&#x27;t be used", body)
                self.assertIn(reason, body)
                for command in expected_actions:
                    self.assertIn(f"<code>{html.escape(command)}</code>", body)
                head_status, head_type, _ = self._read_error(
                    base_url + route, head=True
                )
                self.assertEqual(head_status, 409)
                self.assertIn("text/html", head_type)
        with self.subTest(project=name, api=True):
            status, content_type, body = self._read_error(
                base_url + f"/api/project/{name}/dependency-maps/main"
            )
            payload = json.loads(body)
            self.assertEqual(status, 409)
            self.assertIn("application/json", content_type)
            self.assertEqual(payload["error"], "project_path_unreadable")
            self.assertEqual(payload["next_actions"], expected_actions)
            self.assertIn(reason, payload["message"])

    def test_project_routes_explain_an_explicit_project_dir_symlink_loop(
        self,
    ) -> None:
        root, _base_url = self._registered_selector_server()
        for name, project_dir in (("loopproj", "project"), ("loopctl", "control")):
            repo = root / "repos" / name
            repo.mkdir(parents=True)
            (repo / project_dir).symlink_to(project_dir)
            _write_project_record(
                root, name, str(repo), display_name=name, project_dir=project_dir
            )
        # Without an explicit project_dir the loop stays a missing directory.
        unset = root / "repos" / "loopunset"
        unset.mkdir(parents=True)
        (unset / "project").symlink_to("project")
        _write_project_record(
            root, "loopunset", str(unset), display_name="loopunset", project_dir=None
        )
        _httpd, base_url = self._start_server(root)

        for name in ("loopproj", "loopctl"):
            self._assert_project_path_unreadable(
                base_url,
                name,
                expected_actions=[f"lrh meta set {name} --project-dir DIR"],
                reason="symlink loop",
            )
        status, _content_type, body = self._read_error(
            base_url + "/api/project/loopunset/dependency-maps/main"
        )
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["error"], "no_project_directory")

    def _make_resolve_lenient(self) -> None:
        # From Python 3.13, non-strict Path.resolve() returns a looping path
        # instead of raising RuntimeError. Simulate that on older Pythons so
        # the stat-based ELOOP checks are exercised there too.
        original_resolve = pathlib.Path.resolve

        def lenient_resolve(path: pathlib.Path, strict: bool = False):
            try:
                return original_resolve(path, strict=strict)
            except RuntimeError:
                return pathlib.Path(os.path.abspath(path))

        patcher = unittest.mock.patch.object(pathlib.Path, "resolve", lenient_resolve)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_project_file_fixes_when_resolve_does_not_raise(self) -> None:
        self._make_resolve_lenient()
        self.test_project_routes_offer_only_fixes_that_work_around_a_project_file()

    def test_explicit_project_dir_loop_is_reported_when_resolve_does_not_raise(
        self,
    ) -> None:
        self._make_resolve_lenient()
        root, _base_url = self._registered_selector_server()
        repo = root / "repos" / "loopnew"
        repo.mkdir(parents=True)
        (repo / "project").symlink_to("project")
        _write_project_record(
            root, "loopnew", str(repo), display_name="loopnew", project_dir="project"
        )
        unset = root / "repos" / "loopnewunset"
        unset.mkdir(parents=True)
        (unset / "project").symlink_to("project")
        _write_project_record(
            root,
            "loopnewunset",
            str(unset),
            display_name="loopnewunset",
            project_dir=None,
        )
        _httpd, base_url = self._start_server(root)

        self._assert_project_path_unreadable(
            base_url,
            "loopnew",
            expected_actions=["lrh meta set loopnew --project-dir DIR"],
            # The stat-based branch's wording, not the RuntimeError one's.
            reason="a symlink loop at",
        )
        status, _content_type, body = self._read_error(
            base_url + "/api/project/loopnewunset/dependency-maps/main"
        )
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["error"], "no_project_directory")

    @unittest.skipIf(
        sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
        "permission bits are not enforced for root or on Windows",
    )
    def test_unreadable_project_path_when_path_checks_swallow_errors(self) -> None:
        # On Python 3.14, Path.is_dir() and Path.exists() return False on
        # any OSError, EACCES included, instead of raising. Simulate that on
        # older Pythons so the stat-based fallback is exercised there too.
        original_is_dir = pathlib.Path.is_dir
        original_exists = pathlib.Path.exists

        def lenient(original):
            def check(path: pathlib.Path, *args, **kwargs) -> bool:
                try:
                    return original(path, *args, **kwargs)
                except OSError:
                    return False

            return check

        for name, original in (
            ("is_dir", original_is_dir),
            ("exists", original_exists),
        ):
            patcher = unittest.mock.patch.object(pathlib.Path, name, lenient(original))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.test_project_routes_explain_an_unreadable_project_path()

    @unittest.skipIf(
        sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
        "permission bits are not enforced for root or on Windows",
    )
    def test_project_routes_explain_an_unreadable_project_path(self) -> None:
        root, _base_url = self._registered_selector_server()

        # A checkout with no read or search access.
        locked_repo = root / "repos" / "lockedrepo"
        _write_minimal_project(locked_repo)
        _write_project_record(
            root, "lockedrepo", str(locked_repo), display_name="lockedrepo"
        )
        # The same, for a record without project_dir: Meta does not stat the
        # project directory, so serve's own is_dir() call meets the error.
        locked_unset = root / "repos" / "lockedunset"
        _write_minimal_project(locked_unset)
        _write_project_record(
            root,
            "lockedunset",
            str(locked_unset),
            display_name="lockedunset",
            project_dir=None,
        )
        # A nested project_dir whose middle directory is unreadable, inside a
        # readable checkout: a new checkout path would not help.
        nested = root / "repos" / "nested"
        (nested / "a" / "b").mkdir(parents=True)
        _write_project_record(
            root, "nested", str(nested), display_name="nested", project_dir="a/b"
        )
        # <repo>/project linking into a directory whose parent is unreadable.
        linkpar = root / "repos" / "linkpar"
        linkpar.mkdir(parents=True)
        sealed = root / "sealed"
        (sealed / "inner").mkdir(parents=True)
        (linkpar / "project").symlink_to(sealed / "inner")
        _write_project_record(
            root, "linkpar", str(linkpar), display_name="linkpar", project_dir=None
        )
        # <repo>/project linking to a directory that is itself mode 000, under
        # searchable parents: is_dir() passes, so only an access check sees it.
        target = root / "repos" / "target"
        target.mkdir(parents=True)
        closed = root / "closed-target"
        closed.mkdir()
        (target / "project").symlink_to(closed)
        _write_project_record(
            root, "target", str(target), display_name="target", project_dir=None
        )
        for path in (locked_repo, locked_unset, sealed, closed, nested / "a"):
            os.chmod(path, 0)
            self.addCleanup(os.chmod, path, 0o755)
        _httpd, base_url = self._start_server(root)

        for name in ("lockedrepo", "lockedunset"):
            self._assert_project_path_unreadable(
                base_url,
                name,
                expected_actions=[
                    f"lrh meta set {name} --local-repo-path PATH",
                    f"lrh meta set {name} --project-dir DIR",
                ],
                reason="permission denied",
            )
        for name in ("linkpar", "target", "nested"):
            self._assert_project_path_unreadable(
                base_url,
                name,
                expected_actions=[f"lrh meta set {name} --project-dir DIR"],
                reason="permission denied",
            )

    @unittest.skipIf(
        sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
        "permission bits are not enforced for root or on Windows",
    )
    def test_search_only_checkout_with_readable_project_still_serves(self) -> None:
        root, _base_url = self._registered_selector_server()
        repo = root / "repos" / "searchonly"
        _write_viewer_project(repo)
        _write_project_record(root, "searchonly", str(repo), display_name="S")
        os.chmod(repo, 0o111)
        self.addCleanup(os.chmod, repo, 0o755)
        _httpd, base_url = self._start_server(root)

        for route in (
            "/project/searchonly/dependency-maps",
            "/project/searchonly/work-items/WI-A",
        ):
            with self.subTest(route=route):
                status, _content_type, _body = self._read(base_url + route)
                self.assertEqual(status, 200)

    def test_project_routes_offer_only_fixes_that_work_around_a_project_file(
        self,
    ) -> None:
        root, _base_url = self._registered_selector_server()
        repos = {}
        for name, project_dir, occupant in (
            ("occupied", None, "file"),
            ("blocked", "control", "file"),
            ("ready", "control", "dir"),
            ("dangling", "control", "symlink"),
            ("escaping", "control", "outside"),
            ("looping", None, "loop"),
        ):
            repo = root / "repos" / name
            repo.mkdir(parents=True)
            if occupant == "file":
                (repo / "project").write_text("not a directory\n", encoding="utf-8")
            elif occupant == "symlink":
                (repo / "project").symlink_to(repo / "nowhere")
            elif occupant == "loop":
                (repo / "project").symlink_to("project")
            elif occupant == "outside":
                outside = root / "outside-the-checkout"
                outside.mkdir()
                (repo / "project").symlink_to(outside)
            else:
                (repo / "project").mkdir()
            _write_project_record(
                root, name, str(repo), display_name=name, project_dir=project_dir
            )
            repos[name] = repo.resolve()
        _httpd, base_url = self._start_server(root)

        for name, repo in repos.items():
            init = f"lrh project init --project-root {repo}"
            repoint = f"lrh meta set {name} --project-dir DIR"
            expected = {
                "occupied": [repoint],
                "blocked": [repoint],
                "ready": [repoint, f"lrh meta set {name} --project-dir project"],
                "dangling": [repoint],
                "escaping": [repoint],
                "looping": [repoint],
            }[name]
            with self.subTest(project=name, api=True):
                status, _content_type, body = self._read_error(
                    base_url + f"/api/project/{name}/dependency-maps/main"
                )
                payload = json.loads(body)
                self.assertEqual(status, 409)
                self.assertEqual(payload["error"], "no_project_directory")
                self.assertEqual(payload["next_actions"], expected)
                if name in ("occupied", "looping"):
                    self.assertIn("exists but is not a directory", payload["message"])
                else:
                    self.assertIn("does not exist", payload["message"])
                if name in ("occupied", "blocked", "dangling", "escaping", "looping"):
                    blocker = {
                        "dangling": "a symlink",
                        "escaping": "a symlink that leads outside the checkout",
                        "looping": "a symlink that cannot be resolved",
                    }.get(name, "a file")
                    self.assertIn(
                        f"while {blocker} is there; move it aside",
                        payload["message"],
                    )
            with self.subTest(project=name, page=True):
                status, _content_type, body = self._read_error(
                    base_url + f"/project/{name}/dependency-maps"
                )
                self.assertEqual(status, 409)
                # No offered command may run lrh project init here: a file
                # blocks it, and an existing <repo>/project makes it needless.
                self.assertNotIn(html.escape(init), body)
                for command in expected:
                    self.assertIn(f"<code>{html.escape(command)}</code>", body)

    def test_project_directory_without_views_still_lists_no_views(self) -> None:
        root, _base_url = self._registered_selector_server()
        repo = root / "repos" / "plain"
        _write_minimal_project(repo)
        _write_project_record(root, "plain", str(repo), display_name="Plain")
        _httpd, base_url = self._start_server(root)

        status, _content_type, body = self._read(
            base_url + "/project/plain/dependency-maps"
        )
        self.assertEqual(status, 200)
        self.assertIn("No dependency-map views", body)
        self.assertNotIn("No LRH project directory", body)

    def test_project_work_item_routes_answer_head_like_get(self) -> None:
        _root, base_url = self._alpha_selector_server()

        for route, expected_status, expected_type in (
            ("/project/alpha/work-items/WI-A", 200, "text/html"),
            ("/project/alpha/work-items/WI-A/prompt", 200, "text/html"),
            ("/project/alpha/work-items/WI-NOPE", 404, "application/json"),
            ("/project/alpha/work-items/WI-NOPE/prompt", 404, "application/json"),
            ("/project/nope/work-items/WI-A", 404, "text/html"),
            ("/project/nope/work-items/WI-A/prompt", 404, "text/html"),
            ("/project/remote-only/work-items/WI-A", 409, "text/html"),
            ("/project/remote-only/work-items/WI-A/prompt", 409, "text/html"),
        ):
            with self.subTest(route=route):
                if expected_status == 200:
                    get_status, get_type, _ = self._read(base_url + route)
                    head_status, head_type = self._head(base_url + route)
                else:
                    get_status, get_type, _ = self._read_error(base_url + route)
                    head_status, head_type, _ = self._read_error(
                        base_url + route, head=True
                    )
                self.assertEqual(get_status, expected_status)
                self.assertEqual(head_status, expected_status)
                self.assertIn(expected_type, get_type)
                self.assertEqual(head_type, get_type)

    def test_project_routes_serve_the_served_projects_own_selectors(self) -> None:
        _root, base_url = self._registered_selector_server()

        for selector in ("served", "proj-served", "main"):
            for route, expected in (
                (
                    f"/project/{selector}/dependency-maps",
                    f'href="/project/{selector}/dependency-maps/main"',
                ),
                (f"/project/{selector}/dependency-maps/main", "<title>Main</title>"),
                (f"/project/{selector}/work-items/WI-A", f"Project: {selector}"),
                (f"/project/{selector}/work-items/WI-A/prompt", "prompt: WI-A"),
                (f"/project/{selector}/work-items", "/work-items/WI-A"),
                (
                    f"/api/project/{selector}/dependency-maps/main",
                    '"view_id": "main"',
                ),
            ):
                with self.subTest(route=route):
                    status, _content_type, body = self._read(base_url + route)
                    self.assertEqual(status, 200)
                    self.assertIn(expected, body)
            with self.subTest(head=selector):
                status, _content_type = self._head(
                    base_url + f"/project/{selector}/dependency-maps/main"
                )
                self.assertEqual(status, 200)

    def test_serve_pages_inline_the_shared_token_file(self) -> None:
        _httpd, base_url = self._start_server()

        _status, _content_type, body = self._read(base_url + "/meta/project")

        self.assertIn(tokens.token_css(), body)

    def test_index_health_and_status_routes_are_read_only_viewer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            index_status, index_type, index_body = self._read(base_url + "/")
            health_status, health_type, health_body = self._read(base_url + "/health")
            api_status, api_type, api_body = self._read(base_url + "/api/status")

        self.assertEqual(index_status, 200)
        self.assertIn("text/html", index_type)
        self.assertIn("Safe-default read-only project viewer", index_body)
        self.assertIn('class="lrh-app-shell"', index_body)
        self.assertIn('id="system-overview"', index_body)
        self.assertIn('class="lrh-status-badge lrh-status-badge--stable"', index_body)
        self.assertIn("Evidence summary", index_body)
        self.assertIn("Observed run/test evidence is not yet available", index_body)
        self.assertIn("Leaves flagged execution-ready", index_body)
        self.assertIn("does not", index_body)
        self.assertEqual(health_status, 200)
        self.assertIn("application/json", health_type)
        self.assertEqual(json.loads(health_body), {"status": "ok"})
        self.assertEqual(api_status, 200)
        self.assertIn("application/json", api_type)
        payload = json.loads(api_body)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(
            payload["routes"],
            [
                "/",
                "/workbench",
                "/workbench/prompt",
                "/workbench/run-packet",
                "/workbench/run-report",
                "/conversations/codex",
                "/conversations/codex/<export_id>",
                "/meta",
                "/meta/project",
                "/style",
                "/settings",
                "/static/<asset>",
                "/project/<project_id>",
                "/project/<project_id>/designs/<design_id>",
                "/project/<project_id>/workstreams/<workstream_id>",
                "/project/<project_id>/work-items/<work_item_id>",
                "/project/<project_id>/dependency-maps",
                "/project/<project_id>/dependency-maps/<view>",
                "/project/<project_id>/work-items/<work_item_id>/prompt",
                "/health",
                "/api/status",
                "/api/project",
                "/api/project/<project_id>/dependency-maps/<view>",
                "/api/workbench",
                "/api/conversations/codex",
                "/api/conversations/codex/<export_id>",
                "/api/meta",
                "/api/workbench/prompt",
                "/api/workbench/run-packet",
                "/api/workbench/run-report",
            ],
        )
        self.assertFalse(payload["capabilities"]["write_routes"])
        self.assertFalse(payload["capabilities"]["packet_generation"])
        self.assertTrue(payload["capabilities"]["codex_archive_viewer"])
        self.assertEqual(payload["port"], _httpd.server_address[1])
        self.assertNotEqual(payload["port"], 0)

    def test_codex_archive_api_lists_only_configured_exports_without_text(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            outside = root / "outside"
            _write_viewer_project(root)
            _write_codex_export(
                archive / "session-one.md",
                root / "session-one.txt",
                "User: hello\nAssistant: hello back\n",
            )
            _write_codex_export(
                outside / "outside.md",
                root / "outside.txt",
                "User: not configured\n",
            )
            _httpd, base_url = self._start_server(
                root, codex_archive_roots=(pathlib.Path("private/codex"),)
            )

            status, content_type, body = self._read(
                base_url + "/api/conversations/codex"
            )

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        self.assertEqual(
            payload["mode"], "safe-default-codex-conversation-archive-viewer"
        )
        self.assertEqual(payload["configured_root_count"], 1)
        self.assertEqual(payload["roots"][0]["name"], "codex")
        self.assertEqual(payload["roots"][0]["export_count"], 1)
        self.assertEqual(len(payload["exports"]), 1)
        export = payload["exports"][0]
        self.assertEqual(export["relative_path"], "session-one.md")
        self.assertTrue(export["valid"])
        self.assertEqual(export["privacy"], "private")
        self.assertNotIn("hello back", body)
        self.assertNotIn("not configured", body)

    def test_codex_archive_detail_renders_escaped_inert_transcript(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            _write_viewer_project(root)
            _write_codex_export(
                archive / "danger.md",
                root / "danger.txt",
                'User: <script>alert("x")</script>\n',
            )
            _httpd, base_url = self._start_server(root, codex_archive_roots=(archive,))
            _list_status, _list_type, list_body = self._read(
                base_url + "/api/conversations/codex"
            )
            export_id = json.loads(list_body)["exports"][0]["id"]

            status, content_type, body = self._read(
                base_url + f"/conversations/codex/{export_id}"
            )
            api_status, api_type, api_body = self._read(
                base_url + f"/api/conversations/codex/{export_id}"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", body)
        self.assertNotIn('<script>alert("x")</script>', body)
        self.assertEqual(api_status, 200)
        self.assertIn("application/json", api_type)
        self.assertTrue(json.loads(api_body)["transcript_body_available"])
        self.assertNotIn("alert", api_body)

    def test_codex_archive_api_detail_inspects_only_matching_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            first_export = archive / "a.md"
            second_export = archive / "b.md"
            _write_viewer_project(root)
            _write_codex_export(first_export, root / "a.txt", "User: first\n")
            _write_codex_export(second_export, root / "b.txt", "User: second\n")
            _httpd, base_url = self._start_server(root, codex_archive_roots=(archive,))
            _list_status, _list_type, list_body = self._read(
                base_url + "/api/conversations/codex"
            )
            exports = json.loads(list_body)["exports"]
            first_id = next(
                export["id"] for export in exports if export["relative_path"] == "a.md"
            )

            with unittest.mock.patch.object(
                serve.export_inspector,
                "inspect_export",
                wraps=serve.export_inspector.inspect_export,
            ) as inspect_mock:
                status, _content_type, _body = self._read(
                    base_url + f"/api/conversations/codex/{first_id}"
                )

        self.assertEqual(status, 200)
        self.assertEqual(inspect_mock.call_count, 1)
        self.assertEqual(inspect_mock.call_args.args[0], first_export.resolve())

    def test_codex_archive_detail_head_does_not_read_transcript_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            _write_viewer_project(root)
            _write_codex_export(archive / "head.md", root / "head.txt", "User: head\n")
            _httpd, base_url = self._start_server(root, codex_archive_roots=(archive,))
            _list_status, _list_type, list_body = self._read(
                base_url + "/api/conversations/codex"
            )
            export_id = json.loads(list_body)["exports"][0]["id"]

            with unittest.mock.patch.object(
                serve.export_inspector,
                "read_export_transcript_body",
                side_effect=AssertionError("HEAD must not read transcript body"),
            ):
                status, content_type = self._head(
                    base_url + f"/conversations/codex/{export_id}"
                )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)

    def test_codex_archive_routes_do_not_browse_unconfigured_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            unconfigured = root / "private" / "codex" / "hidden.md"
            _write_codex_export(
                unconfigured,
                root / "hidden.txt",
                "User: should stay hidden\n",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(
                base_url + "/api/conversations/codex"
            )
            with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                urllib.request.urlopen(
                    base_url + "/conversations/codex/not-a-real-id",
                    timeout=5,
                )

        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["configured_root_count"], 0)
        self.assertEqual(payload["exports"], [])
        self.assertNotIn("should stay hidden", body)
        self.assertEqual(err_ctx.exception.code, 404)

    def test_codex_archive_detail_rejects_invalid_exports_without_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            _write_viewer_project(root)
            _write(
                archive / "note.md",
                "---\ntitle: not a codex export\n---\nUser: do not render\n",
            )
            _httpd, base_url = self._start_server(root, codex_archive_roots=(archive,))
            _list_status, _list_type, list_body = self._read(
                base_url + "/api/conversations/codex"
            )
            payload = json.loads(list_body)
            export_id = payload["exports"][0]["id"]

            with self.assertRaises(urllib.error.HTTPError) as detail_ctx:
                urllib.request.urlopen(
                    base_url + f"/conversations/codex/{export_id}",
                    timeout=5,
                )

        self.assertFalse(payload["exports"][0]["valid"])
        self.assertIn("manifest", payload["exports"][0]["errors"][0])
        self.assertNotIn("note.md", payload["exports"][0]["errors"][0])
        self.assertEqual(detail_ctx.exception.code, 404)
        body = detail_ctx.exception.read().decode("utf-8")
        self.assertNotIn("do not render", body)
        self.assertEqual(
            json.loads(body),
            {"error": "not_found", "message": "Codex export is not valid"},
        )

    def test_codex_archive_metadata_redacts_invalid_manifest_details(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            archive = root / "private" / "codex"
            _write_viewer_project(root)
            _write(
                archive / "sensitive.md",
                "---\nkind: SECRET_TOKEN_VALUE\n---\nUser: do not list\n",
            )
            _httpd, base_url = self._start_server(root, codex_archive_roots=(archive,))

            _status, _content_type, body = self._read(
                base_url + "/api/conversations/codex"
            )
            payload = json.loads(body)

        self.assertFalse(payload["exports"][0]["valid"])
        self.assertEqual(payload["exports"][0]["errors"], ["manifest"])
        self.assertNotIn("SECRET_TOKEN_VALUE", body)
        self.assertNotIn("do not list", body)

    def test_repeat_requests_reuse_cached_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)
            real = serve.core_state.control_validator.validate_project
            calls: list[object] = []

            def counting(*args: object, **kwargs: object) -> object:
                calls.append(args)
                return real(*args, **kwargs)

            with unittest.mock.patch.object(
                serve.core_state.control_validator, "validate_project", counting
            ):
                for _ in range(3):
                    self._read(base_url + "/project/main/work-items/WI-B")
                self.assertEqual(len(calls), 1)
                work_item = root / "project" / "work_items" / "active" / "WI-B.md"
                work_item.write_text(work_item.read_text() + "\nMore.\n")
                self._read(base_url + "/project/main/work-items/WI-B")
                self.assertEqual(len(calls), 2)

    def test_cached_dependency_map_follows_edits_and_reads_head_fresh(self) -> None:
        base_url = self._interactive_server(True)
        root = pathlib.Path(os.environ["XDG_CONFIG_HOME"])
        api = base_url + "/api/project/main/dependency-maps/main"
        work_item = root / "project" / "work_items" / "active" / "WI-A.md"

        first = json.loads(self._read(api)[2])
        work_item.write_text(
            work_item.read_text().replace("title: Alpha", "title: Moved")
        )
        head = {"value": "head-one"}
        real_build = serve.dependency_map_snapshot.build_snapshot
        builds: list[str] = []

        def counting_build(*args: object, **kwargs: object) -> object:
            builds.append("build")
            return real_build(*args, **kwargs)

        later = datetime.datetime(2030, 1, 2, 3, 4, 5, tzinfo=datetime.UTC)

        class _LaterDateTime(datetime.datetime):
            @classmethod
            def now(cls, tz: datetime.tzinfo | None = None) -> datetime.datetime:
                return later if tz is not None else later.replace(tzinfo=None)

        # Only serve's clock moves; the snapshot build keeps the real one.
        later_clock = types.SimpleNamespace(**vars(datetime))
        later_clock.datetime = _LaterDateTime

        with (
            unittest.mock.patch.object(
                serve.dependency_map_snapshot,
                "project_identity",
                lambda repo_root: serve.dependency_map_snapshot.ProjectIdentity(
                    name=repo_root.name, checkout_id="local:test", head=head["value"]
                ),
            ),
            unittest.mock.patch.object(
                serve.dependency_map_snapshot, "build_snapshot", counting_build
            ),
        ):
            second = json.loads(self._read(api)[2])
            head["value"] = "head-two"
            with unittest.mock.patch.object(serve, "datetime", later_clock):
                third = json.loads(self._read(api)[2])

        titles = {node["id"]: node["title"] for node in second["nodes"]}
        self.assertNotEqual(first["source_fingerprint"], second["source_fingerprint"])
        self.assertEqual(titles["WI-A"], "Moved")
        self.assertEqual(builds, ["build"], "the third request is a cache hit")
        # A cache hit is stamped with the time it is served, like a fresh build.
        self.assertEqual(third["generated_at"], "2030-01-02T03:04:05+00:00")
        self.assertNotEqual(second["generated_at"], third["generated_at"])
        self.assertEqual(
            (second["project"]["head"], third["project"]["head"]),
            ("head-one", "head-two"),
        )

    def test_warm_up_fills_the_cache_for_pages_and_maps(self) -> None:
        base_url = self._interactive_server(True)
        root = pathlib.Path(os.environ["XDG_CONFIG_HOME"])
        validations: list[object] = []
        builds: list[object] = []
        loads: list[object] = []
        real_validate = serve.core_state.control_validator.validate_project
        real_build = serve.dependency_map_snapshot.build_snapshot
        real_load = serve.control_loader.load_project

        result = serve.warm_caches(serve.ServeConfig(project_root=root))
        with (
            unittest.mock.patch.object(
                serve.core_state.control_validator,
                "validate_project",
                lambda *a, **k: validations.append(a) or real_validate(*a, **k),
            ),
            unittest.mock.patch.object(
                serve.dependency_map_snapshot,
                "build_snapshot",
                lambda *a, **k: builds.append(a) or real_build(*a, **k),
            ),
            unittest.mock.patch.object(
                serve.control_loader,
                "load_project",
                lambda *a, **k: loads.append(a) or real_load(*a, **k),
            ),
        ):
            self._read(base_url + "/project/main/work-items/WI-A")
            self._read(base_url + "/project/main/dependency-maps/main")
            # Project, design, and workstream pages read this entry; they
            # need a registered project, so it is read directly here.
            serve._load_project(root)

        self.assertEqual(result, serve.WarmupResult(projects=1, failures=()))
        self.assertEqual((validations, builds, loads), ([], [], []), "all warmed")

    def test_warm_up_reports_each_failed_view(self) -> None:
        self._interactive_server(True)
        root = pathlib.Path(os.environ["XDG_CONFIG_HOME"])
        _write(
            root / "project" / "views" / "dependency_maps" / "broken.md",
            '---\nid: "broken"\ntitle: "Broken"\n---\n',
        )

        with testing_support.capture_output() as captured:
            thread = serve.start_cache_warmup(serve.ServeConfig(project_root=root))
            thread.join(30)

        self.assertFalse(thread.is_alive())
        stderr = captured.stderr.getvalue()
        self.assertIn("lrh serve: cache warm-up skipped ", stderr)
        self.assertIn("broken.md: ViewDeclarationError", stderr)
        self.assertIn("project(s) in ", stderr)
        self.assertIn(", 1 item(s) failed", stderr)

    def test_a_project_reached_two_ways_is_one_control_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir) / "real"
            _write_viewer_project(root)
            link = pathlib.Path(tmp_dir) / "linked"
            link.mkdir()
            (link / "project").symlink_to(root / "project", target_is_directory=True)

            keys = {
                serve._control_dir_key(root),
                serve._control_dir_key(root / "project"),
                serve._control_dir_key(link),
            }

        self.assertEqual(len(keys), 1)
        self.assertNotIn(None, keys)

    def test_a_directory_without_project_files_warms_nothing_and_reports_nothing(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            with unittest.mock.patch.dict(
                "os.environ",
                {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
            ):
                result = serve.warm_caches(
                    serve.ServeConfig(project_root=pathlib.Path(tmp_dir))
                )

        self.assertEqual(result, serve.WarmupResult(projects=0, failures=()))

    def test_warm_up_messages_are_kept_to_one_short_line(self) -> None:
        self.assertEqual(serve._short("x" * 10), "x" * 10)
        self.assertEqual(len(serve._short("y" * 5000)), serve._WARMUP_MESSAGE_LIMIT)
        self.assertTrue(serve._short("y" * 5000).endswith("…"))

    def test_warm_up_failures_go_to_stderr_and_never_raise(self) -> None:
        with (
            unittest.mock.patch.object(
                serve, "warm_caches", side_effect=RuntimeError("disk gone")
            ),
            testing_support.capture_output() as captured,
        ):
            thread = serve.start_cache_warmup(serve.ServeConfig())
            thread.join(5)

        self.assertTrue(thread.daemon)
        self.assertFalse(thread.is_alive())
        self.assertIn(
            "lrh serve: cache warm-up failed: disk gone", captured.stderr.getvalue()
        )

    def test_cached_pages_show_control_file_edits_on_the_next_request(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)
            work_item = root / "project" / "work_items" / "active" / "WI-B.md"

            _s, _t, before = self._read(base_url + "/project/main/work-items/WI-B")
            _s, _t, again = self._read(base_url + "/project/main/work-items/WI-B")
            work_item.write_text(
                work_item.read_text().replace("title: Beta", "title: Renamed beta")
            )
            _s, _t, after = self._read(base_url + "/project/main/work-items/WI-B")

        self.assertIn("Beta", before)
        self.assertEqual(again, before.replace(*_rendered_times(before, again)))
        self.assertNotIn("Renamed beta", before)
        self.assertIn("Renamed beta", after)

    def test_project_api_returns_read_only_project_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/api/project")

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        self.assertEqual(payload["mode"], "safe-default-read-only-viewer")
        self.assertEqual(payload["project"]["name"], root.name)
        self.assertEqual(payload["validation"]["status"], "valid")
        self.assertEqual(payload["current_focus"]["id"], "FOCUS-1")
        self.assertEqual(payload["workstreams"]["by_status"], {"active": 1})
        self.assertEqual(
            [item["id"] for item in payload["active_workstreams"]], ["WS-A"]
        )
        self.assertEqual(payload["work_items"]["by_status"], {"active": 2})
        self.assertEqual(payload["work_items"]["by_type"], {"deliverable": 2})
        self.assertEqual(
            [item["id"] for item in payload["work_items"]["items"]], ["WI-A", "WI-B"]
        )
        self.assertEqual(payload["planning"]["active_leaf_ids"], ["WI-A", "WI-B"])
        self.assertEqual(payload["execution"]["ready_count"], 1)
        self.assertEqual(payload["execution"]["ready_work_items"][0]["id"], "WI-A")
        self.assertEqual(
            payload["execution"]["ready_work_items"][0]["run_packet"]["surface"],
            "lrh request run-packet-from-work-item",
        )
        self.assertFalse(payload["capabilities"]["agent_dispatch"])
        self.assertFalse(payload["capabilities"]["external_network_calls"])

    def test_project_api_active_leaves_include_unlinked_work_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            active_dir = root / "project" / "work_items" / "active"
            unlinked = (active_dir / "WI-A.md").read_text(encoding="utf-8")
            unlinked = unlinked.replace("id: WI-A", "id: WI-C").replace(
                "related_focus:\n  - FOCUS-1\n", ""
            )
            _write(active_dir / "WI-C.md", unlinked)

            payload = serve.project_viewer_payload(serve.ServeConfig(project_root=root))

        self.assertEqual(payload["validation"]["status"], "valid")
        leaf_ids = [item["id"] for item in payload["planning"]["active_leaves"]]
        self.assertEqual(leaf_ids, ["WI-A", "WI-B", "WI-C"])
        self.assertEqual(payload["planning"]["active_leaf_ids"], leaf_ids)
        self.assertEqual(payload["execution"]["active_leaf_count"], 3)
        self.assertEqual(
            [item["id"] for item in payload["execution"]["ready_work_items"]],
            ["WI-A", "WI-C"],
        )

    def test_project_api_reports_validation_warnings_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root, unknown_contributor=True)

            warning_payload = serve.project_viewer_payload(
                serve.ServeConfig(project_root=root)
            )

            _write_viewer_project(root, duplicate_work_item=True)
            error_payload = serve.project_viewer_payload(
                serve.ServeConfig(project_root=root)
            )

        self.assertEqual(warning_payload["validation"]["status"], "valid")
        self.assertEqual(warning_payload["validation"]["warning_count"], 1)
        self.assertIn(
            "FOCUS_UNKNOWN_ACTIVE_CONTRIBUTOR",
            [diagnostic["code"] for diagnostic in warning_payload["diagnostics"]],
        )
        self.assertEqual(error_payload["validation"]["status"], "error")
        self.assertGreaterEqual(error_payload["validation"]["error_count"], 1)
        self.assertEqual(error_payload["work_items"]["total"], 0)

    def test_project_api_handles_no_workstreams_or_ready_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_minimal_project(root)

            payload = serve.project_viewer_payload(serve.ServeConfig(project_root=root))

        self.assertEqual(payload["validation"]["status"], "valid")
        self.assertEqual(
            payload["workstreams"], {"total": 0, "by_status": {}, "items": []}
        )
        self.assertEqual(payload["active_workstreams"], [])
        self.assertEqual(payload["planning"]["active_leaf_ids"], [])
        self.assertEqual(payload["execution"]["ready_work_items"], [])
        self.assertEqual(payload["execution"]["ready_count"], 0)

    def test_workbench_html_uses_semantic_read_only_regions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/workbench")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn('class="lrh-page-header"', body)
        self.assertIn('class="lrh-guardrail-callout"', body)
        self.assertIn("Renderable work items", body)
        self.assertIn("Preview run packet", body)
        self.assertIn("does not execute prompts", body)

    def test_workbench_api_lists_deterministic_preview_actions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/api/workbench")

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        self.assertEqual(payload["mode"], "safe-default-prompt-packet-report-workbench")
        self.assertEqual(
            [item["id"] for item in payload["work_items"]], ["WI-A", "WI-B"]
        )
        first = payload["work_items"][0]
        self.assertEqual(
            first["prompt_preview_url"], "/workbench/prompt?work_item=WI-A"
        )
        self.assertEqual(
            first["packet_preview_url"], "/workbench/run-packet?work_item=WI-A"
        )
        self.assertEqual(
            first["report_preview_url"], "/workbench/run-report?work_item=WI-A"
        )
        self.assertTrue(first["execution_ready"])
        self.assertIn("no agent dispatch or backend execution", payload["safety"])
        self.assertFalse(payload["capabilities"]["write_routes"])
        self.assertFalse(payload["capabilities"]["branch_mutation"])

    def test_workbench_prompt_preview_route_uses_prompt_renderer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/api/workbench/prompt?work_item=WI-A"
            )

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        self.assertEqual(payload["kind"], "prompt")
        self.assertEqual(payload["work_item_id"], "WI-A")
        self.assertIn(
            "PROMPT(WI-A:LRH_SERVE_WORKBENCH_PREVIEW)[UNEXECUTED]", payload["markdown"]
        )
        self.assertIn("# ROLE", payload["markdown"])
        self.assertEqual(payload["diagnostics"], [])

    def test_project_work_item_route_shows_readiness_and_prompt_affordances(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/project/main/work-items/WI-A"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("<dt>Execution-ready flag (run packets)</dt><dd>Yes</dd>", body)
        self.assertIn("<dt>Prompt-ready</dt><dd>", body)
        self.assertIn(
            "<dt>Authorization</dt><dd>Not derived: needs your approval", body
        )
        self.assertIn("Validation commands: scripts/test", body)
        self.assertIn("<dt>Run packet (validated)</dt><dd>Passes</dd>", body)
        self.assertIn("<dt>Blocked flag</dt><dd>No</dd>", body)
        self.assertIn("<button >Copy generated prompt</button></li>", body)
        self.assertNotIn("Readiness state", body)
        self.assertIn("Preview generated prompt", body)
        self.assertIn("Equivalent CLI:", body)

    def test_project_work_item_route_names_each_readiness_check(self) -> None:
        # WI-B declares no run-packet fields: it is not "not ready", its
        # execution readiness is simply not declared.
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(
                base_url + "/project/main/work-items/WI-B"
            )

        self.assertEqual(status, 200)
        self.assertIn(
            "<dt>Execution-ready flag (run packets)</dt><dd>Not declared</dd>", body
        )
        for field in ("Validation commands", "Allowed paths", "Forbidden paths"):
            self.assertIn(f"<p>{field}: not declared</p>", body)
        # An ordinary work-item field, so WI-B's empty list reads "none".
        self.assertIn("<p>Required evidence: none</p>", body)
        self.assertNotIn("not ready", body.lower())
        # Prompt readiness is the map's check, with its reasons when No.
        self.assertIn(
            "<dt>Prompt-ready</dt><dd>No<ul><li>missing Scope section</li>", body
        )
        # Generation would reject an undeclared item, so Copy stays off.
        self.assertIn("<dt>Run packet (validated)</dt><dd>Not declared</dd>", body)
        self.assertIn(
            "<button disabled>Copy generated prompt</button> (available once the "
            "run packet passes)",
            body,
        )

    def test_project_work_item_page_matches_each_check(self) -> None:
        resolved = """---
id: WI-DONE
title: Done
type: deliverable
status: resolved
blocked: false
blocked_reason: null
resolution: "Finished."
related_focus:
  - FOCUS-1
---
Body.
"""
        evidence_only = """---
id: WI-EVIDENCE
title: Evidence <only>
type: deliverable
status: proposed
blocked: false
blocked_reason: null
resolution: null
related_focus:
  - FOCUS-1
required_evidence:
  - test_output
---
Body.
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            work_items = root / "project" / "work_items"
            _write(work_items / "resolved" / "WI-DONE.md", resolved)
            _write(work_items / "proposed" / "WI-EVIDENCE.md", evidence_only)
            _httpd, base_url = self._start_server(root)

            pages = {
                item: self._read(base_url + f"/project/main/work-items/{item}")[2]
                for item in ("WI-A", "WI-DONE", "WI-EVIDENCE")
            }
            expected = work_item_prompt_core.evaluate_prompt_readiness(
                work_item_prompt_core.parse_work_item_markdown(
                    root / "project" / "work_items" / "active" / "WI-A.md"
                )
            )

        # The same check as lrh work-items readiness and the map.
        self.assertIn(
            "<dt>Prompt-ready</dt><dd>" + ("Yes" if expected.is_ready else "No"),
            pages["WI-A"],
        )
        # Closed work, as the map's drawer says.
        self.assertIn(
            "<dt>Prompt-ready</dt><dd>Not applicable (closed)</dd>", pages["WI-DONE"]
        )
        # required_evidence is an ordinary field, not a run-packet opt-in.
        evidence = pages["WI-EVIDENCE"]
        self.assertIn(
            "<dt>Execution-ready flag (run packets)</dt><dd>Not declared</dd>", evidence
        )
        self.assertIn("<p>Required evidence: test_output</p>", evidence)
        self.assertIn("<p>Validation commands: not declared</p>", evidence)
        self.assertNotIn("Evidence <only>", evidence)

    def test_project_work_item_page_validates_the_run_packet_like_generation(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            work_items = root / "project" / "work_items"
            ready = (work_items / "active" / "WI-A.md").read_text(encoding="utf-8")
            # Valid run-packet fields, flagged blocked: generation ignores the
            # flag, so the packet passes and the page reports the flag itself.
            _write(
                work_items / "active" / "WI-HELD.md",
                ready.replace("id: WI-A", "id: WI-HELD", 1).replace(
                    "blocked: false\nblocked_reason: null",
                    "blocked: true\nblocked_reason: waiting on <ops>",
                    1,
                ),
            )
            _httpd, base_url = self._start_server(root)

            pages = {
                item: self._read(base_url + f"/project/main/work-items/{item}")[2]
                for item in ("WI-A", "WI-B", "WI-HELD")
            }
            generation = {
                item: run_packet.render_run_packet_from_work_item(
                    next(work_items.glob(f"*/{item}.md"))
                ).diagnostics
                for item in pages
            }

        # Copy is enabled exactly when generation succeeds.
        for item, page in pages.items():
            with self.subTest(item=item):
                enabled = "<button >Copy generated prompt</button>" in page
                self.assertEqual(enabled, generation[item] == ())

        held = pages["WI-HELD"]
        self.assertIn("<dt>Blocked flag</dt><dd>Yes: waiting on &lt;ops&gt;</dd>", held)
        # A set blocked flag never reads as the execution-ready flag being off.
        self.assertIn("<dt>Execution-ready flag (run packets)</dt><dd>Yes</dd>", held)
        self.assertIn("<dt>Run packet (validated)</dt><dd>Passes</dd>", held)
        self.assertNotIn("the work item is blocked", held)

    def test_run_packet_row_lists_generation_errors_when_it_fails(self) -> None:
        # lrh validate rejects a project whose run-packet fields fail, and such
        # a project loads with no work items, so the page cannot reach this
        # case today; the row still reports generation's own errors.
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = pathlib.Path(tmp_dir) / "WI-FLAG.md"
            _write(
                path,
                "---\nid: WI-FLAG\ntitle: Flag only\ntype: deliverable\n"
                "status: proposed\nexecution_ready: true\n---\nBody.\n",
            )
            text, passes = serve._run_packet_validation_text(path, declared=True)
            diagnostics = run_packet.render_run_packet_from_work_item(path).diagnostics

        self.assertFalse(passes)
        self.assertNotEqual(diagnostics, ())
        self.assertTrue(text.startswith("Fails<ul>"))
        for diagnostic in diagnostics:
            self.assertIn(f"<li>{html.escape(diagnostic.message)}</li>", text)
        self.assertEqual(
            serve._run_packet_validation_text(path, declared=False),
            ("Not declared", False),
        )

    def test_project_work_item_prompt_route_renders_escaped_prompt_preview(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/project/main/work-items/WI-A/prompt"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Copy-friendly Markdown", body)
        self.assertIn("<textarea", body)

    def test_project_work_item_route_uses_selected_registered_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/project/alpha/work-items/WI-A"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Project: alpha", body)
        self.assertIn("<dt>Execution-ready flag (run packets)</dt><dd>Yes</dd>", body)

    def test_project_work_item_prompt_route_uses_selected_registered_project(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/project/alpha/work-items/WI-A/prompt"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("prompt: WI-A", body)
        self.assertIn("Copy-friendly Markdown", body)

    def test_workbench_run_packet_preview_reports_missing_readiness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(
                base_url + "/api/workbench/run-packet?work_item=WI-B"
            )

        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["kind"], "run-packet")
        self.assertIn("# Dry-Run Run Packet Review Required", payload["markdown"])
        self.assertIn("execution_ready must be true", payload["markdown"])
        self.assertTrue(payload["diagnostics"])

    def test_workbench_run_report_preview_route_uses_report_renderer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(
                base_url + "/api/workbench/run-report?work_item=WI-A"
            )

        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["kind"], "run-report")
        self.assertIn("# Run Report: WI-A", payload["markdown"])
        self.assertIn("requires-human-review", payload["markdown"])
        self.assertIn("does not execute work", payload["markdown"])

    def test_workbench_artifact_html_labels_preview_as_not_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/workbench/run-packet?work_item=WI-A"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn('class="lrh-workbench-artifact"', body)
        self.assertIn("Copy-friendly Markdown", body)
        self.assertIn("unavailable as execution", body)

    def test_workbench_download_is_in_memory_markdown_response(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/workbench/run-packet?work_item=WI-A&download=1"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/markdown", content_type)
        self.assertIn("# Dry-Run Run Packet: WI-A", body)

    def test_project_and_workbench_routes_do_not_mutate_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            tracked_file = root / "project" / "work_items" / "active" / "WI-A.md"
            before = tracked_file.stat().st_mtime_ns
            before_files = sorted(path.relative_to(root) for path in root.rglob("*"))
            _httpd, base_url = self._start_server(root)

            project_status, _content_type, _body = self._read(base_url + "/api/project")
            packet_status, _packet_type, _packet_body = self._read(
                base_url + "/api/workbench/run-packet?work_item=WI-A"
            )
            after = tracked_file.stat().st_mtime_ns
            after_files = sorted(path.relative_to(root) for path in root.rglob("*"))

        self.assertEqual(project_status, 200)
        self.assertEqual(packet_status, 200)
        self.assertEqual(after, before)
        self.assertEqual(after_files, before_files)

    def test_workbench_head_validates_artifact_work_item_query(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            html_status, html_type = self._head(
                base_url + "/workbench/run-packet?work_item=WI-A"
            )
            api_status, api_type = self._head(
                base_url + "/api/workbench/prompt?work_item=WI-A"
            )

            with self.assertRaises(urllib.error.HTTPError) as missing_query_ctx:
                self._head(base_url + "/workbench/run-packet")
            with self.assertRaises(urllib.error.HTTPError) as missing_item_ctx:
                self._head(base_url + "/api/workbench/prompt?work_item=missing")

        self.assertEqual(html_status, 200)
        self.assertIn("text/html", html_type)
        self.assertEqual(api_status, 200)
        self.assertIn("application/json", api_type)
        self.assertEqual(missing_query_ctx.exception.code, 404)
        self.assertEqual(missing_item_ctx.exception.code, 404)

    def test_meta_route_renders_empty_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/meta")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("<title>Statusboard</title>", body)
        self.assertIn("No registered projects", body)
        # Every band is shown even when empty, and Unknown says why it is empty.
        for status in (
            "blocked",
            "needs_attention",
            "active_work",
            "awaiting_review",
            "stable",
            "unknown",
        ):
            with self.subTest(band=status):
                self.assertIn(f'id="band-{status}"', body)
        self.assertEqual(body.count("No projects in this band."), 5)
        self.assertIn("No projects are currently classified as unknown.", body)
        self.assertIn(
            '0<span class="lrh-visually-hidden"> projects</span></span>', body
        )
        self.assertNotIn("<script", body)

    def test_statusboard_shows_bands_first_with_card_facts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root / "repos" / "alpha")
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            _status, _type, body = self._read(base_url + "/meta")
            _status, _type, api = self._read(base_url + "/api/meta")

        payload = json.loads(api)
        lane = next(lane for lane in payload["lanes"] if lane["count"])
        band = body.split(f'id="band-{lane["status"]}"', 1)[1].split("</details>", 1)[0]
        # A band with projects starts open; the empty ones start closed.
        self.assertIn(f'id="band-{lane["status"]}" open>', body)
        self.assertNotIn('id="band-unknown" open', body)
        # Glyph, label, and count: never color alone.
        self.assertIn('class="lrh-band-glyph" aria-hidden="true">', band)
        self.assertIn(f'<span class="lrh-band-label">{lane["label"]}</span>', band)
        self.assertIn('1<span class="lrh-visually-hidden"> project</span>', band)
        self.assertIn(">Alpha</a></h3>", band)
        self.assertIn("<dt>Focus:</dt>", band)
        self.assertIn("<dt>Next:</dt>", band)
        self.assertIn('<span class="lrh-chip">Validation: ', band)
        self.assertIn('<span class="lrh-chip">Read live ', band)
        self.assertIn('<details class="lrh-card-details"><summary>Details', band)
        # The bands come before the explanatory text.
        self.assertLess(body.index('class="lrh-bands"'), body.index("About this view"))
        self.assertRegex(payload["read_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")
        self.assertNotIn("<script", body)

    def test_meta_route_renders_multiple_projects_in_lane_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            beta = root / "repos" / "beta"
            _write_viewer_project(alpha)
            _write_viewer_project(beta)
            _write_local_meta_workspace(root)
            _write_project_record(root, "beta", "repos/beta", display_name="Beta")
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        payload = json.loads(body)
        self.assertEqual(
            [lane["label"] for lane in payload["lanes"]],
            [
                "Blocked",
                "Needs attention",
                "Active work",
                "Awaiting review",
                "Stable",
                "Unknown",
            ],
        )
        active_lane = _meta_lane(payload, "active_work")
        self.assertEqual(active_lane["count"], 2)
        self.assertEqual(
            [card["display_name"] for card in active_lane["projects"]],
            ["Alpha", "Beta"],
        )
        first_card = active_lane["projects"][0]
        self.assertEqual(first_card["project_source_access"], "live")
        self.assertEqual(first_card["source_state"], "live")
        self.assertEqual(
            first_card["validation_status"],
            first_card["control_plane_validation"]["status"],
        )
        self.assertEqual(first_card["validation_status"], "valid")
        self.assertEqual(first_card["triage_lane"], first_card["lane"])
        self.assertEqual(first_card["triage_lane"], "active_work")
        self.assertEqual(first_card["active_work_item_count"], 2)
        self.assertEqual(first_card["ready_leaf_count"], 1)
        self.assertEqual(first_card["readiness_deficient_leaf_count"], 1)
        self.assertEqual(first_card["detail_url"], "/project/alpha")
        self.assertEqual(
            first_card["lrh_capability_gaps"], first_card["capability_gaps"]
        )
        self.assertEqual(first_card["project_issues"], [])
        self.assertEqual(first_card["operator_warnings"], [])
        self.assertEqual(first_card["other_diagnostics"], first_card["diagnostics"])
        self.assertTrue(first_card["capability_gaps"])
        self.assertFalse(
            any(
                gap.get("field") == "source_state"
                and gap.get("state") == "not_implemented"
                for gap in first_card["capability_gaps"]
            )
        )

    def test_meta_route_isolates_unavailable_project_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            (root / "projects" / "broken").mkdir(parents=True)
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        needs_attention = _meta_lane(payload, "needs_attention")
        self.assertEqual(needs_attention["count"], 1)
        broken = needs_attention["projects"][0]
        self.assertEqual(broken["display_name"], "broken")
        self.assertEqual(broken["source_state"], "unavailable")
        self.assertEqual(broken["validation_status"], "unavailable")
        self.assertIn("missing project record file", broken["diagnostics"][0])

    def test_meta_route_escapes_dynamic_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "escape",
                "https://example.test/repo?<script>",
                display_name='<script>alert("x")</script>',
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/meta")

        self.assertEqual(status, 200)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", body)
        self.assertNotIn('<script>alert("x")</script>', body)
        self.assertIn("https://example.test/repo?&lt;script&gt;", body)

    def test_meta_route_honors_registered_project_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            repo = root / "repos" / "custom"
            _write_minimal_project(repo / "docs")
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "custom",
                "repos/custom",
                display_name="Custom Dir",
                project_dir="docs/project",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        stable_lane = _meta_lane(payload, "stable")
        self.assertEqual(stable_lane["count"], 1)
        custom = stable_lane["projects"][0]
        self.assertEqual(custom["display_name"], "Custom Dir")
        self.assertEqual(custom["source_state"], "live")
        self.assertEqual(custom["validation_status"], "valid")

    def test_meta_route_propagates_warning_counts_to_needs_attention(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            warned = root / "repos" / "warned"
            _write_viewer_project(warned, unknown_contributor=True)
            _write_local_meta_workspace(root)
            _write_project_record(root, "warned", "repos/warned", display_name="Warned")
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        needs_attention = _meta_lane(payload, "needs_attention")
        self.assertEqual(needs_attention["count"], 1)
        warned_card = needs_attention["projects"][0]
        self.assertEqual(warned_card["display_name"], "Warned")
        self.assertEqual(warned_card["validation_status"], "valid")
        self.assertEqual(warned_card["validation_warning_count"], 1)
        self.assertEqual(warned_card["validation_diagnostics"], [])
        self.assertIsNone(warned_card["validation_next_action"])

    def test_meta_route_error_cards_include_actionable_validation_diagnostics(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            broken = root / "repos" / "broken"
            _write_viewer_project(broken, duplicate_work_item=True)
            _write_local_meta_workspace(root)
            _write_project_record(root, "broken", "repos/broken", display_name="Broken")
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        broken_card = _find_meta_project(payload, "Broken")
        self.assertEqual(broken_card["validation_status"], "error")
        self.assertTrue(broken_card["validation_diagnostics"])
        self.assertTrue(
            any(
                "Validation errors:" in item
                for item in broken_card["validation_diagnostics"]
            )
        )
        self.assertIn("lrh validate", broken_card["validation_next_action"])

    def test_meta_route_error_cards_with_project_dir_dot_use_repo_root_command(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            repo = root / "repos" / "dot-root"
            _write_viewer_project(repo, duplicate_work_item=True)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "dot-root",
                "repos/dot-root",
                display_name="Dot Root",
                project_dir=".",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        card = _find_meta_project(payload, "Dot Root")
        self.assertIn(
            f"cd {repo.resolve()} && lrh validate",
            card["validation_next_action"],
        )

    def test_meta_route_error_card_validation_diagnostics_are_html_escaped(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            escaped = root / "repos" / "escaped"
            _write_viewer_project(escaped, duplicate_work_item=True)
            _write(
                escaped / "project" / "focus" / "current.md",
                """---
id: FOCUS-1
title: Focus
status: active
active_workstream_ids:
  - WS-A
active_contributor_ids:
  - contributor<script>
---
Body.
""",
            )
            _write_local_meta_workspace(root)
            _write_project_record(
                root, "escaped", "repos/escaped", display_name="Escaped"
            )
            _httpd, base_url = self._start_server(root)
            _status, _content_type, body = self._read(base_url + "/meta")

        self.assertIn("Validation diagnostics", body)
        self.assertIn("&amp;&amp; lrh validate", body)
        self.assertNotIn("<h4>Validation diagnostics</h4><p>None.</p>", body)

    def test_meta_route_valid_cards_do_not_render_validation_diagnostics_section(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root / "repos" / "alpha")
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)
            _status, _content_type, body = self._read(base_url + "/meta")

        self.assertNotIn("<h4>Validation diagnostics</h4>", body)

    def test_meta_route_derives_review_blocked_stable_and_workstream_lanes(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            active_stream = root / "repos" / "active-stream"
            review_stream = root / "repos" / "review-stream"
            blocked_repo = root / "repos" / "blocked"
            stable_repo = root / "repos" / "stable"
            _write_viewer_project(active_stream)
            _write_reviewing_workstream_project(review_stream)
            _write_blocked_project(blocked_repo)
            _write_minimal_project(stable_repo)
            _write_local_meta_workspace(root)
            _write_project_record(
                root, "active-stream", "repos/active-stream", display_name="Active"
            )
            _write_project_record(
                root, "review-stream", "repos/review-stream", display_name="Review"
            )
            _write_project_record(
                root, "blocked", "repos/blocked", display_name="Blocked"
            )
            _write_project_record(root, "stable", "repos/stable", display_name="Stable")
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(
            _meta_lane(payload, "active_work")["projects"][0]["display_name"], "Active"
        )
        self.assertEqual(
            _meta_lane(payload, "awaiting_review")["projects"][0]["display_name"],
            "Review",
        )
        self.assertEqual(
            _meta_lane(payload, "stable")["projects"][0]["display_name"], "Stable"
        )
        self.assertEqual(
            _meta_lane(payload, "blocked")["projects"][0]["display_name"], "Blocked"
        )

    def test_meta_route_marks_local_path_without_project_missing_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            (root / "repos" / "empty").mkdir(parents=True)
            _write_local_meta_workspace(root)
            _write_project_record(root, "empty", "repos/empty", display_name="Empty")
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        empty = _meta_lane(payload, "needs_attention")["projects"][0]
        self.assertEqual(empty["display_name"], "Empty")
        self.assertEqual(empty["source_state"], "missing_project")
        self.assertIn("PROJECT_CONTROL_DIR_NOT_FOUND", empty["diagnostics"][0])

    def test_meta_route_marks_missing_local_checkout_as_missing_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "missing-repo",
                "repos/missing-repo",
                display_name="Missing Repo",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        project = _find_meta_project(payload, "Missing Repo")
        self.assertEqual(project["display_name"], "Missing Repo")
        self.assertEqual(project["source_state"], "missing_repo")
        self.assertIn("LOCAL_REPO_PATH_MISSING", project["diagnostics"][0])

    def test_meta_route_remote_only_includes_local_checkout_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "remote-only",
                "https://example.test/team/remote-only",
                display_name="Remote Only",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        project = _find_meta_project(payload, "Remote Only")
        self.assertEqual(project["display_name"], "Remote Only")
        self.assertEqual(project["source_state"], "needs_local_checkout")
        self.assertFalse(
            any(
                gap.get("field") == "source_state"
                and gap.get("state") == "not_implemented"
                for gap in project.get("capability_gaps", [])
            )
        )
        self.assertIn(
            "Run: lrh meta set remote-only --local-repo-path PATH",
            project["diagnostics"][0],
        )

    def test_meta_route_remote_only_card_orders_setup_guidance_before_diagnostics(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "remote-only",
                "https://example.test/team/remote-only",
                display_name="Remote Only",
            )
            _httpd, base_url = self._start_server(root)
            status, _content_type, body = self._read(base_url + "/meta")

        self.assertEqual(status, 200)
        self.assertIn("Project source access", body)
        self.assertIn("Control-plane validation", body)
        self.assertIn("LRH capability gaps", body)
        self.assertIn("Other diagnostics", body)
        self.assertNotIn("Source state", body)
        self.assertNotIn("Validation status", body)
        self.assertIn("Next useful action", body)
        self.assertLess(
            body.index("Next useful action"), body.index("Other diagnostics")
        )

    def test_meta_route_remote_only_setup_guidance_shell_quotes_registry_name(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "name with & hash#",
                "https://example.test/repo",
                display_name="Remote",
            )
            _httpd, base_url = self._start_server(root)
            _status, _content_type, body = self._read(base_url + "/meta")

        self.assertIn(
            (
                "Run: lrh meta set &#x27;name with &amp; hash#&#x27; "
                "--local-repo-path PATH"
            ),
            body,
        )

    def test_meta_route_falls_back_to_default_project_dir_when_record_omits_it(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            repo = root / "repos" / "legacy"
            _write_minimal_project(repo)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "legacy",
                "repos/legacy",
                display_name="Legacy",
                project_dir=None,
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        project = _find_meta_project(payload, "Legacy")
        self.assertEqual(project["source_state"], "live")
        self.assertEqual(project["validation_status"], "valid")

    def test_meta_detail_links_url_encode_registry_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "name with & hash#",
                "https://example.test/repo",
                display_name="Remote",
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/api/meta")

        self.assertEqual(status, 200)
        payload = json.loads(body)
        card = _meta_lane(payload, "unknown")["projects"][0]
        self.assertEqual(
            card["detail_url"],
            "/project/name%20with%20%26%20hash%23",
        )

    def test_project_dashboard_route_renders_registered_project_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/project/alpha")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Project Operational Dashboard: Alpha", body)
        self.assertIn("Primary operational summary", body)
        self.assertIn("Validation summary", body)
        self.assertIn("Capability gaps", body)
        self.assertIn("Diagnostics and details", body)
        self.assertIn("Back to meta triage dashboard", body)
        self.assertIn('<a href="/project/alpha/designs/DP-1">', body)
        self.assertIn('<a href="/project/alpha/workstreams/WS-A">', body)
        self.assertIn('<a href="/project/alpha/work-items">', body)
        self.assertLess(
            body.index("Primary operational summary"),
            body.index("Diagnostics and details"),
        )

    def test_design_detail_route_renders_lifecycle_and_traceability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(
                base_url + "/project/alpha/designs/DP-1"
            )

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Design: DP-1", body)
        self.assertIn("Status: adopted", body)
        self.assertIn("Implementation status: not_started", body)
        self.assertIn("Prompt actions are not implemented", body)

    def test_workstream_detail_route_renders_relationships_and_escaping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write(
                alpha / "project" / "workstreams" / "active" / "WS-B.md",
                """---
id: WS-B
kind: planning_node
title: Child <stream>
status: active
stage: planning
parent_id: WS-A
---
Body.
""",
            )
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)
            status, content_type, body = self._read(
                base_url + "/project/alpha/workstreams/WS-B"
            )
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Workstream: WS-B", body)
        self.assertIn("Parent: WS-A", body)
        self.assertIn("Child &lt;stream&gt;", body)

    def test_detail_routes_return_not_found_without_meta_workspace(self) -> None:
        # An empty config home and blank overrides leave no Meta workspace to
        # resolve; the detail routes must answer 404 instead of dropping the
        # connection.
        with (
            tempfile.TemporaryDirectory() as tmp_dir,
            unittest.mock.patch.dict(
                "os.environ",
                {"XDG_CONFIG_HOME": tmp_dir, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
            ),
        ):
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            for route in (
                "/project/main/designs/DP-1",
                "/project/main/workstreams/WS-A",
            ):
                with self.subTest(route=route):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        self._read(base_url + route)
                    self.assertEqual(caught.exception.code, 404)
                    payload = json.loads(caught.exception.read().decode("utf-8"))
                    self.assertEqual(payload, {"error": "not_found", "project": "main"})

    def test_project_dashboard_route_escapes_dynamic_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "escape",
                "https://example.test/repo?<script>",
                display_name='<script>alert("x")</script>',
            )
            _httpd, base_url = self._start_server(root)

            status, _content_type, body = self._read(base_url + "/project/escape")

        self.assertEqual(status, 200)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", body)
        self.assertNotIn('<script>alert("x")</script>', body)

    def test_project_dashboard_remote_only_shows_setup_guidance_before_facts(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "remote-only",
                "https://example.test/team/remote-only",
                display_name="Remote Only",
            )
            _httpd, base_url = self._start_server(root)
            status, _content_type, body = self._read(base_url + "/project/remote-only")

        self.assertEqual(status, 200)
        self.assertIn("Next useful action", body)
        self.assertIn("Validation summary", body)
        self.assertIn("lrh meta set remote-only --local-repo-path PATH", body)
        self.assertIn("errors: <span>Unknown / not implemented</span>", body)
        self.assertIn("warnings: <span>Unknown / not implemented</span>", body)
        self.assertLess(
            body.index("Next useful action"), body.index("Validation summary")
        )

    def test_project_dashboard_route_unknown_project_returns_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _httpd, base_url = self._start_server(root)

            with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                urllib.request.urlopen(base_url + "/project/missing", timeout=5)

        self.assertEqual(err_ctx.exception.code, 404)

    def test_project_dashboard_head_supports_existing_and_missing_projects(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type = self._head(base_url + "/project/alpha")
            self.assertEqual(status, 200)
            self.assertIn("text/html", content_type)

            with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                self._head(base_url + "/project/missing")

        self.assertEqual(err_ctx.exception.code, 404)

    def test_detail_routes_support_custom_project_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha / "control")
            _write_local_meta_workspace(root)
            _write_project_record(
                root,
                "alpha",
                "repos/alpha",
                display_name="Alpha",
                project_dir="control",
            )
            _httpd, base_url = self._start_server(root)
            design_status, _, _ = self._read(base_url + "/project/alpha/designs/DP-1")
            workstream_status, _, _ = self._read(
                base_url + "/project/alpha/workstreams/WS-A"
            )
        self.assertEqual(design_status, 200)
        self.assertEqual(workstream_status, 200)

    def test_detail_head_matches_get_not_found_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            with self.assertRaises(urllib.error.HTTPError) as get_err:
                urllib.request.urlopen(
                    base_url + "/project/alpha/designs/DOES-NOT-EXIST", timeout=5
                )
            with self.assertRaises(urllib.error.HTTPError) as head_err:
                self._head(base_url + "/project/alpha/designs/DOES-NOT-EXIST")

        self.assertEqual(get_err.exception.code, 404)
        self.assertEqual(head_err.exception.code, 404)

    def test_detail_routes_return_not_found_for_malformed_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            # A workstream without a title makes the control loader raise.
            _write(
                alpha / "project" / "workstreams" / "active" / "WS-BROKEN.md",
                "---\nid: WS-BROKEN\nkind: planning_node\nstatus: active\n---\n",
            )
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            for route in (
                "/project/alpha/designs/DP-1",
                "/project/alpha/workstreams/WS-A",
            ):
                with self.subTest(route=route):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        self._read(base_url + route)
                    self.assertEqual(caught.exception.code, 404)
                    payload = json.loads(caught.exception.read().decode("utf-8"))
                    self.assertEqual(payload["error"], "not_found")
                    self.assertIn("title", payload["message"])
                    with self.assertRaises(urllib.error.HTTPError) as head_err:
                        self._head(base_url + route)
                    self.assertEqual(head_err.exception.code, 404)

    def test_project_dashboard_omits_links_for_malformed_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            alpha = root / "repos" / "alpha"
            _write_viewer_project(alpha)
            _write(
                alpha / "project" / "workstreams" / "active" / "WS-BROKEN.md",
                "---\nid: WS-BROKEN\nkind: planning_node\nstatus: active\n---\n",
            )
            _write_local_meta_workspace(root)
            _write_project_record(root, "alpha", "repos/alpha", display_name="Alpha")
            _httpd, base_url = self._start_server(root)

            status, content_type, body = self._read(base_url + "/project/alpha")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertNotIn("/project/alpha/designs/", body)
        self.assertNotIn("/project/alpha/workstreams/", body)

    def test_meta_feature_introduces_no_write_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_local_meta_workspace(root)
            _httpd, base_url = self._start_server(root)

            request = urllib.request.Request(base_url + "/meta", method="POST")
            with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                urllib.request.urlopen(request, timeout=5)

            status, content_type = self._head(base_url + "/meta")

        self.assertEqual(err_ctx.exception.code, 405)
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)

    def test_arbitrary_file_paths_are_not_served(self) -> None:
        _httpd, base_url = self._start_server()

        with self.assertRaises(urllib.error.HTTPError) as err_ctx:
            urllib.request.urlopen(base_url + "/pyproject.toml", timeout=5)

        self.assertEqual(err_ctx.exception.code, 404)
        body = err_ctx.exception.read().decode("utf-8")
        self.assertEqual(json.loads(body), {"error": "not_found"})

    def test_workbench_rejects_arbitrary_work_item_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_viewer_project(root)
            _httpd, base_url = self._start_server(root)

            with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                urllib.request.urlopen(
                    base_url + "/api/workbench/prompt?work_item=../../STYLE.md",
                    timeout=5,
                )

        self.assertEqual(err_ctx.exception.code, 404)
        body = err_ctx.exception.read().decode("utf-8")
        payload = json.loads(body)
        self.assertEqual(payload["error"], "not_found")

    def test_write_methods_are_rejected(self) -> None:
        _httpd, base_url = self._start_server()

        for method in ("POST", "PUT", "DELETE", "PATCH", "OPTIONS"):
            with self.subTest(method=method):
                request = urllib.request.Request(
                    base_url + "/api/project", method=method
                )

                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    urllib.request.urlopen(request, timeout=5)

                self.assertEqual(err_ctx.exception.code, 405)
                body = err_ctx.exception.read().decode("utf-8")
                self.assertEqual(json.loads(body), {"error": "method_not_allowed"})


class TestServeClientDisconnect(unittest.TestCase):
    """A client leaving mid-response is quiet; other request errors are not."""

    # Far larger than any loopback socket buffer, so the write cannot finish
    # into the kernel before the closed peer's reset is seen.
    _LARGE_FIELD = "x" * (8 * 1024 * 1024)

    def _start(
        self, factory_name: str, root: pathlib.Path
    ) -> tuple[serve.ThreadingHTTPServer, tuple[str, int]]:
        if factory_name == "foreground":
            httpd = serve.create_http_server(
                serve.ServeConfig(port=0, project_root=root)
            )
        else:
            httpd = serve._desktop_server_factory(root)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        host, port = httpd.server_address[:2]
        return httpd, (str(host), int(port))

    def _record_handle_error(
        self, httpd: serve.ThreadingHTTPServer
    ) -> tuple[list[type[BaseException] | None], threading.Event]:
        """Record each request exception type that reaches ``handle_error``."""

        seen: list[type[BaseException] | None] = []
        done = threading.Event()
        original = httpd.handle_error

        def recording(request: object, client_address: object) -> None:
            seen.append(sys.exc_info()[0])
            try:
                original(request, client_address)
            finally:
                done.set()

        httpd.handle_error = recording  # type: ignore[method-assign]
        return seen, done

    def _gated_payload(
        self, entered: threading.Event, release: threading.Event
    ) -> unittest.mock.Mock:
        def payload(_config: object) -> dict[str, object]:
            entered.set()
            release.wait(5)
            return {"blob": self._LARGE_FIELD}

        return unittest.mock.Mock(side_effect=payload)

    def test_mid_response_disconnect_is_quiet_and_server_keeps_serving(
        self,
    ) -> None:
        for factory_name in ("foreground", "desktop"):
            with (
                self.subTest(mode=factory_name),
                tempfile.TemporaryDirectory() as tmp_dir,
            ):
                root = pathlib.Path(tmp_dir)
                _write_minimal_project(root)
                httpd, address = self._start(factory_name, root)
                seen, done = self._record_handle_error(httpd)
                entered, release = threading.Event(), threading.Event()
                stderr = io.StringIO()

                with (
                    unittest.mock.patch.object(
                        serve,
                        "project_viewer_payload",
                        self._gated_payload(entered, release),
                    ),
                    unittest.mock.patch("sys.stderr", stderr),
                ):
                    client = socket.create_connection(address, timeout=5)
                    client.sendall(
                        b"GET /api/project HTTP/1.1\r\nHost: localhost\r\n\r\n"
                    )
                    self.assertTrue(entered.wait(5), "handler never started")
                    # Close with an immediate reset, as a navigating webview can.
                    client.setsockopt(
                        socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)
                    )
                    client.close()
                    release.set()
                    self.assertTrue(done.wait(10), "write never failed")

                self.assertEqual(len(seen), 1)
                self.assertTrue(
                    issubclass(seen[0], serve._CLIENT_DISCONNECT_ERRORS),
                    seen,
                )
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertNotIn("Exception occurred", stderr.getvalue())

                host, port = address
                with urllib.request.urlopen(
                    f"http://{host}:{port}/health", timeout=5
                ) as response:
                    self.assertEqual(response.status, 200)

    def test_other_request_errors_are_still_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = pathlib.Path(tmp_dir)
            _write_minimal_project(root)
            httpd, address = self._start("foreground", root)
            seen, done = self._record_handle_error(httpd)
            stderr = io.StringIO()

            with (
                unittest.mock.patch.object(
                    serve,
                    "project_viewer_payload",
                    unittest.mock.Mock(side_effect=RuntimeError("boom")),
                ),
                unittest.mock.patch("sys.stderr", stderr),
            ):
                with socket.create_connection(address, timeout=5) as client:
                    client.sendall(
                        b"GET /api/project HTTP/1.1\r\nHost: localhost\r\n\r\n"
                    )
                    self.assertTrue(done.wait(10), "error was never handled")

        self.assertEqual(seen, [RuntimeError])
        self.assertIn("Exception occurred during processing", stderr.getvalue())
        self.assertIn("RuntimeError: boom", stderr.getvalue())


_CLAUDE_UUID = "a6e3e7d1-6dca-4a75-999f-73b646ceb1fa"
_CODEX_UUID = "01a032cd-cef2-73c0-9714-b61b36ae4513"


class TestServeExecutionRecords(unittest.TestCase):
    """The work item page lists execution records and links their sessions."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patcher = unittest.mock.patch.dict(
            "os.environ",
            {"XDG_CONFIG_HOME": temp.name, "LRH_CONFIG": "", "LRH_WORKSPACE": ""},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.root = pathlib.Path(temp.name) / "repo"
        _write_viewer_project(self.root)

    def _record(self, name: str, **fields: object) -> None:
        values = {
            "execution_id": name,
            "work_item": "WI-A",
            "status": "landed",
            "created_at": "2026-01-01T00:00:00+00:00",
        }
        values.update(fields)
        lines = [f"{key}: {json.dumps(value)}" for key, value in values.items()]
        _write(
            self.root / "project" / "executions" / "AD_HOC" / f"{name}.md",
            "---\n" + "\n".join(lines) + "\n---\n\n# Summary\n",
        )

    def _page(self) -> str:
        config = serve.ServeConfig(port=0, project_root=self.root)
        status, body = serve.render_project_work_item_page(config, "main", "WI-A")
        self.assertEqual(status, 200)
        return body[body.index("<h2>Execution records</h2>") :]

    def test_no_records_says_so(self) -> None:
        self.assertIn("No execution records found", self._page())

    def test_records_are_read_from_a_control_directory_not_named_project(
        self,
    ) -> None:
        control = self.root / "control"
        (self.root / "project").rename(control)
        _write(
            control / "executions" / "AD_HOC" / "R.md",
            "---\nexecution_id: IN_CONTROL\nwork_item: WI-A\n---\n",
        )
        config = serve.ServeConfig(port=0, project_root=control)

        status, body = serve.render_project_work_item_page(config, "main", "WI-A")

        self.assertEqual(status, 200)
        self.assertIn("<code>IN_CONTROL</code>", body)

    def test_claude_and_codex_pointers_become_links(self) -> None:
        self._record("R_CLAUDE", session_transcript=f"claude-app:{_CLAUDE_UUID}")
        self._record("R_CODEX", session_transcript=[f"codex-app:{_CODEX_UUID}"])

        section = self._page()

        self.assertIn(
            f'<a href="claude://claude.ai/epitaxy/local_{_CLAUDE_UUID}">'
            f"claude-app:{_CLAUDE_UUID}</a>",
            section,
        )
        self.assertIn(
            f'<a href="codex://threads/{_CODEX_UUID}">codex-app:{_CODEX_UUID}</a>',
            section,
        )

    def test_pointers_without_a_route_are_plain_text(self) -> None:
        pointers = (
            "pending",
            "none",
            f"antigravity-app:{_CLAUDE_UUID}",
            f"unknown-app:{_CLAUDE_UUID}",
            "claude-app:not-a-uuid",
        )
        for index, pointer in enumerate(pointers):
            self._record(f"R{index}", session_transcript=pointer)

        section = self._page()

        for pointer in pointers:
            self.assertIn(f"<code>{pointer}</code>", section)
        self.assertNotIn("<a ", section)

    def test_hostile_pointer_is_escaped_and_never_linked(self) -> None:
        self._record(
            "R_MARKUP", session_transcript='claude-app:"><script>alert(1)</script>'
        )
        self._record("R_SCRIPT", session_transcript="javascript:alert(1)")

        section = self._page()

        self.assertNotIn("<script>", section)
        self.assertIn("&lt;script&gt;", section)
        self.assertNotIn("<a ", section)

    def test_pull_request_is_linked_only_when_a_plain_web_url(self) -> None:
        refused = (
            "javascript:alert(1)",
            "data:text/html,hi",
            "http://user:secret@example.com/pull/1",
            "https://example.com:notaport/",
            "https://exa mple.com/",
            "<b>12</b>",
        )
        for index, value in enumerate(refused):
            self._record(f"BAD{index}", pr=value)

        section = self._page()

        self.assertNotIn("<a ", section)
        self.assertNotIn("<b>12</b>", section)

        self._record("GOOD", pr="https://github.com/o/r/pull/7")
        self.assertIn(
            '<a href="https://github.com/o/r/pull/7">'
            "https://github.com/o/r/pull/7</a>",
            self._page(),
        )

    def test_quotes_in_an_accepted_pull_request_cannot_leave_the_href(self) -> None:
        self._record("QUOTE", pr='https://a.example/"onmouseover="x\'y')

        section = self._page()

        self.assertIn(
            '<a href="https://a.example/&quot;onmouseover=&quot;x&#x27;y">', section
        )
        self.assertNotIn('"onmouseover="', section)

    def test_malformed_records_do_not_break_the_page(self) -> None:
        self._record(
            "SURROGATE",
            pr="https://a.example/\ud800",
            session_transcript="\udfff",
        )
        self._record("SURROGATE_ID", execution_id="\ud800")

        section = self._page()

        section.encode("utf-8")
        self.assertIn("<code>SURROGATE</code>", section)

    def test_records_are_selected_by_the_three_membership_rules(self) -> None:
        # (a) work_item; (b) instruction_source file name, even though the
        # path says proposed/ while the item has since moved; (c) one rerun_of.
        self._record("BY_WORK_ITEM")
        self._record(
            "BY_SOURCE",
            work_item="AD_HOC",
            instruction_source="project/work_items/proposed/WI-A.md",
        )
        self._record("LINKED_TO_A", work_item="AD_HOC", rerun_of="BY_WORK_ITEM")
        self._record("LINKED_TO_B", work_item="AD_HOC", rerun_of="BY_SOURCE")
        self._record("TWO_HOPS", work_item="AD_HOC", rerun_of="LINKED_TO_B")
        self._record("OTHER_ITEM", work_item="WI-AB")
        self._record(
            "OTHER_SOURCE",
            work_item="AD_HOC",
            instruction_source="project/work_items/proposed/WI-AB.md",
        )

        section = self._page()

        for name in ("BY_WORK_ITEM", "BY_SOURCE", "LINKED_TO_A", "LINKED_TO_B"):
            self.assertIn(f"<code>{name}</code>", section)
        for name in ("TWO_HOPS", "OTHER_ITEM", "OTHER_SOURCE"):
            self.assertNotIn(f"<code>{name}</code>", section)

    def test_records_keep_the_page_security_headers(self) -> None:
        self._record("R", session_transcript=f"claude-app:{_CLAUDE_UUID}")
        config = serve.ServeConfig(port=0, project_root=self.root)
        httpd = serve.create_http_server(config)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        host, port = httpd.server_address[:2]

        url = f"http://{host}:{port}/project/main/work-items/WI-A"
        with urllib.request.urlopen(url, timeout=5) as response:
            headers = response.headers
            body = response.read().decode("utf-8")

        self.assertIn("claude://claude.ai/epitaxy/", body)
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(
            headers.get("Content-Security-Policy"),
            "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; "
            "font-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'none'",
        )


def _write_local_meta_workspace(root: pathlib.Path) -> None:
    _write(
        root / ".lrh" / "config.toml",
        "\n".join(
            [
                'schema_version = "0.1"',
                "",
                "[workspace]",
                'name = "test workspace"',
                'mode = "local"',
                "",
                "[paths]",
                f"catalog_root = {json.dumps(str(root))}",
                f"projects_dir = {json.dumps(str(root / 'projects'))}",
                f"config_dir = {json.dumps(str(root / '.lrh'))}",
                f"state_dir = {json.dumps(str(root / 'private' / 'state'))}",
                f"cache_dir = {json.dumps(str(root / 'private' / 'cache'))}",
                "",
            ]
        ),
    )
    (root / "projects").mkdir(parents=True, exist_ok=True)


def _find_meta_project(
    payload: dict[str, object], display_name: str
) -> dict[str, object]:
    for lane in payload["lanes"]:
        for project in lane["projects"]:
            if project["display_name"] == display_name:
                return project
    raise AssertionError(f"project {display_name!r} not found in meta payload")


def _rendered_times(first: str, second: str) -> tuple[str, str]:
    """The frame's render-time stamps of two pages, which differ by design."""

    pattern = re.compile(r"Rendered [0-9:]+ UTC")
    a, b = pattern.search(first), pattern.search(second)
    return (a.group(0) if a else "", b.group(0) if b else "")


def _meta_lane(payload: dict, status: str) -> dict:
    """The /api/meta band with this status, independent of band order."""

    return next(lane for lane in payload["lanes"] if lane["status"] == status)


def _write_project_record(
    root: pathlib.Path,
    registry_name: str,
    repo_locator: str,
    *,
    display_name: str,
    project_dir: str | None = "project",
) -> None:
    locator_lines = [f"repo_locator = {json.dumps(repo_locator)}"]
    if project_dir is not None:
        locator_lines.append(f"project_dir = {json.dumps(project_dir)}")
    _write(
        root / "projects" / registry_name / "project.toml",
        "\n".join(
            [
                'schema_version = "0.1"',
                "",
                "[project]",
                f"short_name = {json.dumps(registry_name)}",
                f"display_name = {json.dumps(display_name)}",
                'status = "active"',
                'setup_state = "unknown"',
                "",
                "[identity]",
                f"project_id = {json.dumps(f'proj-{registry_name}')}",
                "",
                "[locators]",
                *locator_lines,
                "",
                "[registry]",
                f"directory_name = {json.dumps(registry_name)}",
                "",
            ]
        ),
    )


def _write_minimal_project(root: pathlib.Path) -> None:
    project_dir = root / "project"
    (project_dir / "focus").mkdir(parents=True, exist_ok=True)
    (project_dir / "work_items").mkdir(parents=True, exist_ok=True)
    _write(
        project_dir / "focus" / "current_focus.md",
        """---
id: FOCUS-1
title: Current Focus
status: active
---
Focus body.
""",
    )


def _write_reviewing_workstream_project(root: pathlib.Path) -> None:
    _write_viewer_project(root)
    _write(
        root / "project" / "workstreams" / "active" / "WS-A.md",
        """---
id: WS-A
kind: planning_node
title: Active Stream
status: active
stage: reviewing
work_items:
  - WI-A
  - WI-B
---
Body.
""",
    )


def _write_blocked_project(root: pathlib.Path) -> None:
    _write_minimal_project(root)
    _write(
        root / "project" / "work_items" / "active" / "WI-DEP.md",
        """---
id: WI-DEP
title: Dependency
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
related_focus:
  - FOCUS-1
---
Body.
""",
    )
    _write(
        root / "project" / "work_items" / "active" / "WI-BLOCKED.md",
        """---
id: WI-BLOCKED
title: Blocked Work
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
blocked_by:
  - WI-DEP
related_focus:
  - FOCUS-1
---
Body.
""",
    )


def _write_viewer_project(
    root: pathlib.Path,
    *,
    unknown_contributor: bool = False,
    duplicate_work_item: bool = False,
) -> None:
    _write_minimal_project(root)
    project_dir = root / "project"
    focus_file = project_dir / "focus" / "current_focus.md"
    if unknown_contributor:
        focus_file.write_text(
            """---
id: FOCUS-1
title: Current Focus
status: active
active_contributors:
  - missing-contributor
---
Focus body.
""",
            encoding="utf-8",
        )
    (project_dir / "work_items" / "active").mkdir(parents=True, exist_ok=True)
    (project_dir / "workstreams" / "active").mkdir(parents=True, exist_ok=True)
    _write(
        project_dir / "work_items" / "active" / "WI-B.md",
        """---
id: WI-B
title: Beta
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
related_focus:
  - FOCUS-1
---
Body.
""",
    )
    _write(
        project_dir / "work_items" / "active" / "WI-A.md",
        """---
id: WI-A
title: Alpha
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
related_focus:
  - FOCUS-1
execution_ready: true
autonomy_level: human_gated
operation_risk: read_only
allowed_paths:
  - src/lrh/serve.py
forbidden_paths:
  - .env
validation_commands:
  - scripts/test
required_evidence:
  - tests
expected_artifacts:
  - viewer-summary
requires_human_approval: true
requires_human_merge: true
requires_human_closeout: true
policy_gates:
  - review
agent_constraints:
  - read-only serve route
---
## Summary
Build the safe-default workbench.

## Problem
Local users need previewable prompt, packet, and report artifacts.

## Scope
- Add workbench preview routes.
- Keep all actions read-only.

## Out of Scope
- Agent dispatch.
- Branch mutation.

## Required Changes
- Render prompt previews.
- Render packet previews.
- Render report previews.

## Validation
- scripts/test

## Acceptance Criteria
- Prompt preview is available.
- Packet preview is available.
- Report preview is available.
""",
    )
    if duplicate_work_item:
        _write(
            project_dir / "work_items" / "active" / "WI-DUP.md",
            """---
id: WI-A
title: Duplicate Alpha
type: deliverable
status: active
blocked: false
blocked_reason: null
resolution: null
---
Body.
""",
        )
    _write(
        project_dir / "workstreams" / "active" / "WS-A.md",
        """---
id: WS-A
kind: planning_node
title: Active Stream
status: active
stage: executing
work_items:
  - WI-A
  - WI-B
---
Body.
""",
    )
    _write(
        project_dir / "design" / "proposals" / "adopted" / "DP-1.md",
        """---
id: DP-1
type: design_proposal
title: Design One
status: adopted
implementation_status: not_started
implemented_by:
  - WI-A
related_workstreams:
  - WS-A
---
Body.
""",
    )


def _write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_codex_export(
    export_path: pathlib.Path, source_path: pathlib.Path, transcript: str
) -> None:
    _write(source_path, transcript)
    codex_file_export.convert_codex_file(
        source_path,
        output_path=export_path,
        exported_at="2026-08-05T00:00:00+00:00",
    )


if __name__ == "__main__":
    unittest.main()

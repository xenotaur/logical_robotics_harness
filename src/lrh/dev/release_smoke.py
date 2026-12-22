"""Installed-wheel smoke validation for LRH release workflows."""

from __future__ import annotations

import argparse
import collections.abc
import dataclasses
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

import lrh.version

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]


@dataclasses.dataclass(frozen=True)
class DiagnosticCommandResult:
    """Captured output for a diagnostic command."""

    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


@dataclasses.dataclass(frozen=True)
class PthFileDiagnostic:
    """Diagnostic snapshot for one .pth file in the smoke venv."""

    path: pathlib.Path
    contents: str


@dataclasses.dataclass(frozen=True)
class IsolationDiagnostics:
    """Diagnostic snapshot for a smoke-test virtual environment."""

    python_executable: pathlib.Path
    pyvenv_cfg: str
    pip_version: DiagnosticCommandResult
    site: DiagnosticCommandResult
    interpreter: DiagnosticCommandResult
    pip_show: DiagnosticCommandResult
    lrh_spec: DiagnosticCommandResult
    pth_files: tuple[PthFileDiagnostic, ...]
    environment: tuple[tuple[str, str], ...]


@dataclasses.dataclass(frozen=True)
class PreinstallVisibility:
    """Pre-install LRH package visibility from a smoke-test venv."""

    pip_show: DiagnosticCommandResult
    lrh_spec: DiagnosticCommandResult

    @property
    def is_visible(self) -> bool:
        """Return whether LRH is visible before the wheel install step."""
        return self.pip_show.returncode == 0 or _spec_output_is_visible(
            self.lrh_spec.stdout
        )


class ReleaseSmokeError(RuntimeError):
    """Raised when release smoke validation fails."""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build LRH and smoke-test the installed wheel in a temporary venv.",
    )
    parser.add_argument(
        "expected_version",
        nargs="?",
        default="",
        help="Optional expected release version (for example: v0.2.0 or 0.2.0).",
    )
    parser.add_argument(
        "--preserve",
        action="store_true",
        help="Preserve temporary venv for debugging.",
    )
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help=(
            "Print temporary-venv isolation diagnostics before installing the wheel."
        ),
    )
    parser.add_argument(
        "--strict-isolation",
        action="store_true",
        help=(
            "Fail if LRH is visible in the temporary venv before installing "
            "the wheel under test."
        ),
    )
    return parser


def normalize_version(expected_version: str) -> str:
    """Normalize optional v-prefixed tags to plain version text."""
    candidate = expected_version.strip()
    if not candidate:
        return ""
    if candidate.startswith("v"):
        candidate = candidate[1:]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:[A-Za-z0-9_.+-]*)?", candidate):
        raise ReleaseSmokeError(
            "expected version must look like vMAJOR.MINOR.PATCH or MAJOR.MINOR.PATCH"
        )
    return candidate


def _venv_command_environment(
    environ: collections.abc.Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return an environment for smoke-venv commands without source leakage."""
    if environ is None:
        environ = os.environ
    sanitized = dict(environ)
    sanitized.pop("PYTHONPATH", None)
    return sanitized


def _override_free_environment(
    base_environ: collections.abc.Mapping[str, str],
    *,
    fake_home: pathlib.Path,
) -> dict[str, str]:
    """Return an environment with all template-override sources neutralized.

    ``TemplateResolver._filesystem_sources()`` consults ``LRH_TEMPLATE_DIR``
    and the ``XDG_CONFIG_HOME``/``HOME``-derived user template directory in
    addition to cwd-relative project overrides. Pinning ``cwd`` alone is not
    enough to guarantee a package-only resolution: a maintainer with either
    of those set locally would otherwise see spurious smoke-test failures.
    """
    sanitized = dict(base_environ)
    sanitized.pop("LRH_TEMPLATE_DIR", None)
    sanitized.pop("LRH_PROFILE", None)
    sanitized.pop("XDG_CONFIG_HOME", None)
    sanitized["HOME"] = str(fake_home)
    return sanitized


def _run(
    command: list[str],
    *,
    cwd: pathlib.Path | None = None,
    env: collections.abc.Mapping[str, str] | None = None,
) -> str:
    if cwd is None:
        cwd = REPO_ROOT

    printable = " ".join(command)
    print(f"Running: {printable}")
    try:
        completed = subprocess.run(
            command,
            check=False,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise ReleaseSmokeError(f"required command not found: {command[0]}") from error
    except OSError as error:
        raise ReleaseSmokeError(f"failed to execute command: {printable}") from error

    if completed.returncode != 0:
        raise ReleaseSmokeError(
            f"command failed ({completed.returncode}): {printable}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )
    if completed.stdout:
        print(completed.stdout.rstrip())
    if completed.stderr:
        print(completed.stderr.rstrip(), file=sys.stderr)
    return completed.stdout.strip()


def _capture_diagnostic_command(
    command: list[str], *, env: collections.abc.Mapping[str, str] | None = None
) -> DiagnosticCommandResult:
    try:
        completed = subprocess.run(
            command,
            check=False,
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        return DiagnosticCommandResult(
            command=tuple(command),
            returncode=127,
            stdout="",
            stderr=f"command not found: {error}",
        )
    except OSError as error:
        return DiagnosticCommandResult(
            command=tuple(command),
            returncode=126,
            stdout="",
            stderr=f"failed to execute command: {error}",
        )

    return DiagnosticCommandResult(
        command=tuple(command),
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _is_relevant_environment_name(name: str) -> bool:
    upper_name = name.upper()
    return (
        upper_name.startswith("PYTHON")
        or "PYTHON" in upper_name
        or upper_name.startswith("PIP")
        or "PIP" in upper_name
        or upper_name.startswith("CONDA")
        or "CONDA" in upper_name
        or upper_name.startswith("VIRTUAL_ENV")
        or "VIRTUAL_ENV" in upper_name
        or upper_name.startswith("LRH")
        or "LRH" in upper_name
    )


def _looks_sensitive(name: str, value: str) -> bool:
    candidate = f"{name}={value}".lower()
    sensitive_markers = (
        "secret",
        "token",
        "password",
        "passwd",
        "credential",
        "apikey",
        "api_key",
        "private_key",
    )
    if any(marker in candidate for marker in sensitive_markers):
        return True
    return "://" in value and "@" in value


def _filtered_environment(
    environ: collections.abc.Mapping[str, str],
) -> tuple[tuple[str, str], ...]:
    filtered: list[tuple[str, str]] = []
    for name, value in environ.items():
        if not _is_relevant_environment_name(name):
            continue
        if _looks_sensitive(name, value):
            filtered.append((name, "<redacted>"))
        else:
            filtered.append((name, value))
    return tuple(sorted(filtered))


def _discover_pth_files(venv_path: pathlib.Path) -> tuple[PthFileDiagnostic, ...]:
    candidates = [
        *venv_path.glob("lib/python*/site-packages/*.pth"),
        *venv_path.glob("Lib/site-packages/*.pth"),
    ]
    diagnostics: list[PthFileDiagnostic] = []
    for pth_path in sorted(set(candidates)):
        try:
            contents = pth_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            contents = pth_path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            contents = f"<unable to read: {error}>"
        diagnostics.append(PthFileDiagnostic(path=pth_path, contents=contents))
    return tuple(diagnostics)


def collect_isolation_diagnostics(
    venv_path: pathlib.Path,
    python_bin: pathlib.Path,
    *,
    environ: collections.abc.Mapping[str, str] | None = None,
    command_environ: collections.abc.Mapping[str, str] | None = None,
) -> IsolationDiagnostics:
    """Collect diagnostics that explain pre-install package visibility."""
    if environ is None:
        environ = os.environ
    if command_environ is None:
        command_environ = _venv_command_environment(environ)

    pyvenv_cfg_path = venv_path / "pyvenv.cfg"
    try:
        pyvenv_cfg = pyvenv_cfg_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        pyvenv_cfg = "<missing>"
    except OSError as error:
        pyvenv_cfg = f"<unable to read: {error}>"

    interpreter_code = (
        "import pprint, sys; "
        "print('sys.executable = ' + sys.executable); "
        "print('sys.prefix = ' + sys.prefix); "
        "print('sys.base_prefix = ' + sys.base_prefix); "
        "print('sys.path ='); pprint.pp(sys.path)"
    )
    lrh_spec_code = (
        "import importlib.util; "
        "spec = importlib.util.find_spec('lrh'); "
        "print(spec)"
    )

    return IsolationDiagnostics(
        python_executable=python_bin,
        pyvenv_cfg=pyvenv_cfg,
        pip_version=_capture_diagnostic_command(
            [str(python_bin), "-m", "pip", "--version"], env=command_environ
        ),
        site=_capture_diagnostic_command(
            [str(python_bin), "-m", "site"], env=command_environ
        ),
        interpreter=_capture_diagnostic_command(
            [str(python_bin), "-c", interpreter_code], env=command_environ
        ),
        pip_show=_capture_diagnostic_command(
            [str(python_bin), "-m", "pip", "show", "-f", lrh.version.DISTRIBUTION_NAME],
            env=command_environ,
        ),
        lrh_spec=_capture_diagnostic_command(
            [str(python_bin), "-c", lrh_spec_code], env=command_environ
        ),
        pth_files=_discover_pth_files(venv_path),
        environment=_filtered_environment(environ),
    )


def _format_command_result(result: DiagnosticCommandResult) -> str:
    lines = [f"$ {' '.join(result.command)}", f"returncode: {result.returncode}"]
    stdout = result.stdout.strip()
    stderr = result.stderr.strip()
    if stdout:
        lines.extend(["stdout:", stdout])
    else:
        lines.append("stdout: <empty>")
    if stderr:
        lines.extend(["stderr:", stderr])
    else:
        lines.append("stderr: <empty>")
    return "\n".join(lines)


def render_isolation_diagnostics(diagnostics: IsolationDiagnostics) -> str:
    """Render release-smoke isolation diagnostics as grouped text."""
    lines = [
        "== Release smoke isolation diagnostics ==",
        "",
        "-- Virtual environment --",
        f"Python executable: {diagnostics.python_executable}",
        "pyvenv.cfg:",
    ]
    if diagnostics.pyvenv_cfg.strip():
        lines.extend(
            f"  {line}" for line in diagnostics.pyvenv_cfg.rstrip().splitlines()
        )
    else:
        lines.append("  <empty>")

    sections = (
        ("pip --version", diagnostics.pip_version),
        ("python -m site", diagnostics.site),
        ("interpreter identity and sys.path", diagnostics.interpreter),
        (f"pip show -f {lrh.version.DISTRIBUTION_NAME}", diagnostics.pip_show),
        ('importlib.util.find_spec("lrh")', diagnostics.lrh_spec),
    )
    for title, result in sections:
        lines.extend(["", f"-- {title} --", _format_command_result(result)])

    lines.extend(["", "-- .pth files --"])
    if diagnostics.pth_files:
        for pth_file in diagnostics.pth_files:
            lines.append(f"{pth_file.path}:")
            if pth_file.contents.strip():
                lines.extend(
                    f"  {line}" for line in pth_file.contents.rstrip().splitlines()
                )
            else:
                lines.append("  <empty>")
    else:
        lines.append("<none found>")

    lines.extend(["", "-- Relevant environment variables --"])
    if diagnostics.environment:
        for name, value in diagnostics.environment:
            lines.append(f"{name}={value}")
    else:
        lines.append("<none found>")

    return "\n".join(lines)


def _spec_output_is_visible(stdout: str) -> bool:
    spec_output = stdout.strip()
    return bool(spec_output and spec_output != "None")


def check_preinstall_visibility(
    python_bin: pathlib.Path,
    *,
    command_environ: collections.abc.Mapping[str, str] | None = None,
) -> PreinstallVisibility:
    """Check whether LRH is visible before installing the wheel under test."""
    if command_environ is None:
        command_environ = _venv_command_environment()
    preinstalled_name = lrh.version.DISTRIBUTION_NAME
    lrh_spec_code = (
        "import importlib.util; "
        "spec = importlib.util.find_spec('lrh'); "
        "print(spec)"
    )
    return PreinstallVisibility(
        pip_show=_capture_diagnostic_command(
            [str(python_bin), "-m", "pip", "show", preinstalled_name],
            env=command_environ,
        ),
        lrh_spec=_capture_diagnostic_command(
            [str(python_bin), "-c", lrh_spec_code], env=command_environ
        ),
    )


def _format_preinstall_visibility(visibility: PreinstallVisibility) -> str:
    lines = [
        "LRH is visible in the temporary venv before the wheel under test "
        "is installed.",
        "",
        f"-- pip show {lrh.version.DISTRIBUTION_NAME} --",
        _format_command_result(visibility.pip_show),
        "",
        '-- importlib.util.find_spec("lrh") --',
        _format_command_result(visibility.lrh_spec),
    ]
    return "\n".join(lines)


def _warn_preinstall_visibility(visibility: PreinstallVisibility) -> None:
    print(
        "WARNING: pre-install LRH visibility detected; release-smoke will "
        "continue in default mode. Use --strict-isolation to fail on this "
        "condition.\n"
        f"{_format_preinstall_visibility(visibility)}",
        file=sys.stderr,
    )


def _raise_strict_isolation_error(visibility: PreinstallVisibility) -> None:
    raise ReleaseSmokeError(
        f"{_format_preinstall_visibility(visibility)}\n\n"
        "Strict isolation mode fails before installing the wheel so the smoke "
        "result cannot be confused with an already-visible checkout or "
        "installation. Re-run with --diagnose --preserve to inspect the "
        "temporary environment and identify the source of visibility."
    )


def _resolve_dist_artifact_paths() -> list[pathlib.Path]:
    artifact_paths = sorted((REPO_ROOT / "dist").glob("*"))
    if not artifact_paths:
        raise ReleaseSmokeError("no distribution artifacts found in dist/ after build")
    return artifact_paths


def _run_twine_check() -> None:
    artifact_paths = _resolve_dist_artifact_paths()
    _run(
        [
            sys.executable,
            "-m",
            "twine",
            "check",
            *(str(path) for path in artifact_paths),
        ]
    )


def _resolve_wheel_path(expected_version: str) -> pathlib.Path:
    wheel_paths = sorted((REPO_ROOT / "dist").glob("*.whl"))
    if not wheel_paths:
        raise ReleaseSmokeError("no wheel found in dist/ after build")

    if expected_version:
        version_fragment = expected_version.replace("-", "_")
        wheel_paths = [
            wheel_path
            for wheel_path in wheel_paths
            if f"-{version_fragment}-" in wheel_path.name
        ]
        if not wheel_paths:
            raise ReleaseSmokeError(
                f"no wheel in dist/ matched expected version {expected_version}"
            )

    if len(wheel_paths) != 1:
        wheel_names = "\n".join(f"- {wheel_path.name}" for wheel_path in wheel_paths)
        raise ReleaseSmokeError(
            "expected exactly one wheel artifact in dist/; found:\n" f"{wheel_names}"
        )

    return wheel_paths[0]


def check_sdist_members(names: collections.abc.Iterable[str]) -> None:
    """Raise if the sdist ships the optional desktop app (``apps/``).

    sdist members are rooted at ``<name>-<version>/``; the desktop app must be
    pruned by MANIFEST.in so Python users never receive Rust/Tauri sources.
    """
    offending = sorted(
        name
        for name in names
        if len(parts := name.split("/")) > 1 and parts[1] == "apps"
    )
    if offending:
        listing = "\n".join(f"- {name}" for name in offending[:20])
        raise ReleaseSmokeError(
            "sdist contains desktop app files under apps/; MANIFEST.in must "
            f"prune apps:\n{listing}"
        )


def check_wheel_members(names: collections.abc.Iterable[str]) -> None:
    """Raise unless the wheel holds only ``lrh/`` and exactly one lrh dist-info."""
    tops = {top for name in names if (top := name.split("/", 1)[0])}
    dist_infos = sorted(
        top for top in tops if top.startswith("lrh-") and top.endswith(".dist-info")
    )
    unexpected = sorted(tops - {"lrh"} - set(dist_infos))
    if unexpected:
        raise ReleaseSmokeError(
            "wheel contains unexpected top-level entries (expected only lrh/ "
            f"and lrh-<version>.dist-info/): {', '.join(unexpected)}"
        )
    if len(dist_infos) != 1:
        raise ReleaseSmokeError(
            "wheel must contain exactly one lrh-<version>.dist-info/, found "
            f"{len(dist_infos)}: {', '.join(dist_infos) or 'none'}"
        )


def _check_distribution_contents(
    dist_dir: pathlib.Path, wheel_path: pathlib.Path
) -> None:
    sdist_paths = sorted(dist_dir.glob("*.tar.gz"))
    if not sdist_paths:
        raise ReleaseSmokeError(f"no sdist found in {dist_dir} after build")
    for sdist_path in sdist_paths:
        with tarfile.open(sdist_path, "r:gz") as sdist:
            check_sdist_members(sdist.getnames())
    with zipfile.ZipFile(wheel_path) as wheel:
        check_wheel_members(wheel.namelist())
    print("Checked distribution contents: sdist has no apps/, wheel holds only lrh/")


def _check_template_sources_are_package(list_output: str) -> None:
    """Raise if any resolved request template did not come from package resources.

    The smoke venv has no project or user template override directories, so
    every resolved template must report ``source: package`` (via
    ``importlib.resources``, see ``lrh.assist.template_resolver``). A
    filesystem/override source here would mean the venv unexpectedly picked
    up templates from outside the installed wheel.
    """
    lines = [line for line in list_output.splitlines() if line.strip()]
    if not lines:
        raise ReleaseSmokeError(
            "'lrh request templates list' returned no templates; expected "
            "package-bundled request templates to be listed"
        )
    for line in lines:
        columns = line.split("\t")
        if len(columns) < 2:
            raise ReleaseSmokeError(
                f"unexpected 'lrh request templates list' output line: {line!r}"
            )
        name, source = columns[0], columns[1]
        if source != "package":
            raise ReleaseSmokeError(
                f"template '{name}' resolved from source '{source}', expected "
                "'package'; installed-wheel template resolution should fall "
                "back to package resources with no overrides present\n"
                f"full output:\n{list_output}"
            )


def run_release_smoke(
    expected_version: str,
    *,
    preserve: bool,
    diagnose: bool = False,
    strict_isolation: bool = False,
) -> int:
    normalized_version = normalize_version(expected_version)

    _run(["scripts/clean"])
    _run(["scripts/build"])
    _run_twine_check()
    wheel_path = _resolve_wheel_path(normalized_version)
    print(f"Using wheel: {wheel_path.relative_to(REPO_ROOT)}")
    _check_distribution_contents(REPO_ROOT / "dist", wheel_path)

    venv_root = pathlib.Path(tempfile.mkdtemp(prefix="lrh-release-smoke-"))
    venv_path = venv_root / "venv"
    python_bin = venv_path / "bin" / "python"
    lrh_bin = venv_path / "bin" / "lrh"

    try:
        _run([sys.executable, "-m", "venv", str(venv_path)])
        venv_command_env = _venv_command_environment()
        _run([str(python_bin), "-m", "pip", "--version"], env=venv_command_env)

        if diagnose:
            diagnostics = collect_isolation_diagnostics(
                venv_path, python_bin, command_environ=venv_command_env
            )
            print(render_isolation_diagnostics(diagnostics))

        visibility = check_preinstall_visibility(
            python_bin, command_environ=venv_command_env
        )
        if visibility.is_visible:
            if strict_isolation:
                _raise_strict_isolation_error(visibility)
            _warn_preinstall_visibility(visibility)

        _run(
            [
                str(python_bin),
                "-m",
                "pip",
                "install",
                "--force-reinstall",
                str(wheel_path),
            ],
            env=venv_command_env,
        )
        if not lrh_bin.exists():
            raise ReleaseSmokeError(
                f"installed console script is missing: {lrh_bin}\n"
                "inspect wheel metadata/entry points "
                "(for example: unzip -p <wheel>.whl '*.dist-info/entry_points.txt')"
            )
        version_output = _run([str(lrh_bin), "--version"], env=venv_command_env)
        for help_command in (
            [str(lrh_bin), "--help"],
            [str(lrh_bin), "validate", "--help"],
            [str(lrh_bin), "request", "--help"],
            [str(lrh_bin), "snapshot", "--help"],
            [str(lrh_bin), "survey", "--help"],
        ):
            _run(help_command, env=venv_command_env)

        # 'request templates list' discovers project_root by walking up from
        # cwd (not a --project-root flag), so pin cwd to an isolated,
        # override-free directory to prove package-resource resolution
        # rather than accidentally inheriting this repo's own overrides.
        # cwd alone is not sufficient: also neutralize LRH_TEMPLATE_DIR and
        # XDG_CONFIG_HOME/HOME so a maintainer's local template overrides
        # can't leak into the smoke venv and produce a false failure.
        template_list_cwd = venv_root / "template-list-cwd"
        template_list_cwd.mkdir()
        template_list_env = _override_free_environment(
            venv_command_env, fake_home=template_list_cwd
        )
        template_list_output = _run(
            [str(lrh_bin), "request", "templates", "list"],
            cwd=template_list_cwd,
            env=template_list_env,
        )
        _check_template_sources_are_package(template_list_output)

        # Exercise bootstrap-template package-resource loading and a real
        # end-to-end 'snapshot' run against real project state, not --help.
        init_project_root = venv_root / "smoke-project"
        init_project_root.mkdir()
        _run(
            [
                str(lrh_bin),
                "project",
                "init",
                "--profile",
                "minimal",
                "--project-root",
                str(init_project_root),
            ],
            env=venv_command_env,
        )
        _run(
            [
                str(lrh_bin),
                "snapshot",
                "project",
                "--project-root",
                str(init_project_root),
                "--stdout",
            ],
            env=venv_command_env,
        )

        if normalized_version:
            expected_line = f"lrh {normalized_version}"
            if version_output.splitlines()[-1].strip() != expected_line:
                raise ReleaseSmokeError(
                    "installed CLI version mismatch: "
                    f"expected '{expected_line}', got '{version_output}'"
                )
    finally:
        if preserve:
            print(f"Preserved smoke environment: {venv_root}")
        else:
            shutil.rmtree(venv_root, ignore_errors=True)

    print("release smoke passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return run_release_smoke(
            args.expected_version,
            preserve=args.preserve,
            diagnose=args.diagnose,
            strict_isolation=args.strict_isolation,
        )
    except ReleaseSmokeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

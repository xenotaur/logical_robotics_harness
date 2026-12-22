"""Path helpers shared by Meta resolution, profiles and assist templates.

This module imports nothing from LRH, so any of them can use it.
"""

from __future__ import annotations

import pathlib


def normalize_path(path: pathlib.Path) -> pathlib.Path:
    """Return a canonical absolute path for stable cross-platform comparisons."""
    return path.expanduser().resolve()


def configured_path(
    *,
    parsed: dict[str, object],
    key: str,
    base_dir: pathlib.Path,
    default: pathlib.Path,
) -> pathlib.Path:
    """Return the ``[paths]`` value ``key`` of a parsed config, or ``default``."""
    paths_data = parsed.get("paths")
    if not isinstance(paths_data, dict):
        return normalize_path(default)
    value = paths_data.get(key)
    if not isinstance(value, str) or not value.strip():
        return normalize_path(default)
    path_value = pathlib.Path(value).expanduser()
    if path_value.is_absolute():
        return normalize_path(path_value)
    return normalize_path(base_dir / path_value)


def xdg_config_path(environ: dict[str, str]) -> pathlib.Path:
    """Return the global config file path under ``environ``."""
    xdg_config_home = environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return pathlib.Path(xdg_config_home).expanduser() / "lrh" / "config.toml"
    return pathlib.Path("~/.config/lrh/config.toml").expanduser()


def xdg_state_path(environ: dict[str, str]) -> pathlib.Path:
    """Return the global state root under ``environ``."""
    xdg_state_home = environ.get("XDG_STATE_HOME")
    if xdg_state_home:
        return pathlib.Path(xdg_state_home).expanduser() / "lrh"
    return pathlib.Path("~/.local/state/lrh").expanduser()


def xdg_cache_path(environ: dict[str, str]) -> pathlib.Path:
    """Return the global cache root under ``environ``."""
    xdg_cache_home = environ.get("XDG_CACHE_HOME")
    if xdg_cache_home:
        return pathlib.Path(xdg_cache_home).expanduser() / "lrh"
    return pathlib.Path("~/.cache/lrh").expanduser()


def user_config_template_dir(
    environ: dict[str, str],
    *,
    use_process_home_fallback: bool,
) -> pathlib.Path | None:
    """Return the default user-global assist template directory, if configured."""
    xdg_config_home = environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return pathlib.Path(xdg_config_home) / "lrh" / "templates"

    home = environ.get("HOME")
    if home:
        return pathlib.Path(home) / ".config" / "lrh" / "templates"
    if use_process_home_fallback:
        return pathlib.Path.home() / ".config" / "lrh" / "templates"
    return None

"""Resolve where a named LRH profile keeps its files.

This module is the reference implementation of the profile layout. LRH Console
implements the path part of the same contract in Rust, and both are checked
against ``tests/fixtures/meta/profile_layout.json``.

Layout contract:

- A name must fully match ``[a-z0-9][a-z0-9_-]{0,31}``. No name, an empty
  name, or ``default`` selects the default profile.
- The default profile keeps the locations LRH uses without profiles. They are
  the locations used when no config file overrides them.
- A named profile is one self-contained directory,
  ``<config home>/lrh/profiles/<name>/``, holding ``config.toml``, ``state/``,
  ``cache/``, ``templates/`` and ``projects/``.
- ``<config home>`` is ``XDG_CONFIG_HOME`` when it is an absolute path, else
  ``.config`` under ``HOME`` from the given environment, else under the process
  home directory. Relative values are ignored.
- Every path of a named profile must stay inside its directory once symlinks
  are resolved, and the directory itself must not be a symlink. Returned
  paths have symlinks resolved.
"""

from __future__ import annotations

import dataclasses
import pathlib
import re

from lrh.meta import paths

DEFAULT_PROFILE = "default"
PROFILE_ENV_VAR = "LRH_PROFILE"

_NAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")


class MetaProfileError(RuntimeError):
    """Raised when a profile name or a profile path is not acceptable."""


@dataclasses.dataclass(frozen=True)
class ProfilePaths:
    """The locations of one profile.

    ``root`` is the profile directory, or ``None`` for the default profile,
    whose files are spread over the usual config, state and cache roots.
    """

    name: str
    root: pathlib.Path | None
    config_path: pathlib.Path
    state_dir: pathlib.Path
    cache_dir: pathlib.Path
    templates_dir: pathlib.Path


@dataclasses.dataclass(frozen=True)
class ProfileWorkspacePaths:
    """The workspace paths of a named profile's ``config.toml``."""

    config_dir: pathlib.Path
    catalog_root: pathlib.Path
    projects_dir: pathlib.Path
    state_dir: pathlib.Path
    cache_dir: pathlib.Path


def selected_name(flag: str | None, environ: dict[str, str]) -> str | None:
    """Return the named profile selected by ``flag`` or ``LRH_PROFILE``.

    A flag wins over the environment. No value, an empty value and ``default``
    all mean that no named profile is selected, and give ``None``.
    """
    name = environ.get(PROFILE_ENV_VAR) if flag is None else flag
    if not name or name == DEFAULT_PROFILE:
        return None
    return name


def resolve_profile(name: str | None, environ: dict[str, str]) -> ProfilePaths:
    """Return the locations of profile ``name`` under ``environ``.

    Nothing is created or read; only symlinks are followed.

    Raises:
      MetaProfileError: if the name is invalid, or a named profile's directory
        or one of its files leads outside the profile.
    """
    if not name or name == DEFAULT_PROFILE:
        return _default_profile(environ)
    if _NAME_PATTERN.fullmatch(name) is None:
        raise MetaProfileError(
            f"invalid profile name {name!r}: use 1 to 32 lower-case letters, "
            "digits, '-' or '_', starting with a letter or digit"
        )

    try:
        profiles_dir = _resolve(_config_home(environ) / "lrh" / "profiles")
    except (OSError, RuntimeError, ValueError) as error:
        raise MetaProfileError(f"profiles directory is unusable: {error}") from error
    root = profiles_dir / name
    try:
        linked = root.is_symlink()
    except OSError as error:
        raise MetaProfileError(f"profiles directory is unusable: {error}") from error
    if linked:
        raise MetaProfileError(f"profile directory must not be a symlink: {root}")
    return ProfilePaths(
        name=name,
        root=root,
        config_path=_inside(root, root / "config.toml"),
        state_dir=_inside(root, root / "state"),
        cache_dir=_inside(root, root / "cache"),
        templates_dir=_inside(root, root / "templates"),
    )


def profile_workspace_paths(
    profile: ProfilePaths, parsed: dict[str, object]
) -> ProfileWorkspacePaths:
    """Return the workspace paths for a named profile's parsed ``config.toml``.

    Relative values are taken from the profile directory. A missing value gets
    a default inside the profile, never the shared state or cache root.

    Args:
      profile: A named profile, as returned by ``resolve_profile``.
      parsed: The parsed TOML of its ``config.toml``.

    Raises:
      MetaProfileError: for the default profile, or if any path leads outside
        the profile directory.
    """
    root = profile.root
    if root is None:
        raise MetaProfileError("the default profile has no profile directory")

    def configured(key: str, default: pathlib.Path) -> pathlib.Path:
        try:
            path = paths.configured_path(
                parsed=parsed, key=key, base_dir=root, default=default
            )
        except (OSError, RuntimeError, ValueError) as error:
            raise _unusable(root, key, error) from error
        return _inside(root, path, key=key)

    catalog_root = configured("catalog_root", root)
    return ProfileWorkspacePaths(
        config_dir=configured("config_dir", root),
        catalog_root=catalog_root,
        projects_dir=configured("projects_dir", catalog_root / "projects"),
        state_dir=configured("state_dir", profile.state_dir),
        cache_dir=configured("cache_dir", profile.cache_dir),
    )


def _default_profile(environ: dict[str, str]) -> ProfilePaths:
    config_path = paths.normalize_path(paths.xdg_config_path(environ))
    state_root = paths.normalize_path(paths.xdg_state_path(environ))
    cache_root = paths.normalize_path(paths.xdg_cache_path(environ))
    templates_dir = paths.user_config_template_dir(
        environ, use_process_home_fallback=True
    )
    return ProfilePaths(
        name=DEFAULT_PROFILE,
        root=None,
        config_path=config_path,
        state_dir=paths.normalize_path(state_root / "private" / "state"),
        cache_dir=paths.normalize_path(cache_root / "cache"),
        templates_dir=templates_dir,
    )


def _config_home(environ: dict[str, str]) -> pathlib.Path:
    configured = pathlib.Path(environ.get("XDG_CONFIG_HOME", ""))
    if configured.is_absolute():
        return configured
    home = pathlib.Path(environ.get("HOME", ""))
    if not home.is_absolute():
        home = pathlib.Path.home()
    return home / ".config"


def _resolve(path: pathlib.Path) -> pathlib.Path:
    """Return ``path`` with symlinks resolved, or raise if it cannot be."""
    resolved = paths.normalize_path(path)
    # A resolved path has no symlinks left in it. Python 3.13 and later leave a
    # symlink loop in place instead of raising.
    if any(part.is_symlink() for part in (resolved, *resolved.parents)):
        raise RuntimeError(f"symlink loop at {resolved}")
    return resolved


def _inside(
    root: pathlib.Path, path: pathlib.Path, *, key: str | None = None
) -> pathlib.Path:
    """Return ``path`` resolved, if it stays within the profile ``root``."""
    what = key or path.name
    try:
        resolved = _resolve(path)
    except (OSError, RuntimeError, ValueError) as error:
        raise _unusable(root, what, error) from error
    if not resolved.is_relative_to(root):
        raise MetaProfileError(
            f"profile path {what} leads outside the profile directory {root}: "
            f"{resolved}"
        )
    return resolved


def _unusable(root: pathlib.Path, what: str, reason: object) -> MetaProfileError:
    return MetaProfileError(f"profile path {what} under {root} is unusable: {reason}")

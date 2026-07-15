"""Load settings from INI files and environment variables.

Precedence (highest wins): environment variable -> explicit config file
-> default user config file -> built-in defaults.
"""
from __future__ import annotations

import configparser
import os
from pathlib import Path

from ..core.errors import ConfigError
from .aliases import Aliases
from .defaults import Settings

_DEFAULTS_FILE = "termfile.conf"
_BOOL_FIELDS = {
    "show_hidden", "color", "confirm_delete", "use_trash", "preview_enabled",
    "show_size", "show_mtime", "detail_columns", "preview_panel",
}
_INT_FIELDS = {"preview_max_bytes"}
_FLOAT_FIELDS = {"preview_ratio"}
_STRING_FIELDS = {
    "sort_mode", "statusline_format", "timestamp_format",
    "key_quit", "key_up", "key_down", "key_enter", "key_parent", "key_copy",
    "key_cut", "key_paste", "key_delete", "key_rename", "key_mkdir",
    "key_hidden", "key_search", "key_command", "key_help", "key_select",
    "key_sort", "key_quit_alt",
}
_SORT_MODES = ("name", "size", "mtime", "ext", "type")


def default_config_path() -> Path:
    """Return ``$XDG_CONFIG_HOME/termfile/termfile.conf``."""
    base = os.environ.get("XDG_CONFIG_HOME")
    root = Path(base) / "termfile" if base else Path.home() / ".config" / "termfile"
    return root / _DEFAULTS_FILE


def load_settings(
    explicit_path: str | os.PathLike | None = None,
    env: dict | None = None,
) -> Settings:
    """Load settings with the documented precedence."""
    env = env if env is not None else os.environ
    settings = Settings()

    candidates: list[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    else:
        candidates.append(default_config_path())

    parser = configparser.ConfigParser()
    for candidate in candidates:
        if candidate.exists():
            try:
                parser.read(candidate, encoding="utf-8")
            except configparser.Error as exc:
                raise ConfigError(f"cannot parse {candidate}: {exc}") from exc

    if parser.has_section("general"):
        section = parser["general"]
        for key, value in section.items():
            _apply(settings, key, value)

    # Environment overrides use the TERMFILE_ prefix.
    for key in _STRING_FIELDS | _BOOL_FIELDS | _INT_FIELDS | _FLOAT_FIELDS:
        env_key = "TERMFILE_" + key.upper()
        if env_key in env:
            _apply(settings, key, env[env_key])

    return settings


def load_aliases(explicit_path: str | os.PathLike | None = None) -> Aliases:
    """Load ``[aliases]`` from the same config sources as settings."""
    aliases = Aliases()
    candidates = [Path(explicit_path)] if explicit_path else [default_config_path()]
    parser = configparser.ConfigParser()
    for candidate in candidates:
        if candidate.exists():
            try:
                parser.read(candidate, encoding="utf-8")
            except configparser.Error:
                continue
    if parser.has_section("aliases"):
        aliases.from_ini_section(parser["aliases"])
    return aliases


def _apply(settings: Settings, key: str, value: str) -> None:
    key = key.strip().lower()
    try:
        if key in _BOOL_FIELDS:
            setattr(settings, key, value.strip().lower() in ("1", "true", "yes", "on"))
        elif key in _INT_FIELDS:
            parsed = int(value)
            if key == "preview_max_bytes" and parsed < 0:
                raise ValueError("preview_max_bytes must be non-negative")
            setattr(settings, key, parsed)
        elif key in _FLOAT_FIELDS:
            parsed = float(value)
            if key == "preview_ratio" and not 0.0 <= parsed <= 1.0:
                raise ValueError("preview_ratio must be between 0 and 1")
            setattr(settings, key, parsed)
        elif key in _STRING_FIELDS or hasattr(settings, key):
            if key == "sort_mode" and value.strip() not in _SORT_MODES:
                raise ValueError(f"unknown sort mode: {value.strip()}")
            setattr(settings, key, value.strip())
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"invalid value for {key}: {value!r}") from exc

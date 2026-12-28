"""Layered configuration loader mirroring Java ConfigLoader.

Priority: runtime overrides (CLI/pytest) -> environment variables ->
config.local.properties -> config.<profile>.properties (comma-separated) ->
config.properties.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Optional

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_CONFIG_DIR = _PROJECT_ROOT / "config"

_PROPS: Dict[str, str] = {}
_OVERRIDES: Dict[str, str] = {}
_LOADED = False


def project_root() -> Path:
    """Return the root directory of the Python project."""
    return _PROJECT_ROOT


def config_dir() -> Path:
    """Return the directory holding *.properties files."""
    return _CONFIG_DIR


def _unescape_properties_value(raw: str) -> str:
    """Handle common Java .properties escape sequences (\\\\ -> \\, \\: -> :, \\= -> =)."""
    out = []
    i = 0
    length = len(raw)
    while i < length:
        ch = raw[i]
        if ch == "\\" and i + 1 < length:
            nxt = raw[i + 1]
            if nxt == "n":
                out.append("\n")
            elif nxt == "r":
                out.append("\r")
            elif nxt == "t":
                out.append("\t")
            else:
                out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _load_properties_file(path: Path, required: bool = False) -> None:
    if not path.is_file():
        if required:
            raise FileNotFoundError(f"Required config file not found: {path}")
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        sep_idx = -1
        for candidate in ("=", ":"):
            idx = line.find(candidate)
            if idx != -1 and (sep_idx == -1 or idx < sep_idx):
                sep_idx = idx
        if sep_idx == -1:
            key = line.strip()
            value = ""
        else:
            key = line[:sep_idx].strip()
            value = _unescape_properties_value(line[sep_idx + 1 :].strip())
        if key:
            _PROPS[key] = value


def reload_config(profile_override: Optional[str] = None) -> None:
    """Reload configuration files cleanly (useful for pytest CLI options & unit tests)."""
    global _LOADED
    _PROPS.clear()
    _load_properties_file(_CONFIG_DIR / "config.properties", required=True)

    profile = _first_non_blank(
        profile_override,
        _OVERRIDES.get("config.profile"),
        os.environ.get("CONFIG_PROFILE"),
        _PROPS.get("config.profile"),
    )
    if profile:
        for raw_part in profile.split(","):
            normalized = raw_part.strip().lower()
            if normalized:
                _load_properties_file(_CONFIG_DIR / f"config.{normalized}.properties", required=False)

    _load_properties_file(_CONFIG_DIR / "config.local.properties", required=False)
    _LOADED = True


def set_override(key: str, value: Optional[str]) -> None:
    """Set or clear a runtime override (highest priority)."""
    if value is None or not str(value).strip():
        _OVERRIDES.pop(key, None)
    else:
        _OVERRIDES[key] = str(value).strip()


def clear_overrides() -> None:
    """Clear all runtime overrides."""
    _OVERRIDES.clear()


def _ensure_loaded() -> None:
    if not _LOADED:
        reload_config()


def _resolve_value(key: str) -> Optional[str]:
    _ensure_loaded()
    override = _OVERRIDES.get(key)
    if override is not None and override.strip():
        return override

    env_key = key.upper().replace(".", "_")
    env_val = os.environ.get(env_key)
    if env_val is not None and env_val.strip():
        return env_val

    prop_val = _PROPS.get(key)
    if prop_val is not None and prop_val.strip():
        return prop_val
    return None


def get(key: str) -> str:
    """Return a required configuration value or raise KeyError."""
    value = _resolve_value(key)
    if value is None:
        raise KeyError(f"Missing config key: {key}")
    return value.strip()


def get_optional(key: str, default: str = "") -> str:
    """Return an optional configuration value, falling back to default."""
    value = _resolve_value(key)
    return value.strip() if value is not None else default


def get_int(key: str, default: int) -> int:
    """Return an integer configuration value."""
    value = _resolve_value(key)
    if value is None or not value.strip():
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


def get_float(key: str, default: float) -> float:
    """Return a float configuration value."""
    value = _resolve_value(key)
    if value is None or not value.strip():
        return default
    try:
        return float(value.strip())
    except ValueError:
        return default


def get_bool(key: str, default: bool = False) -> bool:
    """Return a boolean configuration value."""
    value = _resolve_value(key)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def build_odbc_connection_string(
    server: str,
    port: int,
    database: str,
    user: str,
    password: str,
    driver: Optional[str] = None,
) -> str:
    """Build a SQL Server ODBC connection string.

    Omits the port when ``server`` uses a named instance (``host\\instance``).
    """
    host = (server or "").strip()
    db = (database or "").strip()
    endpoint = host if "\\" in host else f"{host},{port}"
    odbc_driver = (driver or get_optional("db.odbcDriver", "ODBC Driver 17 for SQL Server")).strip()
    return (
        f"DRIVER={{{odbc_driver}}};"
        f"SERVER={endpoint};"
        f"DATABASE={db};"
        f"UID={user};"
        f"PWD={password};"
        "Encrypt=no;"
        "TrustServerCertificate=yes;"
    )


def _first_non_blank(*candidates: Optional[str]) -> Optional[str]:
    for item in candidates:
        if item is not None and item.strip():
            return item.strip()
    return None

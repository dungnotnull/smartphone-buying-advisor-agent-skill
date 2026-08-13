"""Type-safe configuration loader.

Loads ``config/config.yaml``, validates it against ``config/config.schema.json``
(when ``feature_flags.enable_strict_schema_validation`` is true), and applies
environment overrides using the ``SBA__`` prefix with ``__`` path separator.

Example env override:
    SBA__llm__temperature=0.3   ->   config["llm"]["temperature"] = 0.3
    SBA__feature_flags__enable_ecosystem_tco=false
"""
from __future__ import annotations

import json
import logging
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema  # type: ignore
except ImportError as exc:  # pragma: no cover - dependency check
    raise ImportError("jsonschema is required: pip install jsonschema pyyaml") from exc

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"
CONFIG_SCHEMA_PATH = PROJECT_ROOT / "config" / "config.schema.json"
ENV_PREFIX = "SBA__"

log = logging.getLogger("sba.config")


class ConfigError(Exception):
    """Raised when configuration is missing, malformed, or invalid."""


def _coerce(raw: str, current: Any) -> Any:
    """Coerce a string env value to the type of the existing config value."""
    if isinstance(current, bool):
        return raw.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(current, int):
        return int(raw)
    if isinstance(current, float):
        return float(raw)
    return raw


def _apply_env_overrides(cfg: dict) -> dict:
    for key, value in os.environ.items():
        if not key.startswith(ENV_PREFIX):
            continue
        path = key[len(ENV_PREFIX):].split("__")
        node = cfg
        for part in path[:-1]:
            if not isinstance(node, dict) or part not in node:
                node = None
                break
            node = node[part]
        if isinstance(node, dict) and path[-1] in node:
            node[path[-1]] = _coerce(value, node[path[-1]])
            log.debug("env override %s -> %s", key, node[path[-1]])
    return cfg


def load_config(path: Path | str | None = None) -> dict:
    """Load, validate, and return the system configuration as a plain dict."""
    cfg_path = Path(path) if path else CONFIG_PATH
    if not cfg_path.exists():
        raise ConfigError(f"config file not found: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8-sig") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise ConfigError(f"config root must be a mapping, got {type(cfg).__name__}")

    cfg = _apply_env_overrides(cfg)

    strict = bool(cfg.get("feature_flags", {}).get("enable_strict_schema_validation", True))
    if strict:
        with CONFIG_SCHEMA_PATH.open("r", encoding="utf-8-sig") as fh:
            schema = json.load(fh)
        try:
            jsonschema.validate(instance=cfg, schema=schema)
        except jsonschema.ValidationError as exc:
            raise ConfigError(f"config validation failed: {exc.message}") from exc
    return cfg


class Config:
    """Thin typed accessor wrapping the raw config dict."""

    def __init__(self, raw: dict | None = None) -> None:
        self.raw: dict = raw if raw is not None else load_config()

    # -- generic accessors ------------------------------------------------
    def get(self, *path: str, default: Any = None) -> Any:
        node: Any = self.raw
        for part in path:
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def flag(self, name: str) -> Any:
        return self.raw.get("feature_flags", {}).get(name)

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def catalog_path(self) -> Path:
        return PROJECT_ROOT / self.get("paths", "catalog_path", default="scripts/data/phone_catalog.json")

    @property
    def personas_path(self) -> Path:
        return PROJECT_ROOT / self.get("paths", "personas_path", default="scripts/data/buyer_personas.json")

    def clone(self) -> "Config":
        return Config(deepcopy(self.raw))


def setup_logging(cfg: dict | Config) -> None:
    level_name = cfg.get("project", {}).get("log_level", "INFO") if isinstance(cfg, dict) else (cfg.get("project", "log_level") or "INFO")
    level = getattr(logging, str(level_name).upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )



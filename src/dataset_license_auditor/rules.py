from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping


class RulesError(ValueError):
    """Raised when a rules file is invalid."""


DEFAULT_RULES = {
    "version": 1,
    "allowed_licenses": ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC-BY-4.0", "CC0-1.0"],
    "denied_licenses": ["GPL-3.0", "AGPL-3.0", "CC-BY-NC-4.0", "Proprietary", "Unknown"],
    "license_aliases": {
        "apache 2": "Apache-2.0",
        "apache-2": "Apache-2.0",
        "cc by 4.0": "CC-BY-4.0",
        "public domain": "CC0-1.0",
    },
    "policies": {
        "require_source_url": True,
        "require_attribution_for": ["CC-BY-4.0", "ODC-BY-1.0"],
        "commercial_denied": ["CC-BY-NC-4.0", "Research-Only", "Proprietary"],
        "redistribution_denied": ["Research-Only", "Proprietary"],
    },
    "thresholds": {
        "warn": 25,
        "fail": 60
    },
}


def load_rules(path_text: str) -> dict[str, object]:
    path = Path(path_text)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RulesError(f"{path}: invalid JSON: {exc.msg}") from exc
    except OSError as exc:
        raise RulesError(f"{path}: cannot read file: {exc}") from exc
    validate_rules(raw)
    return raw


def validate_rules(data: object) -> None:
    if not isinstance(data, Mapping):
        raise RulesError("rules must be a JSON object")
    for field in ("allowed_licenses", "denied_licenses"):
        value = data.get(field, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise RulesError(f"{field} must be an array of strings")
    policies = data.get("policies", {})
    if not isinstance(policies, Mapping):
        raise RulesError("policies must be an object")
    thresholds = data.get("thresholds", {})
    if thresholds and not isinstance(thresholds, Mapping):
        raise RulesError("thresholds must be an object")


def canonical_license(license_name: str, rules: Mapping[str, object]) -> str:
    aliases = rules.get("license_aliases", {})
    text = license_name.strip()
    if isinstance(aliases, Mapping):
        mapped = aliases.get(text) or aliases.get(text.lower())
        if mapped:
            return str(mapped)
    return text


def write_default_rules(path_text: str, force: bool = False) -> Path:
    path = Path(path_text)
    if path.exists() and not force:
        raise RulesError(f"{path} already exists; use --force to overwrite")
    path.write_text(json.dumps(DEFAULT_RULES, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable, Mapping

from .models import DatasetRecord


class InventoryError(ValueError):
    """Raised when a dataset inventory row is invalid."""


BOOL_TRUE = {"1", "true", "yes", "y", "on"}
BOOL_FALSE = {"0", "false", "no", "n", "off", ""}


def read_inventory(paths: Iterable[str]) -> list[DatasetRecord]:
    records: list[DatasetRecord] = []
    for path_text in paths:
        path = Path(path_text)
        suffix = path.suffix.lower()
        if suffix == ".csv":
            records.extend(_read_csv(path))
        elif suffix in {".jsonl", ".ndjson"}:
            records.extend(_read_jsonl(path))
        else:
            raise InventoryError(f"{path}: supported inventory formats are .csv and .jsonl")
    if not records:
        raise InventoryError("inventory contains no dataset records")
    return records


def normalize_row(row: Mapping[str, object], source: str = "", line: int = 0) -> DatasetRecord:
    dataset_id = _text(row, "dataset_id") or _text(row, "id")
    name = _text(row, "name")
    license_name = _text(row, "license")
    if not dataset_id:
        raise InventoryError(_where(source, line, "dataset_id is required"))
    if not name:
        raise InventoryError(_where(source, line, "name is required"))
    if not license_name:
        raise InventoryError(_where(source, line, "license is required"))
    return DatasetRecord(
        dataset_id=dataset_id,
        name=name,
        license=license_name,
        source_url=_text(row, "source_url"),
        intended_use=_text(row, "intended_use"),
        commercial_use=_bool(row.get("commercial_use", False), source, line, "commercial_use"),
        redistribution=_bool(row.get("redistribution", False), source, line, "redistribution"),
        attribution_present=_bool(row.get("attribution_present", False), source, line, "attribution_present"),
        owner=_text(row, "owner"),
        team=_text(row, "team"),
        project=_text(row, "project"),
        notes=_text(row, "notes"),
        source=source,
        line=line,
    )


def inspect_records(records: Iterable[DatasetRecord]) -> dict[str, object]:
    rows = list(records)
    licenses = sorted({row.license for row in rows})
    missing_source = sum(1 for row in rows if not row.source_url)
    commercial = sum(1 for row in rows if row.commercial_use)
    redistribution = sum(1 for row in rows if row.redistribution)
    teams = sorted({row.team for row in rows if row.team})
    return {
        "datasets": len(rows),
        "licenses": licenses,
        "teams": teams,
        "commercial_use_rows": commercial,
        "redistribution_rows": redistribution,
        "missing_source_url": missing_source,
    }


def _read_csv(path: Path) -> list[DatasetRecord]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [normalize_row(row, str(path), index) for index, row in enumerate(reader, start=2)]
    except OSError as exc:
        raise InventoryError(f"{path}: cannot read file: {exc}") from exc


def _read_jsonl(path: Path) -> list[DatasetRecord]:
    records: list[DatasetRecord] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise InventoryError(f"{path}:{line_number}: invalid JSON: {exc.msg}") from exc
                if not isinstance(raw, dict):
                    raise InventoryError(f"{path}:{line_number}: JSONL rows must be objects")
                records.append(normalize_row(raw, str(path), line_number))
    except OSError as exc:
        raise InventoryError(f"{path}: cannot read file: {exc}") from exc
    return records


def _text(row: Mapping[str, object], key: str) -> str:
    value = row.get(key, "")
    if value is None:
        return ""
    return str(value).strip()


def _bool(value: object, source: str, line: int, field: str) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in BOOL_TRUE:
        return True
    if text in BOOL_FALSE:
        return False
    raise InventoryError(_where(source, line, f"{field} must be boolean-like"))


def _where(source: str, line: int, message: str) -> str:
    if source and line:
        return f"{source}:{line}: {message}"
    return message

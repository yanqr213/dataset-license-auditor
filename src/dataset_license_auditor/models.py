from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DatasetRecord:
    dataset_id: str
    name: str
    license: str
    source_url: str = ""
    intended_use: str = ""
    commercial_use: bool = False
    redistribution: bool = False
    attribution_present: bool = False
    owner: str = ""
    team: str = ""
    project: str = ""
    notes: str = ""
    source: str = ""
    line: int = 0


@dataclass(frozen=True)
class AuditFinding:
    code: str
    severity: str
    message: str
    points: int


@dataclass(frozen=True)
class AuditResult:
    record: DatasetRecord
    risk_score: int
    risk_level: str
    findings: tuple[AuditFinding, ...]


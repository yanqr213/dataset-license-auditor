from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Mapping, Sequence

from .models import AuditFinding, AuditResult, DatasetRecord
from .rules import canonical_license


SEVERITY_POINTS = {"info": 5, "warn": 15, "high": 35, "critical": 60}


def audit_records(records: Iterable[DatasetRecord], rules: Mapping[str, object]) -> list[AuditResult]:
    return [audit_record(record, rules) for record in records]


def audit_record(record: DatasetRecord, rules: Mapping[str, object]) -> AuditResult:
    findings: list[AuditFinding] = []
    license_name = canonical_license(record.license, rules)
    allowed = _set(rules.get("allowed_licenses", []))
    denied = _set(rules.get("denied_licenses", []))
    policies = rules.get("policies", {})
    if not isinstance(policies, Mapping):
        policies = {}

    if license_name in denied:
        findings.append(_finding("license_denied", "critical", f"License {license_name} is denied."))
    elif allowed and license_name not in allowed:
        findings.append(_finding("license_not_allowed", "high", f"License {license_name} is not in the allow list."))

    if policies.get("require_source_url", True) and not record.source_url:
        findings.append(_finding("missing_source_url", "high", "Source URL is missing."))

    attribution_required = _set(policies.get("require_attribution_for", []))
    if license_name in attribution_required and not record.attribution_present:
        findings.append(_finding("missing_attribution", "high", f"License {license_name} requires attribution evidence."))

    commercial_denied = _set(policies.get("commercial_denied", []))
    if record.commercial_use and license_name in commercial_denied:
        findings.append(_finding("commercial_use_denied", "critical", f"Commercial use is not allowed for {license_name}."))

    redistribution_denied = _set(policies.get("redistribution_denied", []))
    if record.redistribution and license_name in redistribution_denied:
        findings.append(_finding("redistribution_denied", "critical", f"Redistribution is not allowed for {license_name}."))

    if not record.owner:
        findings.append(_finding("missing_owner", "warn", "Dataset owner is missing."))
    if not record.team:
        findings.append(_finding("missing_team", "info", "Dataset team is missing."))
    if not record.project:
        findings.append(_finding("missing_project", "info", "Dataset project is missing."))

    score = min(100, sum(item.points for item in findings))
    return AuditResult(record=record, risk_score=score, risk_level=risk_level(score), findings=tuple(findings))


def risk_level(score: int) -> str:
    if score >= 60:
        return "fail"
    if score >= 25:
        return "warn"
    return "pass"


def summarize(results: Sequence[AuditResult], dimensions: Sequence[str] = ("team", "project", "owner")) -> dict[str, object]:
    by_dimension: dict[str, dict[str, dict[str, object]]] = {}
    for dimension in dimensions:
        buckets: dict[str, list[AuditResult]] = defaultdict(list)
        for result in results:
            buckets[getattr(result.record, dimension) or "unassigned"].append(result)
        by_dimension[dimension] = {
            key: _bucket_summary(items)
            for key, items in sorted(buckets.items())
        }
    return {
        "datasets": len(results),
        "fail": sum(1 for result in results if result.risk_level == "fail"),
        "warn": sum(1 for result in results if result.risk_level == "warn"),
        "pass": sum(1 for result in results if result.risk_level == "pass"),
        "max_score": max((result.risk_score for result in results), default=0),
        "by_dimension": by_dimension,
    }


def evaluate_threshold(results: Sequence[AuditResult], rules: Mapping[str, object], fail_score: int | None = None) -> bool:
    threshold = fail_score if fail_score is not None else _threshold(rules, "fail", 60)
    return any(result.risk_score >= threshold for result in results)


def _bucket_summary(items: Sequence[AuditResult]) -> dict[str, object]:
    return {
        "datasets": len(items),
        "fail": sum(1 for item in items if item.risk_level == "fail"),
        "warn": sum(1 for item in items if item.risk_level == "warn"),
        "pass": sum(1 for item in items if item.risk_level == "pass"),
        "max_score": max((item.risk_score for item in items), default=0),
    }


def _threshold(rules: Mapping[str, object], key: str, fallback: int) -> int:
    thresholds = rules.get("thresholds", {})
    if isinstance(thresholds, Mapping):
        try:
            return int(thresholds.get(key, fallback))
        except (TypeError, ValueError):
            return fallback
    return fallback


def _finding(code: str, severity: str, message: str) -> AuditFinding:
    return AuditFinding(code=code, severity=severity, message=message, points=SEVERITY_POINTS[severity])


def _set(value: object) -> set[str]:
    if isinstance(value, list):
        return {str(item).strip() for item in value if str(item).strip()}
    return set()

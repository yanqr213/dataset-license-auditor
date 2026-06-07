from __future__ import annotations

import csv
import io
import json
from typing import Mapping, Sequence

from .audit import summarize
from .models import AuditResult
from .rules import canonical_license


def build_report(results: Sequence[AuditResult], rules: Mapping[str, object]) -> dict[str, object]:
    return {
        "summary": summarize(results),
        "datasets": [_result_dict(result, rules) for result in results],
    }


def render_report(report: Mapping[str, object], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if fmt == "csv":
        return render_csv(report)
    if fmt == "markdown":
        return render_markdown(report)
    raise ValueError(f"unsupported report format: {fmt}")


def render_csv(report: Mapping[str, object]) -> str:
    output = io.StringIO()
    fields = [
        "dataset_id",
        "name",
        "license",
        "risk_level",
        "risk_score",
        "team",
        "project",
        "owner",
        "findings",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in report.get("datasets", []):
        if isinstance(row, Mapping):
            writer.writerow({field: row.get(field, "") for field in fields})
    return output.getvalue()


def render_markdown(report: Mapping[str, object]) -> str:
    summary = report.get("summary", {})
    if not isinstance(summary, Mapping):
        summary = {}
    lines = [
        "# Dataset License Audit Report",
        "",
        "## Summary",
        "",
        f"- Datasets: {summary.get('datasets', 0)}",
        f"- Pass: {summary.get('pass', 0)}",
        f"- Warn: {summary.get('warn', 0)}",
        f"- Fail: {summary.get('fail', 0)}",
        f"- Max score: {summary.get('max_score', 0)}",
        "",
        "## Dataset Findings",
        "",
        "| Dataset | License | Risk | Score | Findings |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for row in report.get("datasets", []):
        if not isinstance(row, Mapping):
            continue
        lines.append(
            "| {name} | {license} | {risk_level} | {risk_score} | {findings} |".format(
                name=_escape(row.get("name", "")),
                license=_escape(row.get("license", "")),
                risk_level=_escape(row.get("risk_level", "")),
                risk_score=row.get("risk_score", 0),
                findings=_escape(row.get("findings", "")),
            )
        )
    lines.extend(["", "## Dimension Summary", ""])
    by_dimension = summary.get("by_dimension", {})
    if isinstance(by_dimension, Mapping):
        for dimension, buckets in by_dimension.items():
            lines.extend([f"### {dimension}", "", "| Value | Datasets | Pass | Warn | Fail | Max score |", "| --- | ---: | ---: | ---: | ---: | ---: |"])
            if isinstance(buckets, Mapping):
                for value, bucket in buckets.items():
                    if isinstance(bucket, Mapping):
                        lines.append(
                            f"| {_escape(value)} | {bucket.get('datasets', 0)} | {bucket.get('pass', 0)} | {bucket.get('warn', 0)} | {bucket.get('fail', 0)} | {bucket.get('max_score', 0)} |"
                        )
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _result_dict(result: AuditResult, rules: Mapping[str, object]) -> dict[str, object]:
    record = result.record
    return {
        "dataset_id": record.dataset_id,
        "name": record.name,
        "license": canonical_license(record.license, rules),
        "source_url": record.source_url,
        "intended_use": record.intended_use,
        "commercial_use": record.commercial_use,
        "redistribution": record.redistribution,
        "attribution_present": record.attribution_present,
        "owner": record.owner,
        "team": record.team,
        "project": record.project,
        "risk_score": result.risk_score,
        "risk_level": result.risk_level,
        "findings": "; ".join(f"{finding.code}: {finding.message}" for finding in result.findings),
        "finding_codes": [finding.code for finding in result.findings],
    }


def _escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")

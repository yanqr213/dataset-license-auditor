import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from dataset_license_auditor.audit import audit_record, audit_records, evaluate_threshold, risk_level, summarize
from dataset_license_auditor.cli import EXIT_ERROR, EXIT_OK, EXIT_THRESHOLD, main
from dataset_license_auditor.inventory import normalize_row
from dataset_license_auditor.reports import build_report, render_report


RULES = {
    "allowed_licenses": ["MIT", "CC-BY-4.0"],
    "denied_licenses": ["Research-Only", "Unknown"],
    "policies": {
        "require_source_url": True,
        "require_attribution_for": ["CC-BY-4.0"],
        "commercial_denied": ["Research-Only"],
        "redistribution_denied": ["Research-Only", "Unknown"],
    },
    "thresholds": {"fail": 60},
}


class AuditReportsCliTests(unittest.TestCase):
    def record(self, **updates):
        row = {
            "dataset_id": "d1",
            "name": "Dataset",
            "license": "MIT",
            "source_url": "https://datasets.local/d1",
            "commercial_use": False,
            "redistribution": False,
            "attribution_present": False,
            "owner": "Ada",
            "team": "ai",
            "project": "eval",
        }
        row.update(updates)
        return normalize_row(row)

    def run_cli(self, args):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return main(args)

    def test_clean_record_passes(self):
        result = audit_record(self.record(), RULES)
        self.assertEqual(result.risk_level, "pass")
        self.assertEqual(result.risk_score, 0)

    def test_denied_license_fails(self):
        result = audit_record(self.record(license="Research-Only", commercial_use=True), RULES)
        self.assertEqual(result.risk_level, "fail")
        self.assertIn("license_denied", [finding.code for finding in result.findings])
        self.assertIn("commercial_use_denied", [finding.code for finding in result.findings])

    def test_missing_source_warns_or_fails_with_other_findings(self):
        result = audit_record(self.record(source_url="", owner=""), RULES)
        codes = [finding.code for finding in result.findings]
        self.assertIn("missing_source_url", codes)
        self.assertIn("missing_owner", codes)

    def test_attribution_required(self):
        result = audit_record(self.record(license="CC-BY-4.0", attribution_present=False), RULES)
        self.assertIn("missing_attribution", [finding.code for finding in result.findings])

    def test_redistribution_denied(self):
        result = audit_record(self.record(license="Unknown", redistribution=True), RULES)
        self.assertIn("redistribution_denied", [finding.code for finding in result.findings])

    def test_unknown_license_not_allowed(self):
        result = audit_record(self.record(license="Custom-Internal"), RULES)
        self.assertIn("license_not_allowed", [finding.code for finding in result.findings])

    def test_risk_level_boundaries(self):
        self.assertEqual(risk_level(0), "pass")
        self.assertEqual(risk_level(25), "warn")
        self.assertEqual(risk_level(60), "fail")

    def test_summarize_dimensions(self):
        results = audit_records([self.record(team="ai"), self.record(dataset_id="d2", team="", owner="")], RULES)
        summary = summarize(results)
        self.assertEqual(summary["datasets"], 2)
        self.assertIn("unassigned", summary["by_dimension"]["team"])

    def test_evaluate_threshold(self):
        results = audit_records([self.record(license="Research-Only", commercial_use=True)], RULES)
        self.assertTrue(evaluate_threshold(results, RULES))

    def test_render_json_report(self):
        report = build_report(audit_records([self.record()], RULES), RULES)
        parsed = json.loads(render_report(report, "json"))
        self.assertEqual(parsed["summary"]["datasets"], 1)

    def test_render_csv_report(self):
        report = build_report(audit_records([self.record()], RULES), RULES)
        csv_text = render_report(report, "csv")
        self.assertIn("dataset_id,name,license", csv_text)

    def test_render_markdown_report(self):
        report = build_report(audit_records([self.record()], RULES), RULES)
        markdown = render_report(report, "markdown")
        self.assertIn("# Dataset License Audit Report", markdown)
        self.assertIn("Dimension Summary", markdown)

    def test_cli_init_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.json"
            self.assertEqual(self.run_cli(["init-rules", "--output", str(path)]), EXIT_OK)
            self.assertTrue(path.exists())

    def test_cli_inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = Path(tmp) / "datasets.csv"
            inventory.write_text("dataset_id,name,license\nd1,One,MIT\n", encoding="utf-8")
            self.assertEqual(self.run_cli(["inspect", "--inventory", str(inventory)]), EXIT_OK)

    def test_cli_audit_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = Path(tmp) / "datasets.csv"
            rules = Path(tmp) / "rules.json"
            output = Path(tmp) / "audit.md"
            inventory.write_text("dataset_id,name,license,source_url,owner,team,project\nd1,One,MIT,https://datasets.local/d1,Ada,ai,eval\n", encoding="utf-8")
            rules.write_text(json.dumps(RULES), encoding="utf-8")
            code = self.run_cli(["audit", "--inventory", str(inventory), "--rules", str(rules), "--output", str(output)])
            self.assertEqual(code, EXIT_OK)
            self.assertIn("One", output.read_text(encoding="utf-8"))

    def test_cli_check_returns_threshold_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = Path(tmp) / "datasets.csv"
            rules = Path(tmp) / "rules.json"
            inventory.write_text("dataset_id,name,license,commercial_use\nd1,One,Research-Only,true\n", encoding="utf-8")
            rules.write_text(json.dumps(RULES), encoding="utf-8")
            code = self.run_cli(["check", "--inventory", str(inventory), "--rules", str(rules), "--format", "json"])
            self.assertEqual(code, EXIT_THRESHOLD)

    def test_cli_error_for_missing_file(self):
        self.assertEqual(self.run_cli(["inspect", "--inventory", "missing.csv"]), EXIT_ERROR)

    def test_cli_fail_score_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = Path(tmp) / "datasets.csv"
            rules = Path(tmp) / "rules.json"
            inventory.write_text("dataset_id,name,license,source_url\nd1,One,Custom,https://datasets.local/d1\n", encoding="utf-8")
            rules.write_text(json.dumps(RULES), encoding="utf-8")
            self.assertEqual(self.run_cli(["check", "--inventory", str(inventory), "--rules", str(rules), "--fail-score", "30"]), EXIT_THRESHOLD)


if __name__ == "__main__":
    unittest.main()

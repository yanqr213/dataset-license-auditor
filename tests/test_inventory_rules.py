import json
import tempfile
import unittest
from pathlib import Path

from dataset_license_auditor.inventory import InventoryError, inspect_records, normalize_row, read_inventory
from dataset_license_auditor.rules import RulesError, canonical_license, load_rules, validate_rules, write_default_rules


class InventoryRulesTests(unittest.TestCase):
    def test_normalize_row_requires_id(self):
        with self.assertRaises(InventoryError):
            normalize_row({"name": "Data", "license": "MIT"})

    def test_normalize_row_requires_license(self):
        with self.assertRaises(InventoryError):
            normalize_row({"dataset_id": "d1", "name": "Data"})

    def test_boolean_parsing(self):
        record = normalize_row({"dataset_id": "d1", "name": "Data", "license": "MIT", "commercial_use": "yes"})
        self.assertTrue(record.commercial_use)

    def test_boolean_rejects_unknown(self):
        with self.assertRaises(InventoryError):
            normalize_row({"dataset_id": "d1", "name": "Data", "license": "MIT", "redistribution": "maybe"})

    def test_read_csv_and_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "datasets.csv"
            jsonl_path = Path(tmp) / "datasets.jsonl"
            csv_path.write_text("dataset_id,name,license\nd1,One,MIT\n", encoding="utf-8")
            jsonl_path.write_text(json.dumps({"dataset_id": "d2", "name": "Two", "license": "Apache-2.0"}) + "\n", encoding="utf-8")
            records = read_inventory([str(csv_path), str(jsonl_path)])
        self.assertEqual([item.dataset_id for item in records], ["d1", "d2"])

    def test_read_inventory_rejects_unknown_extension(self):
        with self.assertRaises(InventoryError):
            read_inventory(["datasets.txt"])

    def test_inspect_records(self):
        records = [normalize_row({"dataset_id": "d1", "name": "One", "license": "MIT", "team": "ai"})]
        summary = inspect_records(records)
        self.assertEqual(summary["datasets"], 1)
        self.assertEqual(summary["teams"], ["ai"])

    def test_validate_rules_rejects_bad_allowed(self):
        with self.assertRaises(RulesError):
            validate_rules({"allowed_licenses": "MIT"})

    def test_canonical_license_alias(self):
        rules = {"license_aliases": {"apache 2": "Apache-2.0"}}
        self.assertEqual(canonical_license("apache 2", rules), "Apache-2.0")

    def test_write_and_load_default_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.json"
            write_default_rules(str(path))
            rules = load_rules(str(path))
        self.assertIn("MIT", rules["allowed_licenses"])


if __name__ == "__main__":
    unittest.main()

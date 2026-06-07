# Example Commands

```powershell
python -m pip install -e .
dla inspect --inventory examples\datasets.csv
dla audit --inventory examples\datasets.csv --rules examples\rules.json --format markdown
dla audit --inventory examples\datasets.jsonl --rules examples\rules.json --format json --output audit-report.json
dla check --inventory examples\datasets.csv --rules examples\rules.json
dla init-rules --output scratch\rules.json
```

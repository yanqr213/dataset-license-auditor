from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .audit import audit_records, evaluate_threshold
from .inventory import InventoryError, inspect_records, read_inventory
from .reports import build_report, render_report
from .rules import RulesError, load_rules, write_default_rules


EXIT_OK = 0
EXIT_ERROR = 1
EXIT_THRESHOLD = 2


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init-rules":
            write_default_rules(args.output, args.force)
            print(f"wrote {args.output}")
            return EXIT_OK
        if args.command == "inspect":
            records = read_inventory(args.inventory)
            print(json.dumps(inspect_records(records), indent=2, ensure_ascii=False))
            return EXIT_OK
        if args.command in {"audit", "check"}:
            return _run_audit(args, fail_on_threshold=args.command == "check")
    except (InventoryError, RulesError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    parser.print_help(sys.stderr)
    return EXIT_ERROR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dataset-license-auditor")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("audit", "check"):
        command = subparsers.add_parser(name, help=f"{name} dataset license risks")
        command.add_argument("--inventory", action="append", required=True, help="CSV or JSONL dataset inventory; repeatable")
        command.add_argument("--rules", required=True, help="JSON rules file")
        command.add_argument("--format", choices=("markdown", "json", "csv"), default="markdown")
        command.add_argument("--output")
        command.add_argument("--fail-score", type=int, help="override fail score threshold for check")

    inspect = subparsers.add_parser("inspect", help="summarize inventory inputs without applying rules")
    inspect.add_argument("--inventory", action="append", required=True)

    init = subparsers.add_parser("init-rules", help="write a starter rules.json")
    init.add_argument("--output", default="rules.json")
    init.add_argument("--force", action="store_true")

    return parser


def _run_audit(args: argparse.Namespace, fail_on_threshold: bool) -> int:
    records = read_inventory(args.inventory)
    rules = load_rules(args.rules)
    results = audit_records(records, rules)
    report = build_report(results, rules)
    text = render_report(report, args.format)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    if fail_on_threshold and evaluate_threshold(results, rules, args.fail_score):
        return EXIT_THRESHOLD
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())

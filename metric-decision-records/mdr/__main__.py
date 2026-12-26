"""python -m mdr [folder] [--today YYYY-MM-DD]"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .checks import check_consumer, check_record
from .probe import Probe
from .records import load_consumers, load_record


def run(root: Path, today: date):
    findings = []
    consumers = load_consumers(root / "consumers")
    for path in sorted((root / "decisions").glob("*.yaml")):
        record = load_record(path)
        if record.status != "accepted":
            continue
        metric_sql = (root / "metrics" / f"{record.metric}.sql").read_text(encoding="utf-8")
        probe, fanout = Probe(record.metric, metric_sql), Probe(record.metric, metric_sql, rows_per_customer=2)
        findings += check_record(record, probe, today)
        for consumer in consumers:
            findings += check_consumer(consumer, record, probe, fanout)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(prog="mdr")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    findings = run(args.root, args.today)
    for f in findings:
        print(f"{f.level:<5} {f.subject:<15} {f.rule + '  ' if f.rule else ''}{f.message}")
    blocks = sum(f.level == "BLOCK" for f in findings)
    print(f"\n{blocks} block, {sum(f.level == 'WARN' for f in findings)} warn")
    return 1 if blocks else 0


if __name__ == "__main__":
    sys.exit(main())

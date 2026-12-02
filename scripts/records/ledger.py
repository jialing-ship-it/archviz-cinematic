#!/usr/bin/env python3
"""Cost view over run records. Each billing unit is totalled on its own; an unreported charge stays unknown.

  python -m scripts.records.ledger examples/
"""
import sys
from pathlib import Path

from scripts.records.common import load, validate


def summarize(records):
    out = {}
    for r in records:
        problems = validate(r, "run-record")
        if problems:
            raise ValueError(f"{r.get('run_id')}: {problems}")
        unit = r["estimate"]["unit"]
        row = out.setdefault(unit, {"attempts": 0, "completed": 0, "estimated": 0.0, "charged": 0.0, "unknown_charges": 0, "charged_without_completion": 0.0})
        row["attempts"] += 1
        row["completed"] += r["status"] == "completed"
        row["estimated"] += r["estimate"]["amount"]
        charge = r["charge"]["amount"]
        if charge is None:
            row["unknown_charges"] += 1
            continue
        row["charged"] += charge
        if r["status"] != "completed":
            row["charged_without_completion"] += charge
    for row in out.values():
        for k in ("estimated", "charged", "charged_without_completion"):
            row[k] = round(row[k], 4)
    return out


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    records = [load(p) for a in args for p in sorted(Path(a).rglob("run-record*.json"))]
    for unit, row in summarize(records).items():
        print(f"{unit}: " + ", ".join(f"{k}={v}" for k, v in row.items()))


if __name__ == "__main__":
    main()

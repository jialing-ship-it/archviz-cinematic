#!/usr/bin/env python3
"""Validate production records, including the links between them.

  python -m scripts.records.validate examples/            # every record below a folder
  python -m scripts.records.validate path/to/approval.yaml
"""
import sys
from pathlib import Path

from scripts.records.common import kind_of, load, validate


def check_folder(folder):
    """Cross-record rules for one shot folder: same shot, every run backed by an approval, every decision by a run."""
    records = {}
    for p in sorted(Path(folder).iterdir()):
        k = kind_of(p) if p.is_file() else None
        if k:
            records.setdefault(k, []).append((p, load(p)))
    problems = [f"{p}: {m}" for k, items in records.items() for p, d in items for m in validate(d, k)]
    if problems or "shot-brief" not in records:
        return problems, records
    shot = records["shot-brief"][0][1]["shot_id"]
    for k, items in records.items():
        problems += [f"{p}: shot_id {d['shot_id']} does not match the brief ({shot})" for p, d in items if d["shot_id"] != shot]
    approvals = {d["approval_id"]: d for _, d in records.get("approval", [])}
    runs = {d["run_id"]: d for _, d in records.get("run-record", [])}
    used = [d["approval_id"] for d in runs.values()]
    problems += [f"{folder}: approval {a} is used by more than one run" for a in sorted({a for a in used if used.count(a) > 1})]
    for p, d in records.get("run-record", []):
        a = approvals.get(d["approval_id"])
        if not a:
            problems.append(f"{p}: no approval record {d['approval_id']}")
        elif a["approval"]["status"] != "approved":
            problems.append(f"{p}: approval {d['approval_id']} was not approved")
        elif a["request"] != d["request"]:
            problems.append(f"{p}: the submitted request differs from the approved request")
    problems += [f"{p}: no run record {d['run_id']}" for p, d in records.get("review-decision", []) if d["run_id"] not in runs]
    return problems, records


def main(argv=None):
    targets = [Path(a) for a in (argv if argv is not None else sys.argv[1:])]
    if not targets:
        sys.exit(__doc__)
    problems, count = [], 0
    for t in targets:
        if t.is_file():
            count += 1
            problems += [f"{t}: {m}" for m in validate(load(t), kind_of(t))]
            continue
        folders = {p.parent for p in t.rglob("*") if p.is_file() and kind_of(p)}
        for f in sorted(folders):
            p, records = check_folder(f)
            problems += p
            count += sum(len(v) for v in records.values())
    print("\n".join(problems) if problems else f"OK: {count} records valid")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

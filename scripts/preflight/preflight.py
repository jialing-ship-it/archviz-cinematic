#!/usr/bin/env python3
"""Dry-run preflight for one shot: validate the brief, estimate cost from provider settings, show the approval block, run the gate.

  python -m scripts.preflight.preflight examples/locked-camera/shot-brief.yaml \\
      --approval examples/locked-camera/approval.yaml

Nothing is ever sent. This repository has no submission adapter on purpose: generation needs a paid external service
that you integrate yourself, behind this gate.
"""
import argparse
import sys
from pathlib import Path

from scripts.preflight import gate
from scripts.records.common import ROOT, kind_of, load, validate


def estimate_cost(provider_cfg, request):
    b = provider_cfg["billing"]
    if b["pricing"] != "per_second":
        raise ValueError(f"unsupported pricing type {b['pricing']}")
    amount = round(b["rate"] * request["duration_seconds"], 4)
    return {"unit": b["unit"], "total": amount, "basis": f"{request['duration_seconds']} s x {b['rate']} {b['unit']}/s (configuration value, not a quote)"}


def check_limits(provider_cfg, request):
    limits, problems = provider_cfg["limits"], []
    if request["output_resolution"] not in limits["resolutions"]:
        problems.append(f"resolution {request['output_resolution']} is not offered")
    if request["duration_seconds"] not in limits["durations_seconds"]:
        problems.append(f"duration {request['duration_seconds']} s is not offered")
    return problems


def approval_block(approval, estimate):
    r, budget = approval["request"], approval.get("budget") or {}
    show = lambda v: "unknown" if v is None else v
    return "\n".join([
        "APPROVAL BLOCK (one attempt)",
        f"  1. provider / model:        {r['provider']} / {r['model']}",
        f"  2. output resolution:       {r['output_resolution']}",
        f"  3. duration:                {r['duration_seconds']} s ({r['mode']})",
        f"  4. generation estimate:     {approval['estimate']['generation']} {approval['estimate']['unit']}",
        f"  5. additional processing:   {approval['estimate']['additional']} {approval['estimate']['unit']}",
        f"  6. total estimate:          {approval['estimate']['total']} {approval['estimate']['unit']}  (recomputed: {estimate['total']})",
        f"  7. available budget:        {show(budget.get('available'))}",
        f"  8. remaining spend limit:   {show(budget.get('remaining_spend_limit'))}"])


def history(folder, exclude):
    runs, decisions, approvals = [], [], []
    bucket = {"run-record": runs, "review-decision": decisions, "approval": approvals}
    for p in sorted(Path(folder).iterdir()):
        k = kind_of(p) if p.is_file() else None
        if k in bucket and p.resolve() != Path(exclude).resolve():
            bucket[k].append(load(p))
    return runs, decisions, approvals


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief")
    ap.add_argument("--approval", required=True)
    ap.add_argument("--providers", default=str(ROOT / "configs" / "providers.example.yaml"))
    ap.add_argument("--history", help="folder with earlier runs / decisions / approvals of this shot")
    a = ap.parse_args(argv)
    brief, approval = load(a.brief), load(a.approval)
    for data, kind in ((brief, "shot-brief"), (approval, "approval")):
        problems = validate(data, kind)
        if problems:
            print(f"STOP invalid {kind}: {problems[0]}")
            return 1
    request = approval["request"]
    cfg = load(a.providers)["providers"].get(request["provider"])
    if not cfg or cfg["model"] != request["model"]:
        print("STOP provider/model is not configured; nothing is substituted")
        return 1
    limits = check_limits(cfg, request)
    estimate = estimate_cost(cfg, request)
    print(approval_block(approval, estimate))
    if limits:
        print("STOP " + "; ".join(limits))
        return 1
    runs, decisions, approvals = history(a.history, a.approval) if a.history else ([], [], [])
    framework = load(ROOT / "configs" / "framework.example.yaml")
    try:
        result = gate.check(brief, approval, request, estimate, runs, decisions, approvals, framework["budget"]["headroom_factor"])
    except gate.GateError as e:
        print(f"STOP {e}")
        return 1
    print(f"GATE open for attempt {result['attempt_number']}. Dry run only: nothing was sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

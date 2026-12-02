"""The approval gate. Pure checks: it can refuse a paid attempt, and it never submits one.

Rules
  * one human approval buys one attempt, for one shot and one exact request
  * any change to provider, model, resolution, duration or mode needs a new approval
  * a fresh estimate above the approved maximum stops the run
  * dollar approvals cannot authorize credit spend, or the reverse
  * an approval (id or statement) that already produced a run is spent
  * there is no automatic retry: a further attempt on a shot needs a human 'retry' decision on an earlier run
    and a new approval that names it; a 'drop' decision closes the shot to retries
"""
from scripts.records.common import validate


class GateError(Exception):
    pass


def _norm(text):
    return " ".join((text or "").split())


def check(brief, approval, planned_request, estimate, runs=(), decisions=(), approvals=(), headroom=1.2):
    """estimate = {'unit': 'usd'|'credits', 'total': float}. runs/decisions/approvals are earlier records. Returns a summary."""
    for data, kind in ((brief, "shot-brief"), (approval, "approval")):
        problems = validate(data, kind)
        if problems:
            raise GateError(f"invalid {kind}: {problems[0]}")
    a = approval["approval"]
    if a["status"] != "approved":
        raise GateError(f"approval status is '{a['status']}': nothing may be submitted")
    if approval["shot_id"] != brief["shot_id"]:
        raise GateError("the approval is for another shot")
    if approval["request"] != planned_request:
        changed = sorted(k for k in set(planned_request) | set(approval["request"]) if planned_request.get(k) != approval["request"].get(k))
        raise GateError(f"request differs from the approved one ({', '.join(changed)}): ask for a new approval")
    if estimate["unit"] != approval["estimate"]["unit"]:
        raise GateError("billing unit differs: dollar approvals cannot authorize credits, or the reverse")
    if estimate["total"] > a["max_total"]:
        raise GateError(f"estimate {estimate['total']} is above the approved maximum {a['max_total']} {estimate['unit']}")
    statement = _norm(a.get("statement"))
    spent_ids = {r["approval_id"] for r in runs}
    spent_text = {_norm(x["approval"].get("statement")) for x in approvals if x["approval_id"] in spent_ids} - {""}
    if approval["approval_id"] in spent_ids or (statement and statement in spent_text):
        raise GateError("this approval was already used for an attempt; each approval covers exactly one")
    earlier = [r for r in runs if r["shot_id"] == brief["shot_id"]]
    by_run = {d["run_id"]: d["decision"]["status"] for d in decisions}
    if earlier:
        if any(by_run.get(r["run_id"]) == "drop" for r in earlier):
            raise GateError("the shot was dropped after review; reopening it is a new production decision, not a retry")
        target = approval.get("retry_of")
        if not target or by_run.get(target) != "retry":
            raise GateError("no automatic retry: a further attempt needs a human 'retry' decision on an earlier run, named in retry_of")
    budget = approval.get("budget") or {}
    for key, label in (("available", "available budget"), ("remaining_spend_limit", "remaining spending limit")):
        value = budget.get(key)
        if value is not None and value < estimate["total"] * headroom:
            raise GateError(f"{label} {value} is below {headroom} x the estimate")
    return {"allowed_attempts": 1, "attempt_number": len(earlier) + 1, "unit": estimate["unit"], "estimate": estimate["total"]}

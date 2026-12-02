"""Loading and validating production records. Schema validation first, then the cross-field rules a schema cannot express."""
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
KINDS = ("shot-brief", "approval", "run-record", "review-decision")


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    return json.loads(text) if str(path).endswith(".json") else yaml.safe_load(text)


def schema(kind):
    return json.loads((ROOT / "schemas" / f"{kind}.schema.json").read_text(encoding="utf-8"))


def kind_of(path):
    name = Path(path).name
    return next((k for k in KINDS if name.startswith(k)), None)


def _semantic(data, kind):
    errors = []
    if kind == "approval":
        e = data["estimate"]
        if abs(e["generation"] + e["additional"] - e["total"]) > 0.005:
            errors.append("estimate.total must equal generation + additional")
    elif kind == "run-record":
        if data["charge"]["unit"] != data["estimate"]["unit"]:
            errors.append("charge.unit must equal estimate.unit: dollars and credits are never mixed or converted")
        raw, delivery = data["outputs"]["raw"], data["outputs"]["delivery"]
        if data["status"] == "completed" and raw is None:
            errors.append("a completed run must keep its raw output")
        if raw and delivery and raw["file"] == delivery["file"]:
            errors.append("the delivery file must be separate from the raw output")
    elif kind == "review-decision":
        review, decision = data["creative_review"], data["decision"]
        if decision["status"] == "accept":
            failed = [k for k, v in review.items() if v == "fail"]
            problem = bool(failed) or not review["brief_fulfilled"] or data["technical_screen"]["status"] == "fail"
            if problem and not decision.get("accepted_limitations"):
                errors.append("accepting a result with a failed criterion requires accepted_limitations written by the reviewer")
    return errors


def validate(data, kind):
    """Returns a list of human-readable problems; an empty list means valid."""
    errors = [f"{'/'.join(str(p) for p in e.path) or '(root)'}: {e.message}"
              for e in sorted(Draft202012Validator(schema(kind)).iter_errors(data), key=str)]
    return errors or _semantic(data, kind)

"""Deterministic eligibility engine (three-valued logic).

The LLM never decides eligibility. Every criterion is a JSON rule evaluated here:
    pass / fail / unknown / conditional
Unknown never silently becomes eligible.
"""
from __future__ import annotations

PASS, FAIL, UNKNOWN, CONDITIONAL = "pass", "fail", "unknown", "conditional"

# Overall scheme statuses
ELIGIBLE, COND, NEEDS_INFO, NOT_ELIGIBLE = "eligible", "conditional", "needs_info", "not_eligible"


def derive(profile: dict) -> dict:
    """Add safe, deterministic inferences (never guesses a protected attribute)."""
    p = dict(profile)
    if p.get("occupation") is not None:
        p["is_student"] = p["occupation"] == "student"
    if p.get("gender") == "male":
        p.setdefault("is_widow", False)
        p.setdefault("is_pregnant", False)
    if p.get("age") is not None and p["age"] < 18:
        p.setdefault("is_widow", False)
        p.setdefault("is_pregnant", False)
    if p.get("is_widow"):
        p.setdefault("gender", "female")
    if p.get("is_pregnant"):
        p.setdefault("gender", "female")
    if p.get("class12_percent") is not None and p.get("education_level") is None and p.get("is_student"):
        pass  # marks alone do not tell the degree level; keep unknown
    return p


def _cmp(op: str, v, target) -> bool:
    if op == "eq":
        return str(v).lower() == str(target).lower()
    if op == "ne":
        return str(v).lower() != str(target).lower()
    if op == "in":
        return str(v).lower() in [str(t).lower() for t in target]
    if op == "not_in":
        return str(v).lower() not in [str(t).lower() for t in target]
    if op == "gte":
        return v >= target
    if op == "lte":
        return v <= target
    if op == "between":
        return target[0] <= v <= target[1]
    if op == "is_true":
        return v is True
    if op == "is_false":
        return v is False
    raise ValueError(f"unknown op {op}")


def check_criterion(c: dict, profile: dict) -> tuple[str, object]:
    """Return (status, observed_value)."""
    op = c["op"]
    if op == "manual":
        return CONDITIONAL, None
    v = profile.get(c["field"])
    if v is None:
        return UNKNOWN, None
    ok = _cmp(op, v, c.get("value"))
    if not ok:
        return FAIL, v
    if c.get("verify"):
        return CONDITIONAL, v
    return PASS, v


def evaluate_scheme(scheme: dict, profile: dict) -> dict:
    p = derive(profile)
    rows = []
    for c in scheme["criteria"]:
        status, observed = check_criterion(c, p)
        rows.append({
            "id": c["id"], "field": c.get("field"), "op": c["op"], "value": c.get("value"),
            "label_en": c["label_en"], "label_hi": c.get("label_hi", c["label_en"]),
            "clause": c["clause"], "status": status, "observed": observed,
            "verify_note": c.get("verify_note"),
        })
    statuses = [r["status"] for r in rows]
    if FAIL in statuses:
        overall = NOT_ELIGIBLE
    elif UNKNOWN in statuses:
        overall = NEEDS_INFO
    elif CONDITIONAL in statuses:
        overall = COND
    else:
        overall = ELIGIBLE
    unknown_fields = [r["field"] for r in rows if r["status"] == UNKNOWN and r["field"]]
    return {"scheme_id": scheme["id"], "overall": overall, "criteria": rows,
            "unknown_fields": unknown_fields}

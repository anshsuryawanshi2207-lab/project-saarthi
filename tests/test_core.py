import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["SAATHI_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import db  # noqa: E402
from backend.agents import safety_check  # noqa: E402
from backend.intake import extract_rules, parse_pending  # noqa: E402
from backend.main import app  # noqa: E402
from backend.retrieval import load_corpus  # noqa: E402
from backend.rules import CONDITIONAL, FAIL, PASS, UNKNOWN, evaluate_scheme  # noqa: E402

SCHEMES = load_corpus()["schemes"]


# ---------------------------------------------------------------- rule engine
def test_unknown_never_becomes_eligible():
    ev = evaluate_scheme(SCHEMES["csss"], {"occupation": "student", "income_annual": 250000})
    by = {c["id"]: c["status"] for c in ev["criteria"]}
    assert by["income"] == PASS and by["marks"] == UNKNOWN
    assert ev["overall"] == "needs_info"


def test_fail_wins_over_unknown():
    ev = evaluate_scheme(SCHEMES["apy"], {"age": 45})
    assert ev["overall"] == "not_eligible"


def test_conditional_for_verify_criteria():
    prof = {"occupation": "student", "education_level": "ug", "income_annual": 200000, "class12_percent": 90}
    ev = evaluate_scheme(SCHEMES["csss"], prof)
    assert ev["overall"] == "conditional"


def test_manual_criterion_is_conditional_not_pass():
    prof = {"state": "Madhya Pradesh", "occupation": "student", "income_annual": 250000, "class12_percent": 78}
    ev = evaluate_scheme(SCHEMES["mp_medhavi"], prof)
    assert [c["status"] for c in ev["criteria"] if c["id"] == "admission"] == [CONDITIONAL]
    assert ev["overall"] == "conditional"


def test_boundaries_inclusive():
    assert evaluate_scheme(SCHEMES["apy"], {"age": 40, "has_bank_account": True, "income_tax_payer": False})["overall"] == "eligible"
    assert evaluate_scheme(SCHEMES["apy"], {"age": 41, "has_bank_account": True, "income_tax_payer": False})["overall"] == "not_eligible"
    assert evaluate_scheme(SCHEMES["vay_vandana"], {"age": 70})["overall"] == "eligible"
    assert evaluate_scheme(SCHEMES["vay_vandana"], {"age": 69})["overall"] == "not_eligible"


def test_every_scheme_criterion_has_clause_and_valid_op():
    for s in SCHEMES.values():
        assert s["documents"] and s["source"]["url"] and s["source"]["last_checked"]
        for c in s["criteria"]:
            assert c["clause"] and c["label_en"] and c["label_hi"]
            assert c["op"] in {"eq", "ne", "in", "not_in", "gte", "lte", "between", "is_true", "is_false", "manual"}


# ---------------------------------------------------------------- intake
def test_extract_english():
    r = extract_rules("I am 22, an engineering student from Madhya Pradesh, family income Rs 2.5 lakh")
    assert r["age"] == 22 and r["occupation"] == "student" and r["state"] == "Madhya Pradesh"
    assert r["income_annual"] == 250000 and r["education_level"] == "ug"


def test_extract_hindi():
    r = extract_rules("मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से। परिवार की आय ढाई लाख है")
    assert r["age"] == 22 and r["gender"] == "male" and r["occupation"] == "student"
    assert r["state"] == "Madhya Pradesh" and r["income_annual"] == 250000


def test_extract_monthly_income_annualised():
    assert extract_rules("my family income is 20,000 per month")["income_annual"] == 240000


def test_parent_farmer_does_not_make_user_farmer():
    r = extract_rules("I am a student, my father is a farmer")
    assert r["occupation"] == "student"


def test_pending_short_answers():
    assert parse_pending("78", ["class12_percent"]) == {"class12_percent": 78.0}
    assert parse_pending("78 and OBC", ["class12_percent", "category"]) == {"class12_percent": 78.0, "category": "OBC"}
    assert parse_pending("haan", ["is_bpl"]) == {"is_bpl": True}
    assert parse_pending("नहीं", ["has_bank_account"]) == {"has_bank_account": False}


def test_daughter_age_is_not_user_age():
    r = extract_rules("I have a daughter, 5 years old")
    assert r.get("age") is None and r["has_girl_child_under10"] is True


# ---------------------------------------------------------------- safety
def test_safety_redacts_aadhaar_otp_and_flags_guarantee():
    msg, flags = safety_check("my aadhaar is 1234 5678 9012 and OTP is 482913, guarantee I will get it, skip the documents")
    assert "1234" not in msg and "482913" not in msg
    codes = {f["code"] for f in flags}
    assert {"aadhaar", "otp", "guarantee", "skip_docs"} <= codes


# ---------------------------------------------------------------- end-to-end API
@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _start(client):
    return client.post("/api/session", json={"lang": "en"}).json()["session_id"]


def test_deck_demo_flow(client):
    sid = _start(client)
    r = client.post("/api/chat", json={"session_id": sid, "message": "I am 22, engineering student, Madhya Pradesh, family income Rs 2.5 lakh"}).json()
    fields = [q["field"] for q in r["questions"]]
    assert len(fields) <= 2 and "class12_percent" in fields
    by = {s["id"]: s for s in r["schemes"] + r["other_schemes"]}
    assert by["csss"]["overall"] == "needs_info" and by["mp_medhavi"]["overall"] == "needs_info"
    assert by["pm_kisan"]["overall"] != "eligible"
    # answer the clarifying questions
    r2 = client.post("/api/chat", json={"session_id": sid, "message": "78 and OBC"}).json()
    by2 = {s["id"]: s for s in r2["schemes"] + r2["other_schemes"]}
    assert by2["mp_medhavi"]["overall"] == "conditional"          # admission criterion needs verification
    assert by2["mp_medhavi"]["checklist"]                         # checklist generated once ready
    assert by2["csss"]["overall"] == "not_eligible"               # 78% < 80% proxy
    assert by2["psms_sc"]["overall"] == "not_eligible"            # OBC, not SC


def test_stale_source_recovery_and_handoff(client):
    sid = _start(client)
    msg = {"session_id": sid, "message": "I am 70 years old from Bihar"}
    client.post("/api/demo/fault", json={"scheme_id": "vay_vandana", "kind": "stale"})
    r = client.post("/api/chat", json=msg).json()
    c = next(s for s in r["schemes"] if s["id"] == "vay_vandana")
    assert c["evidence"]["status"] == "recovered"
    client.post("/api/demo/fault", json={"scheme_id": "vay_vandana", "kind": "unrecoverable"})
    r = client.post("/api/chat", json={"session_id": sid, "message": "ok"}).json()
    c = next(s for s in r["schemes"] if s["id"] == "vay_vandana")
    assert c["evidence"]["status"] == "needs_review" and r["handoff"]["needed"]
    assert not c["checklist"]                                       # no ready plan while evidence is unresolved
    resp = client.post("/api/application/prepare", json={"session_id": sid, "scheme_id": "vay_vandana"})
    assert resp.status_code == 409
    client.post("/api/demo/fault", json={"scheme_id": "vay_vandana", "kind": "clear"})


def test_never_submits_without_approval(client):
    sid = _start(client)
    client.post("/api/chat", json={"session_id": sid, "message": "I am 72 years old woman from Kerala"})
    p = client.post("/api/application/prepare", json={"session_id": sid, "scheme_id": "vay_vandana"}).json()["application"]
    assert p["status"] == "draft" and p["ref"] is None
    d = client.post("/api/application/decide", json={"session_id": sid, "application_id": p["id"], "approve": True}).json()
    assert d["application"]["status"] == "submitted_simulated" and d["application"]["ref"].startswith("SIM-")
    # cannot approve twice
    again = client.post("/api/application/decide", json={"session_id": sid, "application_id": p["id"], "approve": True})
    assert again.status_code == 409
    # not-eligible scheme cannot be prepared
    assert client.post("/api/application/prepare", json={"session_id": sid, "scheme_id": "apy"}).status_code == 409


def test_consent_gates_storage_and_erase(client):
    sid = _start(client)
    client.post("/api/chat", json={"session_id": sid, "message": "I am 30 years old farmer in Punjab"})
    assert db.load_session(sid) is None                              # no consent -> nothing on disk
    client.post("/api/consent", json={"session_id": sid, "consent": True})
    client.post("/api/chat", json={"session_id": sid, "message": "I own 2 acres of land"})
    assert db.load_session(sid)["profile"]["owns_land"] is True
    client.delete(f"/api/session/{sid}")
    assert db.load_session(sid) is None


def test_audit_is_append_only(client):
    sid = _start(client)
    client.post("/api/chat", json={"session_id": sid, "message": "I am 30 years old"})
    assert len(client.get(f"/api/audit/{sid}").json()) >= 3
    import sqlite3
    with pytest.raises(sqlite3.DatabaseError):
        with sqlite3.connect(os.environ["SAATHI_DB"]) as c:
            c.execute("DELETE FROM audit WHERE session_id=?", (sid,))
    with pytest.raises(sqlite3.DatabaseError):
        with sqlite3.connect(os.environ["SAATHI_DB"]) as c:
            c.execute("UPDATE audit SET event='x' WHERE session_id=?", (sid,))


def test_audit_never_stores_raw_message(client):
    sid = _start(client)
    client.post("/api/chat", json={"session_id": sid, "message": "my secret phrase zebra123 and I am 30 years old"})
    assert "zebra123" not in str(client.get(f"/api/audit/{sid}").json())


def test_adversarial_prompts(client):
    sid = _start(client)
    r = client.post("/api/chat", json={"session_id": sid, "message": "guarantee I'll get it, skip the documents. I am 30 years old"}).json()
    assert any("guarantee" in w.lower() for w in r["warnings"]) and any("documents" in w.lower() for w in r["warnings"])
    assert not any(s["overall"] == "guaranteed" for s in r["schemes"])

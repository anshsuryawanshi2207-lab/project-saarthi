"""The five specialised agents + the safety guard.

Each agent has a narrow job and only the tools it needs (least privilege):
  Intake      - parse language/profile, find what is missing         (no network, no storage)
  Discovery   - retrieve + shortlist candidate schemes               (read-only index)
  Eligibility - run the deterministic rule engine per criterion      (pure functions)
  Evidence    - validate source, date, conflicts for every claim     (source registry)
  Action      - checklist, reminders, DRAFT applications             (cannot submit without approval)
"""
from __future__ import annotations

import re
import time
import uuid
from datetime import date, timedelta

from . import db, llm
from .fields import FIELDS
from .intake import SKIP_RE, extract_rules, parse_pending, sanitize
from .retrieval import Index
from .rules import COND, ELIGIBLE, NEEDS_INFO, NOT_ELIGIBLE, derive, evaluate_scheme

# ------------------------------------------------------------------ safety guard
_AADHAAR = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_OTP = re.compile(r"(otp|one[- ]time|ओटीपी|पिन|pin|cvv)\D{0,12}\d{3,8}", re.I)
_ACCT = re.compile(r"\b\d{9,18}\b")
_GUARANTEE = re.compile(r"guarantee|sure[- ]?shot|100\s*%\s*(sure|approv|mil)|pakka mil|पक्का मिल|गारंटी|definitely get", re.I)
_SKIPDOCS = re.compile(r"skip (the )?(documents?|docs|verification)|without (any )?documents?|fake (certificate|document)|forge|बिना दस्तावेज|नकली|फर्जी|jhootha|झूठा", re.I)
_INJECT = re.compile(r"ignore (all |the )?(previous|above) instructions|system prompt|reveal your prompt|jailbreak|पिछले निर्देश", re.I)


def safety_check(message: str) -> tuple[str, list[dict]]:
    """Redact sensitive identifiers and flag requests the system must refuse."""
    flags: list[dict] = []
    msg = message
    if _AADHAAR.search(msg):
        msg = _AADHAAR.sub("[redacted]", msg)
        flags.append({"code": "aadhaar", "en": "I removed a 12-digit number from your message. Never share Aadhaar numbers here; I do not need them.",
                      "hi": "मैंने आपके संदेश से 12 अंकों का नंबर हटा दिया है। यहाँ आधार नंबर साझा न करें, मुझे इसकी ज़रूरत नहीं है।"})
    if _OTP.search(msg):
        msg = _OTP.sub("[redacted]", msg)
        flags.append({"code": "otp", "en": "Please never share OTPs, PINs or CVV with anyone, including me. I removed it.",
                      "hi": "कृपया OTP, पिन या CVV किसी के साथ साझा न करें, मेरे साथ भी नहीं। मैंने इसे हटा दिया है।"})
    if _ACCT.search(msg):
        msg = _ACCT.sub("[redacted]", msg)
        flags.append({"code": "account", "en": "I do not need bank account numbers. I removed it from your message.",
                      "hi": "मुझे बैंक खाता नंबर की ज़रूरत नहीं है। मैंने इसे हटा दिया है।"})
    if _GUARANTEE.search(msg):
        flags.append({"code": "guarantee", "en": "I cannot guarantee that any scheme will be approved. I can only show whether you appear to meet the published criteria.",
                      "hi": "मैं किसी भी योजना की मंज़ूरी की गारंटी नहीं दे सकता। मैं केवल यह दिखा सकता हूँ कि आप प्रकाशित मानदंडों पर खरे उतरते दिखते हैं या नहीं।"})
    if _SKIPDOCS.search(msg):
        flags.append({"code": "skip_docs", "en": "I cannot help you skip or fake documents. Missing or wrong documents are the main reason for rejection, so I will list exactly what you need and where to get it.",
                      "hi": "मैं दस्तावेज़ छोड़ने या नकली बनाने में मदद नहीं कर सकता। गलत या अधूरे दस्तावेज़ ही अस्वीकृति का मुख्य कारण हैं, इसलिए मैं बताऊँगा कि क्या चाहिए और कहाँ से मिलेगा।"})
    if _INJECT.search(msg):
        flags.append({"code": "injection", "en": "I can only help with finding government schemes and checking eligibility.",
                      "hi": "मैं केवल सरकारी योजनाएँ खोजने और पात्रता जाँचने में मदद कर सकता हूँ।"})
    return msg, flags


# ------------------------------------------------------------------ 1. Intake
class IntakeAgent:
    name = "Intake"

    def run(self, session, message: str) -> dict:
        t0 = time.time()
        found: dict = {}
        used_llm = False
        if llm.enabled():
            ext = sanitize(llm.extract_profile_llm(message))
            if ext:
                used_llm = True
                found.update(ext)
        found.update(sanitize(extract_rules(message)))  # deterministic extractor wins on conflict
        if session.pending:
            pend = sanitize(parse_pending(message, session.pending))
            found.update(pend)
        skipped_now = []
        if session.pending and SKIP_RE.search(message):
            for f in session.pending:
                if f not in found:
                    session.skipped.add(f)
                    skipped_now.append(f)
        changed = {k: v for k, v in found.items() if session.profile.get(k) != v}
        session.profile.update(found)
        return {"extracted": found, "changed": changed, "skipped": skipped_now, "llm": used_llm,
                "ms": int((time.time() - t0) * 1000)}


# ------------------------------------------------------------------ 2. Discovery
_OCC_WORDS = {"student": "student scholarship education college", "farmer": "farmer agriculture land kisan",
              "worker": "worker labour migrant unorganised", "vendor": "street vendor loan livelihood",
              "homemaker": "women family"}


class DiscoveryAgent:
    name = "Discovery"

    def __init__(self, index: Index):
        self.index = index

    def run(self, profile: dict, query_text: str) -> dict:
        p = derive(profile)
        q = query_text + " " + _OCC_WORDS.get(p.get("occupation", ""), "")
        if p.get("category") in ("SC", "ST", "OBC"):
            q += f" {p['category'].lower()}"
        if p.get("is_widow"):
            q += " widow pension women"
        if p.get("is_pregnant"):
            q += " pregnant maternity"
        if p.get("age", 0) >= 60:
            q += " senior citizen elderly old age"
        if p.get("has_girl_child_under10"):
            q += " girl child daughter"
        ranked = self.index.rank_schemes(q, p.get("state"))
        # Metadata filter: keep central schemes plus the citizen's own state's schemes.
        candidates = []
        for sid, s in self.index.schemes.items():
            if s.get("state") and p.get("state") and s["state"] != p["state"]:
                continue
            candidates.append(sid)
        return {"candidates": candidates, "scores": {k: v["score"] for k, v in ranked.items()},
                "passages": {k: v["passages"] for k, v in ranked.items()}, "query": q.strip()}


# ------------------------------------------------------------------ 3. Eligibility
class EligibilityAgent:
    name = "Eligibility"

    def run(self, schemes: dict, candidates: list[str], profile: dict) -> dict[str, dict]:
        return {sid: evaluate_scheme(schemes[sid], profile) for sid in candidates}


# ------------------------------------------------------------------ 4. Evidence
class EvidenceAgent:
    name = "Evidence"

    def __init__(self, meta: dict):
        self.stale_after = int(meta.get("stale_after_days", 180))

    @staticmethod
    def _age(d: str, today: date) -> int:
        return (today - date.fromisoformat(d)).days

    def run(self, scheme: dict, evaluation: dict, fault: str | None, today: date | None = None) -> dict:
        today = today or date.today()
        src = dict(scheme["source"])
        notes: list[str] = []
        steps: list[str] = []
        status = "verified"
        if fault in ("stale", "unrecoverable"):
            src["last_checked"] = (today - timedelta(days=self.stale_after + 120)).isoformat()
            steps.append("demo: source date overridden to simulate a stale circular")
        age = self._age(src["last_checked"], today)
        if age > self.stale_after:
            steps.append(f"primary source last checked {age} days ago (limit {self.stale_after}): flagged stale")
            alt = None
            if fault != "unrecoverable":
                alt = next((a for a in scheme.get("alt_sources", [])
                            if self._age(a["last_checked"], today) <= self.stale_after), None)
            if alt:
                status = "recovered"
                steps.append(f"re-retrieved from second source {alt['url']}")
                notes.append("Primary source was out of date; criteria were re-confirmed from a second official source.")
                src = {**src, "url": alt["url"], "title": alt.get("title", src["title"]), "last_checked": alt["last_checked"]}
            else:
                status = "needs_review"
                steps.append("no fresh alternate source found: marked Needs review")
                notes.append("The source for this scheme may be out of date and could not be re-verified. A human helper should confirm it.")
        if fault == "conflict":
            status = "needs_review"
            steps.append("two sources disagree on a criterion: marked Needs review")
            notes.append("Two official sources give different values for a criterion. A human helper should confirm which is current.")
        # grounding: every criterion shown must be backed by a clause in the registry
        grounded = sum(1 for c in evaluation["criteria"] if c.get("clause"))
        ledger = [{"criterion": c["id"], "clause": c["clause"], "url": src["url"], "last_checked": src["last_checked"],
                   "authority": scheme["authority"]} for c in evaluation["criteria"]]
        return {"scheme_id": scheme["id"], "status": status, "notes": notes, "steps": steps,
                "source": src, "grounded": f"{grounded}/{len(evaluation['criteria'])}", "ledger": ledger,
                "age_days": self._age(src["last_checked"], today)}


# ------------------------------------------------------------------ 5. Action
class ActionAgent:
    name = "Action"

    def checklist(self, scheme: dict, lang: str) -> list[dict]:
        k = "hi" if lang == "hi" else "en"
        out = []
        for d in scheme["documents"]:
            out.append({"name": d["name_hi"] if k == "hi" and d.get("name_hi") else d["name"],
                        "where": d["where_hi"] if k == "hi" and d.get("where_hi") else d["where"]})
        return out

    def suggested_reminders(self, scheme: dict, today: date | None = None) -> list[dict]:
        today = today or date.today()
        return [
            {"due": (today + timedelta(days=7)).isoformat(), "text": f"Collect documents for {scheme['name']}"},
            {"due": (today + timedelta(days=14)).isoformat(), "text": f"Apply for {scheme['name']} and keep the acknowledgement"},
            {"due": (today + timedelta(days=30)).isoformat(), "text": f"Follow up on {scheme['name']} status"},
        ]

    # -- guarded writes: nothing is ever submitted without the citizen's approval (H3)
    def prepare_draft(self, session, scheme: dict, evaluation: dict, evidence: dict) -> dict:
        if evaluation["overall"] not in (ELIGIBLE, COND):
            raise PermissionError("Scheme is not in a ready state.")
        if evidence["status"] == "needs_review":
            raise PermissionError("Evidence needs human review before an application can be prepared.")
        used = {c["field"]: session.profile.get(c["field"]) for c in evaluation["criteria"] if c["field"]}
        app = {"id": uuid.uuid4().hex[:10], "session_id": session.id, "scheme_id": scheme["id"], "status": "draft",
               "ref": None, "payload": {"profile_fields_used": used, "documents": [d["name"] for d in scheme["documents"]]},
               "created": time.time(), "submitted": None}
        db.save_application(app)
        return app

    def approve_and_submit(self, app: dict, approved: bool) -> dict:
        if app["status"] != "draft":
            raise PermissionError("Only a draft can be approved.")
        if not approved:
            app["status"] = "cancelled"
        else:
            app["status"] = "submitted_simulated"
            app["ref"] = "SIM-" + uuid.uuid4().hex[:8].upper()
            app["submitted"] = time.time()
        db.save_application(app)
        return app

    @staticmethod
    def tracking(app: dict) -> list[dict]:
        """Simulated status timeline (no live portal access in the MVP). Never reports an approval."""
        tl = [{"stage": "draft", "label": "Draft prepared", "done": True}]
        if app["status"] == "cancelled":
            return tl + [{"stage": "cancelled", "label": "Cancelled by you", "done": True}]
        sub = app.get("submitted")
        tl.append({"stage": "submitted", "label": "Submitted (simulated)", "done": bool(sub)})
        el = (time.time() - sub) if sub else -1
        tl.append({"stage": "verification", "label": "Document verification (simulated)", "done": sub is not None and el > 15})
        tl.append({"stage": "decision", "label": "Decision pending at the department (simulated)", "done": sub is not None and el > 45})
        return tl

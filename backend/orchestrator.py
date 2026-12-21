"""Stateful orchestrator: observe -> plan -> select -> act -> verify -> re-plan.

A small explicit state machine (same node/edge shape as the LangGraph design in the deck, but
dependency-free). Each hand-off writes to shared state and to the append-only audit log.
"""
from __future__ import annotations

import time
import uuid
from datetime import date

from . import db
from .agents import (ActionAgent, DiscoveryAgent, EligibilityAgent, EvidenceAgent, IntakeAgent, safety_check)
from .fields import FIELDS, LABELS
from .retrieval import Index, load_corpus
from .rules import COND, ELIGIBLE, NEEDS_INFO, NOT_ELIGIBLE, derive

MAX_QUESTIONS = 2
MAX_ASKS_PER_FIELD = 2

STATUS_LABEL = {
    ELIGIBLE: ("Potentially eligible", "संभावित रूप से पात्र"),
    COND: ("Potentially eligible, verify", "संभावित पात्र, सत्यापन ज़रूरी"),
    NEEDS_INFO: ("Needs more detail", "और जानकारी चाहिए"),
    NOT_ELIGIBLE: ("Not eligible", "पात्र नहीं"),
}


class Session:
    def __init__(self, sid: str | None = None, lang: str = "en"):
        self.id = sid or uuid.uuid4().hex[:12]
        self.lang = lang
        self.consent = False
        self.profile: dict = {}
        self.pending: list[str] = []
        self.asked: dict[str, int] = {}
        self.skipped: set[str] = set()
        self.query_text = ""
        self.last_results: list[dict] = []
        self.turns = 0

    def to_dict(self) -> dict:
        return {"id": self.id, "lang": self.lang, "consent": self.consent, "profile": self.profile,
                "pending": self.pending, "asked": self.asked, "skipped": sorted(self.skipped),
                "query_text": self.query_text, "turns": self.turns}

    @classmethod
    def from_dict(cls, d: dict) -> "Session":
        s = cls(d["id"], d.get("lang", "en"))
        s.consent = d.get("consent", False)
        s.profile = d.get("profile", {})
        s.pending = d.get("pending", [])
        s.asked = d.get("asked", {})
        s.skipped = set(d.get("skipped", []))
        s.query_text = d.get("query_text", "")
        s.turns = d.get("turns", 0)
        return s

    def persist(self) -> None:
        if self.consent:  # H1: nothing is stored without consent
            db.save_session(self.id, self.to_dict())


def L(lang: str, en: str, hi: str) -> str:
    return hi if lang == "hi" else en


class Orchestrator:
    def __init__(self):
        corpus = load_corpus()
        self.meta = corpus["meta"]
        self.schemes = corpus["schemes"]
        self.index = Index(self.schemes)
        self.intake = IntakeAgent()
        self.discovery = DiscoveryAgent(self.index)
        self.eligibility = EligibilityAgent()
        self.evidence = EvidenceAgent(self.meta)
        self.action = ActionAgent()
        self.sessions: dict[str, Session] = {}
        self.faults: dict[str, str] = {}  # demo failure injection: scheme_id -> stale | unrecoverable | conflict

    # ------------------------------------------------------------ sessions
    def new_session(self, lang: str = "en") -> Session:
        s = Session(lang=lang)
        self.sessions[s.id] = s
        db.audit(s.id, "Orchestrator", "session_started", {"lang": lang})
        return s

    def get_session(self, sid: str) -> Session | None:
        if sid in self.sessions:
            return self.sessions[sid]
        data = db.load_session(sid)
        if data:
            s = Session.from_dict(data)
            self.sessions[sid] = s
            return s
        return None

    # ------------------------------------------------------------ main loop
    def handle(self, session: Session, message: str, lang: str | None = None, refresh: bool = False) -> dict:
        if lang:
            session.lang = lang
        lang = session.lang
        trace: list[dict] = []

        def step(agent: str, action: str, detail: str = "", ms: int | None = None, **extra):
            trace.append({"agent": agent, "action": action, "detail": detail, "ms": ms, **extra})

        clean, flags = safety_check(message)
        for f in flags:
            step("Safety", f["code"], f["en"])
            db.audit(session.id, "Safety", f["code"], {})
        session.turns += 1

        # 1. OBSERVE - Intake agent
        t0 = time.time()
        if refresh:  # re-render (e.g. language switch): no new facts, no extra "asks"
            res = {"extracted": {}, "changed": {}, "skipped": [], "llm": False, "ms": 0}
            session.turns -= 1
        else:
            res = self.intake.run(session, clean)
        step("Intake", "extract profile", ", ".join(f"{k}={v}" for k, v in res["extracted"].items()) or "no new facts",
             res["ms"], llm=res["llm"])
        db.audit(session.id, "Intake", "profile_update", {"fields": list(res["changed"].keys())})
        if not refresh:
            session.query_text = (session.query_text + " " + clean)[-1500:]
        for f in res["skipped"]:
            step("Intake", "skip", f"citizen does not know '{f}': will not ask again")

        # 2. PLAN
        missing_core = [f for f in ("age", "state", "occupation") if f not in session.profile]
        plan = ["discover", "check eligibility", "verify evidence", "prepare action"]
        if missing_core:
            plan.insert(1, f"ask-user ({', '.join(missing_core)})")
        step("Orchestrator", "plan", " → ".join(plan))

        # 3. SELECT + ACT - Discovery then Eligibility (independent per scheme)
        d = self.discovery.run(session.profile, session.query_text)
        step("Discovery", "retrieve + filter", f"{len(d['candidates'])} candidates after state filter; "
             f"top passages: " + ", ".join(sorted(d["scores"], key=lambda k: -d['scores'][k])[:3]))
        db.audit(session.id, "Discovery", "retrieved", {"top": sorted(d["scores"], key=lambda k: -d['scores'][k])[:5]})

        evals = self.eligibility.run(self.schemes, d["candidates"], session.profile)
        counts = {k: sum(1 for e in evals.values() if e["overall"] == k) for k in (ELIGIBLE, COND, NEEDS_INFO, NOT_ELIGIBLE)}
        step("Eligibility", "run rule engine", f"{counts[ELIGIBLE]} eligible · {counts[COND]} conditional · "
             f"{counts[NEEDS_INFO]} need info · {counts[NOT_ELIGIBLE]} not eligible")
        db.audit(session.id, "Eligibility", "rule_outputs", {sid: e["overall"] for sid, e in evals.items()})

        # 4. VERIFY - Evidence agent, 5. RE-PLAN on stale / conflict
        evid: dict[str, dict] = {}
        for sid, ev in evals.items():
            if ev["overall"] == NOT_ELIGIBLE:
                continue
            e = self.evidence.run(self.schemes[sid], ev, self.faults.get(sid))
            evid[sid] = e
            if e["status"] != "verified":
                for s_ in e["steps"]:
                    step("Evidence", e["status"], f"{self.schemes[sid]['name']}: {s_}")
                db.audit(session.id, "Evidence", e["status"], {"scheme": sid, "steps": e["steps"]})
        verified = sum(1 for e in evid.values() if e["status"] == "verified")
        step("Evidence", "verify claims", f"{verified}/{len(evid)} schemes verified fresh; every shown criterion cites a clause")

        # Relevance bucketing
        occ = derive(session.profile).get("occupation")
        cards, low = [], []
        for sid, ev in evals.items():
            s = self.schemes[sid]
            aud = s.get("audience", ["any"])
            irrelevant = occ is not None and "any" not in aud and occ not in aud
            card = self._card(session, s, ev, evid.get(sid), d, lang)
            card["relevance"] = 1 + (2 if occ and occ in aud else 0)
            (low if (irrelevant or ev["overall"] == NOT_ELIGIBLE) else cards).append(card)
        order = {ELIGIBLE: 0, COND: 1, NEEDS_INFO: 2}
        cards.sort(key=lambda c: (order.get(c["overall"], 3), -c["retrieval_score"]))
        low.sort(key=lambda c: -c["retrieval_score"])

        # Hand-off (H2): any evidence that could not be verified
        review = [c["name"] for c in cards if c["evidence"] and c["evidence"]["status"] == "needs_review"]
        handoff = {"needed": bool(review), "schemes": review}
        if review:
            step("Orchestrator", "hand-off", "needs human helper (CSC): " + ", ".join(review))

        # Clarification: at most two targeted questions, weighted by relevance
        questions = self._questions(session, cards, lang)
        session.pending = [q["field"] for q in questions]
        for q in questions:
            if not refresh:
                session.asked[q["field"]] = session.asked.get(q["field"], 0) + 1
        if questions:
            step("Orchestrator", "ask citizen", ", ".join(q["field"] for q in questions))

        # 6. ACT - Action agent builds checklists for ready schemes
        ready = [c for c in cards if c["overall"] in (ELIGIBLE, COND) and not (c["evidence"] and c["evidence"]["status"] == "needs_review")]
        for c in ready:
            c["checklist"] = self.action.checklist(self.schemes[c["id"]], lang)
            c["reminders"] = self.action.suggested_reminders(self.schemes[c["id"]])
        if ready:
            step("Action", "build checklist", ", ".join(c["id"] for c in ready))

        reply = self._reply(session, cards, low, questions, flags, handoff, lang, res)
        session.last_results = cards + low
        session.persist()
        return {
            "session_id": session.id, "reply": reply, "lang": lang,
            "profile": self._profile_view(session, lang), "questions": questions,
            "schemes": cards, "other_schemes": low, "handoff": handoff, "trace": trace,
            "warnings": [f[lang if lang == "hi" else "en"] for f in flags],
            "counts": {"ready": len(ready), "ready_total": counts[ELIGIBLE] + counts[COND], "needs_info": counts[NEEDS_INFO],
                       "not_eligible": counts[NOT_ELIGIBLE]},
            "consent": session.consent,
        }

    # ------------------------------------------------------------ helpers
    def _card(self, session, s, ev, evid, d, lang) -> dict:
        label = STATUS_LABEL[ev["overall"]]
        src = (evid or {}).get("source", s["source"])
        return {
            "id": s["id"], "name": s["name"], "name_hi": s["name_hi"], "authority": s["authority"],
            "level": s["level"], "state": s.get("state"), "category": s["category"],
            "benefit": s["benefit_hi"] if lang == "hi" else s["benefit_en"],
            "overall": ev["overall"], "status_label": label[1] if lang == "hi" else label[0],
            "criteria": ev["criteria"], "unknown_fields": ev["unknown_fields"],
            "evidence": ({k: evid[k] for k in ("status", "notes", "steps", "grounded", "age_days")} | {"source": src, "ledger": evid["ledger"]}) if evid else None,
            "source": src, "effective_date": s["source"]["effective_date"],
            "retrieval_score": d["scores"].get(s["id"], 0.0),
            "passages": [{"kind": p["kind"], "text": p["text"], "score": p["score"]} for p in d["passages"].get(s["id"], [])[:2]],
            "apply": s["apply"], "documents_count": len(s["documents"]),
            "checklist": [], "reminders": [],
        }

    def _questions(self, session, cards, lang) -> list[dict]:
        weight: dict[str, float] = {}
        for c in cards:
            if c["overall"] != NEEDS_INFO:
                continue
            for f in set(c["unknown_fields"]):
                if f in session.skipped or session.asked.get(f, 0) >= MAX_ASKS_PER_FIELD or f not in FIELDS:
                    continue
                weight[f] = weight.get(f, 0) + c["relevance"]
        # core fields first when they are missing, then by weight
        core = [f for f in ("age", "state", "occupation") if f not in session.profile
                and f not in session.skipped and session.asked.get(f, 0) < MAX_ASKS_PER_FIELD]
        ordered = core + [f for f, _ in sorted(weight.items(), key=lambda kv: -kv[1]) if f not in core]
        return [{"field": f, "text": FIELDS[f]["q_hi" if lang == "hi" else "q_en"]} for f in ordered[:MAX_QUESTIONS]]

    _VAL = {
        "gender": {"male": ("Male", "पुरुष"), "female": ("Female", "महिला"), "other": ("Other", "अन्य")},
        "occupation": {"student": ("Student", "छात्र"), "farmer": ("Farmer", "किसान"), "worker": ("Worker", "मजदूर / श्रमिक"),
                       "vendor": ("Street vendor", "फेरी-विक्रेता"), "homemaker": ("Homemaker", "गृहिणी"), "other": ("Other", "अन्य")},
        "education_level": {"school": ("School", "स्कूल"), "ug": ("Undergraduate", "स्नातक"), "pg": ("Postgraduate", "स्नातकोत्तर")},
    }

    @staticmethod
    def _inr(n: int) -> str:
        s = str(int(n))
        if len(s) <= 3:
            return "₹" + s
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        return "₹" + ",".join(parts + [tail])

    def _profile_view(self, session, lang) -> list[dict]:
        out = []
        i = 1 if lang == "hi" else 0
        for k, v in session.profile.items():
            if k not in LABELS:
                continue
            if isinstance(v, bool):
                v = ("हाँ" if v else "नहीं") if lang == "hi" else ("Yes" if v else "No")
            elif k in self._VAL and v in self._VAL[k]:
                v = self._VAL[k][v][i]
            elif k == "income_annual":
                v = self._inr(v)
            elif k == "class12_percent":
                v = f"{v:g}%"
            out.append({"key": k, "label": LABELS[k][i], "value": v})
        return out

    def _reply(self, session, cards, low, questions, flags, handoff, lang, res) -> str:
        parts: list[str] = []
        for f in flags:
            parts.append(f["hi" if lang == "hi" else "en"])
        ready = [c for c in cards if c["overall"] in (ELIGIBLE, COND)]
        need = [c for c in cards if c["overall"] == NEEDS_INFO]
        if not session.profile:
            parts.append(L(lang, "Tell me a little about yourself (age, state, what you do, family income) and I will look for schemes that may apply.",
                           "अपने बारे में थोड़ा बताइए (उम्र, राज्य, आप क्या करते हैं, पारिवारिक आय), मैं आपके लिए लागू हो सकने वाली योजनाएँ खोजूँगा।"))
        else:
            parts.append(L(lang,
                           f"I checked {len(cards) + len(low)} schemes against their published criteria. {len(ready)} may apply to you, {len(need)} need one more detail, and {len(low)} do not apply or are not relevant.",
                           f"मैंने {len(cards) + len(low)} योजनाओं को उनके प्रकाशित मानदंडों से जाँचा। {len(ready)} आप पर लागू हो सकती हैं, {len(need)} के लिए एक और जानकारी चाहिए, और {len(low)} लागू नहीं हैं या प्रासंगिक नहीं हैं।"))
            best = [c for c in ready if not (c["evidence"] and c["evidence"]["status"] == "needs_review")]
            if best:
                names = ", ".join(c["name_hi" if lang == "hi" else "name"] for c in best[:3])
                parts.append(L(lang, f"Best matches so far: {names}.", f"अब तक की सबसे अच्छी योजनाएँ: {names}।"))
        if handoff["needed"]:
            parts.append(L(lang, "For some schemes I could not verify the source, so I recommend visiting a Common Service Centre (CSC) helper to confirm before applying.",
                           "कुछ योजनाओं का स्रोत मैं सत्यापित नहीं कर सका, इसलिए आवेदन से पहले किसी कॉमन सर्विस सेंटर (CSC) सहायक से पुष्टि करें।"))
        if questions:
            qs = " ".join(f"({i + 1}) {q['text']}" for i, q in enumerate(questions))
            parts.append(L(lang, "To be more precise, I need: ", "और सटीक जाँच के लिए मुझे यह जानना है: ") + qs)
        elif session.profile:
            parts.append(L(lang, "Open a scheme to see the criterion-by-criterion check, sources and your document checklist. This is guidance only; the department makes the final decision.",
                           "किसी योजना को खोलकर मानदंड-दर-मानदंड जाँच, स्रोत और दस्तावेज़ सूची देखें। यह केवल मार्गदर्शन है; अंतिम निर्णय विभाग का होता है।"))
        return "\n\n".join(parts)

    # ------------------------------------------------------------ actions
    def find_card(self, session: Session, scheme_id: str) -> dict | None:
        return next((c for c in session.last_results if c["id"] == scheme_id), None)

    def prepare_application(self, session: Session, scheme_id: str) -> dict:
        s = self.schemes[scheme_id]
        ev = self.eligibility.run(self.schemes, [scheme_id], session.profile)[scheme_id]
        evid = self.evidence.run(s, ev, self.faults.get(scheme_id))
        app = self.action.prepare_draft(session, s, ev, evid)
        db.audit(session.id, "Action", "draft_prepared", {"scheme": scheme_id, "app": app["id"]})
        return app

    def decide_application(self, session: Session, app_id: str, approve: bool) -> dict:
        app = db.get_application(app_id)
        if not app or app["session_id"] != session.id:
            raise KeyError("application not found")
        app = self.action.approve_and_submit(app, approve)
        db.audit(session.id, "Action", "citizen_approved" if approve else "citizen_cancelled", {"app": app_id, "ref": app.get("ref")})
        return app

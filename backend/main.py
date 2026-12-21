"""FastAPI app: JSON API under /api and the static frontend at /."""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, llm
from .agents import ActionAgent
from .orchestrator import Orchestrator, Session

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
orch: Orchestrator


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orch
    db.init()
    db.purge_expired()
    orch = Orchestrator()
    yield


app = FastAPI(title="Scheme Saathi", version="1.0.0", lifespan=lifespan)


# ----------------------------------------------------------------- models
class StartReq(BaseModel):
    lang: str = "en"


class ChatReq(BaseModel):
    session_id: str
    message: str = Field(max_length=2000)
    lang: str | None = None
    refresh: bool = False


class ConsentReq(BaseModel):
    session_id: str
    consent: bool


class SchemeReq(BaseModel):
    session_id: str
    scheme_id: str


class DecideReq(BaseModel):
    session_id: str
    application_id: str
    approve: bool


class ReminderReq(BaseModel):
    session_id: str
    scheme_id: str
    due: str
    text: str = Field(max_length=200)


class FaultReq(BaseModel):
    scheme_id: str
    kind: str  # stale | unrecoverable | conflict | clear


def _sess(sid: str) -> Session:
    s = orch.get_session(sid)
    if not s:
        raise HTTPException(404, "session not found")
    return s


# ----------------------------------------------------------------- routes
@app.get("/api/health")
def health():
    return {"ok": True, "llm": "gemini" if llm.enabled() else "offline-rules", "schemes": len(orch.schemes)}


@app.post("/api/session")
def start(req: StartReq):
    s = orch.new_session(req.lang if req.lang in ("en", "hi") else "en")
    return {"session_id": s.id, "lang": s.lang}


@app.post("/api/chat")
def chat(req: ChatReq):
    s = _sess(req.session_id)
    lang = req.lang if req.lang in ("en", "hi") else None
    return orch.handle(s, req.message, lang, refresh=req.refresh)


@app.post("/api/consent")
def consent(req: ConsentReq):
    s = _sess(req.session_id)
    s.consent = req.consent
    from . import db as _db
    _db.audit(s.id, "Orchestrator", "consent", {"granted": req.consent})
    if req.consent:
        s.persist()
    else:
        _db.delete_session_data(s.id)
    return {"consent": s.consent}


@app.delete("/api/session/{sid}")
def erase(sid: str):
    s = orch.get_session(sid)
    db.delete_session_data(sid)
    orch.sessions.pop(sid, None)
    db.audit(sid, "Orchestrator", "erased_by_citizen", {})
    return {"erased": True, "existed": s is not None}


@app.get("/api/schemes")
def schemes():
    return [{"id": s["id"], "name": s["name"], "authority": s["authority"], "category": s["category"],
             "state": s.get("state"), "url": s["source"]["url"], "last_checked": s["source"]["last_checked"]}
            for s in orch.schemes.values()]


@app.post("/api/application/prepare")
def prepare(req: SchemeReq):
    s = _sess(req.session_id)
    if req.scheme_id not in orch.schemes:
        raise HTTPException(404, "unknown scheme")
    try:
        app_ = orch.prepare_application(s, req.scheme_id)
    except PermissionError as e:
        raise HTTPException(409, str(e))
    sch = orch.schemes[req.scheme_id]
    return {"application": app_, "scheme": sch["name"], "steps": sch["apply"]["steps"], "apply_url": sch["apply"]["url"],
            "message": "Draft prepared. Nothing has been submitted. Review it and approve to continue."}


@app.post("/api/application/decide")
def decide(req: DecideReq):
    s = _sess(req.session_id)
    try:
        app_ = orch.decide_application(s, req.application_id, req.approve)
    except KeyError:
        raise HTTPException(404, "application not found")
    except PermissionError as e:
        raise HTTPException(409, str(e))
    return {"application": app_, "timeline": ActionAgent.tracking(app_),
            "note": "SIMULATED: the MVP has no live portal access. Use the official portal link to actually apply."}


@app.get("/api/applications/{sid}")
def applications(sid: str):
    _sess(sid)
    items = db.list_applications(sid)
    return [{**a, "timeline": ActionAgent.tracking(a), "scheme": orch.schemes[a["scheme_id"]]["name"]} for a in items]


@app.post("/api/reminders")
def add_reminder(req: ReminderReq):
    _sess(req.session_id)
    try:
        date.fromisoformat(req.due)
    except ValueError:
        raise HTTPException(422, "due must be YYYY-MM-DD")
    rid = db.add_reminder(req.session_id, req.scheme_id, req.due, req.text)
    return {"id": rid}


@app.get("/api/reminders/{sid}")
def reminders(sid: str):
    _sess(sid)
    return db.list_reminders(sid)


@app.post("/api/reminders/{rid}/toggle")
def toggle(rid: int, done: bool = True):
    db.toggle_reminder(rid, done)
    return {"ok": True}


@app.get("/api/audit/{sid}")
def audit_log(sid: str):
    _sess(sid)
    return db.get_audit(sid)


@app.post("/api/demo/fault")
def inject_fault(req: FaultReq):
    """Failure injection for the live demo (deck slide 10, step 4)."""
    if req.scheme_id not in orch.schemes:
        raise HTTPException(404, "unknown scheme")
    if req.kind == "clear":
        orch.faults.pop(req.scheme_id, None)
    elif req.kind in ("stale", "unrecoverable", "conflict"):
        orch.faults[req.scheme_id] = req.kind
    else:
        raise HTTPException(422, "kind must be stale | unrecoverable | conflict | clear")
    return {"faults": orch.faults}


@app.get("/api/demo/faults")
def faults():
    return {"faults": orch.faults}


# ----------------------------------------------------------------- frontend
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")

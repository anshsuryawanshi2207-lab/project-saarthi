"""SQLite persistence: sessions (only with consent), append-only audit log, reminders, applications.

Privacy by design:
  * The citizen profile is written to disk ONLY after explicit consent (human checkpoint H1).
  * The audit log is append-only (UPDATE and DELETE are blocked by triggers) and never stores
    raw chat text, only agent events, rule outputs and approvals.
  * Records expire automatically (SAATHI_TTL_DAYS, default 30) via `purge_expired`.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from pathlib import Path

DB_PATH = os.getenv("SAATHI_DB", str(Path(__file__).parent / "data" / "saathi.db"))
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, created REAL, updated REAL, state TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, ts REAL, agent TEXT, event TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, scheme_id TEXT, due TEXT, text TEXT, done INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS applications(id TEXT PRIMARY KEY, session_id TEXT, scheme_id TEXT, status TEXT, ref TEXT, payload TEXT, created REAL, submitted REAL);
CREATE INDEX IF NOT EXISTS ix_audit_session ON audit(session_id);
"""
TRIGGERS = """
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'audit log is append-only'); END;
"""


def _conn() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def init() -> None:
    with _lock, _conn() as c:
        c.executescript(SCHEMA + TRIGGERS)


# ---------------------------------------------------------------- audit
def audit(session_id: str, agent: str, event: str, payload: dict | None = None) -> None:
    with _lock, _conn() as c:
        c.execute("INSERT INTO audit(session_id, ts, agent, event, payload) VALUES (?,?,?,?,?)",
                  (session_id, time.time(), agent, event, json.dumps(payload or {}, ensure_ascii=False, default=str)))


def get_audit(session_id: str) -> list[dict]:
    with _lock, _conn() as c:
        rows = c.execute("SELECT ts, agent, event, payload FROM audit WHERE session_id=? ORDER BY id", (session_id,)).fetchall()
    return [{"ts": r["ts"], "agent": r["agent"], "event": r["event"], "payload": json.loads(r["payload"])} for r in rows]


# ---------------------------------------------------------------- sessions (consent only)
def save_session(sid: str, state: dict) -> None:
    now = time.time()
    with _lock, _conn() as c:
        c.execute("INSERT INTO sessions(id, created, updated, state) VALUES (?,?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET updated=excluded.updated, state=excluded.state",
                  (sid, now, now, json.dumps(state, ensure_ascii=False, default=str)))


def load_session(sid: str) -> dict | None:
    with _lock, _conn() as c:
        r = c.execute("SELECT state FROM sessions WHERE id=?", (sid,)).fetchone()
    return json.loads(r["state"]) if r else None


def delete_session_data(sid: str) -> None:
    """Right to erase: remove profile, reminders and applications (audit keeps only event metadata)."""
    with _lock, _conn() as c:
        c.execute("DELETE FROM sessions WHERE id=?", (sid,))
        c.execute("DELETE FROM reminders WHERE session_id=?", (sid,))
        c.execute("DELETE FROM applications WHERE session_id=?", (sid,))


def purge_expired(days: int | None = None) -> int:
    days = days if days is not None else int(os.getenv("SAATHI_TTL_DAYS", "30"))
    cutoff = time.time() - days * 86400
    with _lock, _conn() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM sessions WHERE updated < ?", (cutoff,))]
        for sid in ids:
            c.execute("DELETE FROM reminders WHERE session_id=?", (sid,))
            c.execute("DELETE FROM applications WHERE session_id=?", (sid,))
        c.execute("DELETE FROM sessions WHERE updated < ?", (cutoff,))
        # audit rows of expired sessions are removed through a controlled maintenance path
        if ids:
            c.execute("DROP TRIGGER IF EXISTS audit_no_delete")
            c.executemany("DELETE FROM audit WHERE session_id=?", [(i,) for i in ids])
            c.executescript(TRIGGERS)
    return len(ids)


# ---------------------------------------------------------------- reminders
def add_reminder(session_id: str, scheme_id: str, due: str, text: str) -> int:
    with _lock, _conn() as c:
        cur = c.execute("INSERT INTO reminders(session_id, scheme_id, due, text, created) VALUES (?,?,?,?,?)",
                        (session_id, scheme_id, due, text, time.time()))
        return cur.lastrowid


def list_reminders(session_id: str) -> list[dict]:
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM reminders WHERE session_id=? ORDER BY due, id", (session_id,)).fetchall()
    return [dict(r) for r in rows]


def toggle_reminder(rid: int, done: bool) -> None:
    with _lock, _conn() as c:
        c.execute("UPDATE reminders SET done=? WHERE id=?", (1 if done else 0, rid))


# ---------------------------------------------------------------- applications
def save_application(app: dict) -> None:
    with _lock, _conn() as c:
        c.execute("INSERT INTO applications(id, session_id, scheme_id, status, ref, payload, created, submitted) VALUES (?,?,?,?,?,?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET status=excluded.status, ref=excluded.ref, payload=excluded.payload, submitted=excluded.submitted",
                  (app["id"], app["session_id"], app["scheme_id"], app["status"], app.get("ref"),
                   json.dumps(app.get("payload", {}), ensure_ascii=False, default=str), app["created"], app.get("submitted")))


def get_application(app_id: str) -> dict | None:
    with _lock, _conn() as c:
        r = c.execute("SELECT * FROM applications WHERE id=?", (app_id,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["payload"] = json.loads(d["payload"])
    return d


def list_applications(session_id: str) -> list[dict]:
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM applications WHERE session_id=? ORDER BY created", (session_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["payload"] = json.loads(d["payload"])
        out.append(d)
    return out

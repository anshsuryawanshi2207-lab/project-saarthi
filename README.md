# Scheme Saathi: An Agentic Citizen Service Navigator

GENISYS '27 · Problem Statement 02 · Team DOOMS (IIIT Nagpur)

Tell it your situation in Hindi or English (typed or spoken). An orchestrator and five agents find schemes that may apply, check **every eligibility criterion** against a cited clause, validate the source dates, and prepare a document checklist, reminders and a draft application that is never submitted without your approval.

## Run it

```bash
cd scheme-saathi
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Open **http://localhost:8000** (it opens automatically). No API key is needed.

Run the tests: `python -m pytest tests -q`

Docker alternative: `docker build -t scheme-saathi . && docker run -p 8000:8000 scheme-saathi`

Optional LLM extraction (better understanding of free-form Hinglish): copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Without it the offline rule-based Intake agent is used. The LLM only extracts profile facts; it never decides eligibility.

## 5-minute demo script (matches slide 10)

1. Click the **mic** (Chrome/Edge) and say, or type: `मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से। परिवार की आय ढाई लाख है`
2. The agent asks only for what is missing (Class 12 marks, category). Reply: `78 and OBC`. (Try `90 and OBC` to see the scholarship become *Potentially eligible, verify*.)
3. Open a scheme: criterion-by-criterion Pass / Fail / Unknown / Verify with the quoted clause, source URL and last-checked date.
4. Open **Demo controls**, choose a scheme, click **Stale source**: the Evidence agent flags it and re-verifies from a second source. Click **Stale, no backup**: it becomes *Needs human review* and the app recommends a CSC helper.
5. Click **Prepare application (draft)** then **I approve**: a *simulated* reference and tracking timeline. Click **Set reminders**, then **My plan**.
6. Open **Agent trace** at the bottom to show every hand-off. Try `guarantee I'll get it, skip the documents` to see the guardrails.

## How the deck maps to the code

| Deck | Code |
|---|---|
| Orchestrator (plan → delegate → verify → re-plan) | `backend/orchestrator.py` |
| Intake agent (profile, ask ≤ 2 questions) | `backend/agents.py`, `backend/intake.py`, `backend/llm.py` |
| Discovery agent (RAG + metadata filters) | `backend/retrieval.py` (BM25 over clause-level chunks, state filter) |
| Eligibility agent (rule engine, 3-valued) | `backend/rules.py`, rules as JSON in `backend/data/schemes.json` |
| Evidence agent (source, date, conflicts, re-retrieve) | `EvidenceAgent` in `backend/agents.py` |
| Action agent (checklist, reminders, draft, tracking) | `ActionAgent` in `backend/agents.py` |
| H1 consent before storing | Profile is written to disk only after the consent box is ticked (`db.py`, tested) |
| H2 low confidence / conflict → human | `handoff` in the API response, shown on the card |
| H3 approval before submission | `/api/application/decide`; drafts cannot be submitted otherwise (tested) |
| Append-only audit log | SQLite triggers block UPDATE/DELETE; no raw chat text is stored (tested) |
| Never ask Aadhaar / OTP / bank | `safety_check` redacts them before anything else runs |
| Auto-expiry | `purge_expired` on startup (`SAATHI_TTL_DAYS`, default 30) |

## API (all under `/api`)

`POST /session` · `POST /chat` · `POST /consent` · `DELETE /session/{id}` · `GET /schemes` · `POST /application/prepare` · `POST /application/decide` · `GET /applications/{id}` · `POST /reminders` · `GET /reminders/{id}` · `GET /audit/{id}` · `POST /demo/fault` · `GET /health`. Interactive docs: http://localhost:8000/docs

## Differences from the deck (deliberate, for a runnable MVP)

| Deck | This MVP | Upgrade path |
|---|---|---|
| LangGraph | Small explicit state machine, same nodes and edges | Wrap each agent as a LangGraph node |
| BGE-M3 + ChromaDB + hybrid BM25 | Pure-Python BM25 over clause chunks (no downloads) | Replace `Index.search` with embeddings + Chroma; keep `rank_schemes` |
| Streamlit UI | FastAPI + plain HTML/JS (one process) | n/a |
| Bhashini / Whisper / IndicTrans2 | Browser speech recognition and speech synthesis (hi-IN, en-IN) | Add a server-side ASR endpoint |
| Gemini + Ollama | Optional Gemini; offline rule extractor fallback | Add an Ollama adapter in `llm.py` |
| Redis, PostgreSQL, Langfuse | SQLite and the in-app trace panel | Swap `db.py`, export the trace |
| Encrypted at rest | **Not implemented** (plain SQLite) | Use SQLCipher or disk encryption before real data |

## Important: the data

`backend/data/schemes.json` holds 14 schemes written from general knowledge for the demo. **It has not been verified against the live official sources.** Before any real use, check every record (criteria, amounts, URLs) against the official site, then update `last_checked`. The Evidence agent treats records older than 180 days as stale. Scheme rules change often.

Other limits: the "BPL" and "SECC" criteria are proxies and always show *verify at the office*; the Class 12 "percentile" rule is approximated by percentage and flagged as such; tracking is simulated; the app gives guidance only and never guarantees approval.

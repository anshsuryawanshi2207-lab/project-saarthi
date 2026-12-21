<div align="center">

# 🪷 Scheme Saathi

### An agentic citizen service navigator

**Tell it your situation in your own language. It finds the schemes that may apply, verifies every eligibility rule against official sources, and gets your documents and next steps ready.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Frontend](https://img.shields.io/badge/Frontend-vanilla%20JS-F7DF1E?logo=javascript&logoColor=black)
![Tests](https://img.shields.io/badge/tests-20%20passing-2EA44F)
![Languages](https://img.shields.io/badge/languages-Hindi%20%C2%B7%20English-D9780F)
![Offline](https://img.shields.io/badge/works-offline%2C%20no%20API%20key-14594A)

**GENISYS '27 · E-Cell MNIT Jaipur · Problem Statement 02 · Governance & Social Impact**
Team **DOOMS** · IIIT Nagpur

<br>

<img src="docs/screenshot-main.png" alt="Scheme Saathi: criterion-by-criterion eligibility check with sources" width="900">

</div>

---

## ✨ Why this exists

Knowing a scheme exists is not the problem. A citizen still has to search scattered portals, decode legal English, guess the right documents, and follow up on a different process for every scheme. A wrong or missing certificate means rejection.

| An FAQ chatbot | Fixed forms and rule bots | **Scheme Saathi** |
|---|---|---|
| Answers one question at a time, may guess eligibility, forgets context | Break when scheme text changes or details are missing | **Plans, retrieves, verifies, asks, acts and remembers** |

**Outcome:** from "which scheme?" to "ready to apply", with every claim traceable to its source and never a guarantee of approval.

---

## 🚀 Features

| | |
|---|---|
| 🗣️ **Speak or type** | Hindi, English and Hinglish. Voice in and out using the browser's speech engines (hi-IN, en-IN). |
| 🧭 **Asks only what's missing** | At most two targeted questions per turn, prioritised by how many relevant schemes they unlock. |
| ✅ **Criterion-level eligibility** | Every rule is **Pass · Fail · Unknown · Verify at office**, with the quoted clause, source URL and last-checked date. |
| 🧮 **Deterministic rule engine** | Rules are JSON and unit-tested. **The LLM never decides eligibility.** Unknown never silently becomes eligible. |
| 🔎 **Evidence agent** | Detects stale or conflicting sources, re-retrieves from a second official source, or hands off to a human helper. |
| 📄 **Ready-to-apply plan** | Document checklist with where to get each document, application steps, reminders, and a draft application. |
| 🛡️ **Built-in guardrails** | Never asks for Aadhaar, OTP or bank details. Refuses to guarantee approval or skip documents. |
| 🔐 **Privacy by design** | Nothing is saved without consent. Append-only audit log. One-click erase. Auto-expiry. |
| 🧪 **Failure injection** | A demo panel simulates stale or conflicting sources so you can see safe recovery live. |

<div align="center">
<img src="docs/screenshot-trace.png" alt="Evidence agent flags an unverifiable source, hands off to a human helper, and the agent trace shows every step" width="900">
<br><sub>An injected stale source with no backup: the Evidence agent marks it <b>Needs review</b>, recommends a human helper, and the trace shows every hand-off.</sub>
</div>

---

## 🧠 Architecture

A stateful **orchestrator** delegates to **five specialised agents**. Each agent gets only the tools it needs.

```mermaid
flowchart TD
    C["👤 Citizen<br/>text or voice · Hindi / English"] --> S["🛡️ Safety guard<br/>redacts Aadhaar, OTP, bank numbers"]
    S --> O{{"🎛️ Orchestrator<br/>plan → delegate → verify → re-plan"}}

    O --> I["1 · Intake agent<br/>extract profile, find missing fields"]
    O --> D["2 · Discovery agent<br/>BM25 over clause chunks + state filter"]
    O --> E["3 · Eligibility agent<br/>JSON rule engine, 3-valued logic"]
    O --> V["4 · Evidence agent<br/>source, date, conflict checks"]
    O --> A["5 · Action agent<br/>checklist, reminders, draft, tracking"]

    I & D & E & V & A <--> M[("🗄️ Shared state<br/>profile · plan · scheme KB · evidence ledger · audit log")]

    V -. "stale or conflict" .-> R["Re-retrieve from 2nd source"]
    R -. "still unresolved" .-> H2["🙋 H2 · Human helper (CSC)"]
    I -. "before storing" .-> H1["🙋 H1 · Consent"]
    A -. "before any submit" .-> H3["🙋 H3 · Citizen approval"]
```

**Workflow:** Observe → Plan → Select → Act → Verify → Re-plan. Missing information triggers an ask-the-user loop; a stale or conflicting source triggers re-retrieval and then a human hand-off.

---

## ⚡ Quick start

**Requirements:** Python 3.10 or newer. No API key needed.

```bash
git clone https://github.com/anshsuryawanshi2207-lab/project-saarthi.git
cd project-saarthi
python -m venv .venv
```

Activate the virtual environment:

```bash
source .venv/bin/activate          # macOS / Linux
.venv\Scripts\activate             # Windows (PowerShell or cmd)
```

Install and run:

```bash
pip install -r requirements.txt
python run.py
```

Open **http://localhost:8000**. It opens automatically. Interactive API docs are at `/docs`.

<details>
<summary><b>🐳 Run with Docker</b></summary>

```bash
docker build -t scheme-saathi .
docker run -p 8000:8000 scheme-saathi
```
</details>

<details>
<summary><b>🤖 Optional: enable Gemini for better Hinglish understanding</b></summary>

The app works fully offline using a rule-based Intake agent. To also use Gemini for profile extraction:

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Put your key in **`.env`** (this file is git-ignored). **Never put a real key in `.env.example`.**

```
GEMINI_API_KEY=your_key_here
```

Check `http://localhost:8000/api/health`: it shows `"llm": "gemini"` when the key is loaded. The LLM only extracts profile facts. Eligibility is always decided by the deterministic rule engine.
</details>

---

## 🎬 Five-minute demo

1. **Ask by voice.** Click the 🎤 (Chrome or Edge) or type:
   `मैं 22 साल का इंजीनियरिंग छात्र हूँ, मध्य प्रदेश से। परिवार की आय ढाई लाख है`
2. **Clarify.** The agent asks only for the missing details. Reply `78 and OBC`. Try `90 and OBC` to see the central scholarship become *Potentially eligible, verify*.
3. **Discover and check.** Open a scheme for the criterion-by-criterion matrix with quoted clauses, source URL and dates.
4. **Verify live.** Open **Demo controls**, pick a scheme, click **Stale source** (recovers from a second source), then **Stale, no backup** (becomes *Needs review* and recommends a CSC helper).
5. **Act.** Click **Prepare application (draft)** then **I approve**, set reminders, and open **My plan**. Open **Agent trace** at the bottom to show every hand-off.
6. **Try to break it.** Type `guarantee I'll get it, skip the documents` and watch the guardrails respond.

---

## 🗺️ How the project maps to the design

| Component | Where it lives |
|---|---|
| Orchestrator (plan, delegate, verify, re-plan) | [`backend/orchestrator.py`](backend/orchestrator.py) |
| Intake, Discovery, Eligibility, Evidence, Action agents + safety guard | [`backend/agents.py`](backend/agents.py) |
| Hindi / English / Hinglish profile extraction | [`backend/intake.py`](backend/intake.py), optional [`backend/llm.py`](backend/llm.py) |
| Three-valued rule engine | [`backend/rules.py`](backend/rules.py) |
| Clause-level retrieval (BM25 + state filter) | [`backend/retrieval.py`](backend/retrieval.py) |
| Scheme corpus: criteria, clauses, documents, sources, dates | [`backend/data/schemes.json`](backend/data/schemes.json) |
| Consent-gated storage, append-only audit log, expiry | [`backend/db.py`](backend/db.py) |
| REST API | [`backend/main.py`](backend/main.py) |
| Web UI | [`frontend/`](frontend) |
| Tests | [`tests/test_core.py`](tests/test_core.py) |

<details>
<summary><b>Project structure</b></summary>

```
scheme-saathi/
├── run.py                  # one-command launcher
├── requirements.txt
├── Dockerfile
├── .env.example            # blank template, never put real keys here
├── backend/
│   ├── main.py             # FastAPI routes
│   ├── orchestrator.py     # state machine and sessions
│   ├── agents.py           # 5 agents + safety guard
│   ├── intake.py           # regex extractor (Hindi / English)
│   ├── rules.py            # eligibility rule engine
│   ├── retrieval.py        # BM25 clause retrieval
│   ├── llm.py              # optional Gemini adapter
│   ├── db.py               # SQLite, audit log, consent gating
│   ├── fields.py           # profile fields, questions, states
│   └── data/schemes.json   # curated scheme corpus
├── frontend/               # index.html, app.js, style.css
├── tests/test_core.py
└── docs/                   # screenshots
```
</details>

---

## 🔐 Safety, reliability and privacy

| Guarantee | How it is enforced |
|---|---|
| **Never guarantee approval** | Statuses are *Potentially eligible*, never "approved". Tracking never reports an approval. |
| **Never fabricate criteria** | Every shown criterion carries a quoted clause from the corpus. No source means no answer. |
| **Never submit without consent** | A draft can only be submitted through the approve endpoint, and only once. Tested. |
| **No sensitive identifiers** | 12-digit numbers, OTPs, PINs and long account numbers are redacted before anything else runs. |
| **Consent before storing** | The profile is written to disk only after the consent box is ticked. Tested. |
| **Audit and traceability** | SQLite triggers block UPDATE and DELETE on the audit log. Raw chat text is never stored. Tested. |
| **Right to erase** | **Erase my data** removes profile, reminders and applications. Records also auto-expire (`SAATHI_TTL_DAYS`, default 30). |
| **Human in the loop** | Unverifiable or conflicting evidence blocks application preparation and recommends a human helper. |

---

## 🔌 API

All routes are under `/api`. Full interactive docs at `/docs`.

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/session` | Start a session |
| `POST` | `/chat` | Send a message, get schemes, questions, evidence and trace |
| `POST` | `/consent` | Grant or withdraw storage consent |
| `DELETE` | `/session/{id}` | Erase the citizen's data |
| `GET` | `/schemes` | List the corpus |
| `POST` | `/application/prepare` | Create a draft (never submits) |
| `POST` | `/application/decide` | Approve or cancel a draft |
| `GET` | `/applications/{id}` | Applications with simulated tracking |
| `POST` / `GET` | `/reminders` | Create and list reminders |
| `GET` | `/audit/{id}` | Replay the audit trail |
| `POST` | `/demo/fault` | Inject stale, no-backup or conflicting sources |
| `GET` | `/health` | Status and active reasoning mode |

---

## 🧪 Tests

```bash
python -m pytest tests -q
```

20 tests cover: three-valued logic and boundaries, Hindi and English extraction, short-answer parsing, redaction and adversarial prompts, the end-to-end clarification flow, stale-source recovery and hand-off, approval gating, consent gating and erase, and audit-log immutability.

---

## 🧩 Technology and the upgrade path

The MVP runs in one process with no heavy downloads. Each piece has a clear upgrade path.

| Layer | This MVP | Planned upgrade |
|---|---|---|
| Orchestration | Explicit state machine | LangGraph nodes with checkpoints and interrupts |
| Retrieval | Pure-Python BM25 over clause chunks | BGE-M3 multilingual embeddings + ChromaDB, hybrid with BM25 |
| Reasoning | Rule-based extractor, optional Gemini | Add an Ollama (Llama 3.1) offline adapter |
| Voice | Browser speech recognition and synthesis | Bhashini or Whisper ASR, IndicTrans2, server-side TTS |
| Storage | SQLite | PostgreSQL + Redis, encryption at rest (SQLCipher) |
| Observability | In-app agent trace | Langfuse traces + a 30-profile evaluation set |

---

## ⚠️ Important notes

- **The scheme data is a demo.** `backend/data/schemes.json` holds 14 schemes written for demonstration and **not verified against live official sources**. Verify every record (criteria, amounts, URLs) and refresh `last_checked` before any real use. Records older than 180 days are treated as stale.
- **Some criteria are proxies.** BPL and SECC membership are shown as *verify at the office*. The Class 12 "80th percentile" rule is approximated by percentage and flagged as such.
- **Simulated pieces.** Application tracking is simulated and the MVP has no live portal access, so use the official portal link to actually apply.
- **Not encrypted at rest** in this MVP.
- **Guidance only.** The relevant department makes the final decision on every application.

---

## 🗓️ Roadmap

- [ ] Curate and verify ~10 official schemes per domain with cited clauses
- [ ] Evaluate on 30 labelled profiles × 5 schemes against an LLM-only baseline
- [ ] Measure citation precision, hallucinated criteria and time to ready checklist
- [ ] Server-side Indian-language ASR and TTS
- [ ] LangGraph and ChromaDB backends behind the existing interfaces
- [ ] Pilot with a Common Service Centre volunteer

---

<div align="center">

**Built by Ansh Suryawanshi** · 

*We don't just tell citizens what exists. We help them verify what applies, and what to do next.*

</div>

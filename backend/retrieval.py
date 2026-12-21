"""Clause-level retrieval (RAG) over the curated scheme corpus.

Pure-Python BM25 so the MVP runs with zero heavy dependencies. Each scheme is split into
chunks (overview + one per criterion + documents) that keep their source URL, authority and
dates, and queries can be filtered by state. To upgrade: swap `Index.search` for
BGE-M3 embeddings + ChromaDB (see README); the interface stays the same.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data" / "schemes.json"
_TOKEN = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)
_STOP = {"the", "a", "an", "of", "for", "to", "and", "in", "is", "i", "am", "my", "me", "can", "get", "what",
         "which", "are", "any", "with", "from", "or", "at", "on", "be", "have", "has", "या", "और", "का", "की",
         "के", "में", "से", "को", "है", "हैं", "मैं", "मुझे", "कौन", "सी", "कोई"}


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOP and len(t) > 1]


def load_corpus() -> dict:
    with open(DATA, encoding="utf-8") as f:
        raw = json.load(f)
    return {"meta": raw["_meta"], "schemes": {s["id"]: s for s in raw["schemes"]}}


class Index:
    def __init__(self, schemes: dict):
        self.schemes = schemes
        self.chunks: list[dict] = []
        for s in schemes.values():
            src = s["source"]
            base = {"scheme_id": s["id"], "url": src["url"], "authority": s["authority"],
                    "state": s.get("state"), "last_checked": src["last_checked"]}
            overview = " ".join([s["name"], s["name_hi"], s["summary_en"], s["summary_hi"],
                                 s["benefit_en"], " ".join(s["tags"]), s["category"]])
            self.chunks.append({**base, "kind": "overview", "text": s["summary_en"], "index_text": overview})
            for c in s["criteria"]:
                t = f'{c["label_en"]}. {c["clause"]} {c.get("label_hi", "")}'
                self.chunks.append({**base, "kind": "criterion", "criterion_id": c["id"], "text": c["clause"],
                                    "index_text": t + " " + s["name"]})
            docs = " ".join(d["name"] for d in s["documents"])
            self.chunks.append({**base, "kind": "documents", "text": docs, "index_text": docs + " " + s["name"]})
        self._tok = [tokenize(c["index_text"]) for c in self.chunks]
        self._df: Counter = Counter()
        for toks in self._tok:
            self._df.update(set(toks))
        self._avgdl = sum(len(t) for t in self._tok) / max(len(self._tok), 1)

    def _score(self, q: list[str], i: int, k1=1.4, b=0.75) -> float:
        toks = self._tok[i]
        tf = Counter(toks)
        n = len(self._tok)
        s = 0.0
        for term in q:
            if term not in tf:
                continue
            idf = math.log(1 + (n - self._df[term] + 0.5) / (self._df[term] + 0.5))
            f = tf[term]
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(toks) / self._avgdl))
        return s

    def search(self, query: str, state: str | None = None, top_k: int = 40) -> list[dict]:
        """Return top chunks. A state filter keeps central schemes plus that state's schemes."""
        q = tokenize(query)
        out = []
        for i, ch in enumerate(self.chunks):
            if state and ch["state"] and ch["state"].lower() != state.lower():
                continue
            sc = self._score(q, i)
            if sc > 0:
                out.append({**ch, "score": round(sc, 3)})
        out.sort(key=lambda x: -x["score"])
        return out[:top_k]

    def rank_schemes(self, query: str, state: str | None = None) -> dict[str, dict]:
        """Aggregate chunk hits to scheme level: best chunk + a small bonus for supporting chunks."""
        hits = self.search(query, state)
        by: dict[str, list] = defaultdict(list)
        for h in hits:
            by[h["scheme_id"]].append(h)
        ranked = {}
        for sid, hs in by.items():
            scores = sorted((h["score"] for h in hs), reverse=True)
            ranked[sid] = {"score": round(scores[0] + 0.3 * sum(scores[1:]), 3), "passages": hs[:3]}
        return ranked

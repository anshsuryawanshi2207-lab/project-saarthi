"""Optional LLM adapter (Gemini via REST, no extra dependency).

If GEMINI_API_KEY is not set, or the call fails, the system silently uses the offline rule
extractor. The LLM is only ever used to *extract profile facts*; eligibility is decided by
the deterministic rule engine.
"""
from __future__ import annotations

import json
import os
import urllib.request

from .fields import FIELDS

PROMPT = """Extract facts about an Indian citizen from the message (Hindi, English or Hinglish).
Return ONLY a JSON object with any of these keys that are explicitly stated (omit unknown ones, never guess):
age(int), gender("male"|"female"), state(full Indian state name in English), occupation("student"|"farmer"|"worker"|"vendor"|"homemaker"|"other"),
income_annual(int rupees per year), category("General"|"OBC"|"SC"|"ST"|"EWS"), education_level("school"|"ug"|"pg"),
class12_percent(number), owns_land(bool), is_widow(bool), is_bpl(bool), is_pregnant(bool), has_girl_child_under10(bool),
income_tax_payer(bool), epfo_esi_member(bool), has_bank_account(bool).
Never output Aadhaar numbers, OTPs or bank details.
Message: """


def enabled() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def extract_profile_llm(text: str, timeout: float = 12.0) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return {}
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": PROMPT + text}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
        raw = data["candidates"][0]["content"]["parts"][0]["text"]
        obj = json.loads(raw)
        return {k: v for k, v in obj.items() if k in FIELDS} if isinstance(obj, dict) else {}
    except Exception:
        return {}

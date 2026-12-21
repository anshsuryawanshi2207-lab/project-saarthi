"""Intake agent helpers: structured profile extraction from Hindi / English / Hinglish text.

Two layers:
  1. `extract_rules`  - offline regex extractor (always available, deterministic, testable)
  2. `llm.extract_profile_llm` - optional Gemini JSON extraction (used when GEMINI_API_KEY is set)
`parse_pending` interprets short answers ("78", "yes", "OBC") for the fields we just asked about.
"""
from __future__ import annotations

import re

from .fields import FIELDS, STATES

_UNITS = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "l": 1e5, "लाख": 1e5,
          "k": 1e3, "thousand": 1e3, "हज़ार": 1e3, "हजार": 1e3, "crore": 1e7, "करोड़": 1e7}
_NUM = r"(\d[\d,]*(?:\.\d+)?)"
SKIP_RE = re.compile(r"don'?t know|do not know|not sure|skip|no idea|पता नहीं|नहीं पता|pata nahi|maloom nahi|मालूम नहीं", re.I)
_END = r"(?=\s|$|[,.!?।])"  # \b does not work after Devanagari vowel signs
YES_RE = re.compile(r"^\s*(yes|y|yeah|yep|haan|han|ha|ji haan|ji|हाँ|हां|जी हाँ|जी हां|जी|है)" + _END, re.I)
NO_RE = re.compile(r"^\s*(no|n|nope|nahi|nahin|na|जी नहीं|नहीं|नही)" + _END, re.I)


def _to_float(s: str) -> float:
    return float(s.replace(",", ""))


def _money_near(text: str, start: int, end: int) -> float | None:
    lo, hi = max(0, start - 45), min(len(text), end + 45)
    win = text[lo:hi]
    t = text.lower()
    m = None
    if re.search(r"ढाई\s*लाख", win):
        val = 250000.0
    elif re.search(r"डेढ़\s*लाख|डेढ\s*लाख", win):
        val = 150000.0
    else:
        for m in re.finditer(r"(₹|rs\.?|inr)?\s*" + _NUM + r"\s*(lakhs?|lacs?|l\b|लाख|k\b|thousand|हज़ार|हजार|crore|करोड़)?", win, re.I):
            sym, num, unit = m.group(1), m.group(2), (m.group(3) or "").lower()
            try:
                n = _to_float(num)
            except ValueError:
                continue
            if unit:
                val = n * _UNITS.get(unit, 1)
                break
            if sym or n >= 1000:
                val = n
                break
        else:
            return None
    if re.search(r"per month|monthly|a month|/month|महीने|मासिक|प्रति माह", win, re.I):
        val *= 12
    return val


def extract_rules(text: str) -> dict:
    """Pull whatever profile facts the text states. Returns only fields that were found."""
    out: dict = {}
    low = text.lower()

    # age
    m = re.search(r"(\d{1,2})\s*(?:years?|yrs?|yr|साल|वर्ष|वर्षीय|बरस)(?:\s*[- ]?old)?", text, re.I)
    if not m:
        m = re.search(r"(?:\bage\b|\baged\b|उम्र|आयु)\s*(?:is|:|-|हैं|है)?\s*(\d{1,2})\b", text, re.I)
    if not m:
        m = re.search(r"(?:i am|i'm|main|मैं)\s+(\d{2})\b", text, re.I)
    if m:
        age = int(m.group(1))
        # "years old daughter" is the child's age, not the speaker's
        tail = text[m.end(): m.end() + 14].lower()
        head = text[max(0, m.start() - 28): m.start()].lower()
        child_after = re.match(r"\s*[- ]*(old\s*)?(daughter|son|girl|child|बेटी|बेटा|बच्ची)", tail)
        child_before = re.search(r"(daughter|\bson\b|child|girl|बेटी|बेटा|बच्ची)[^.\n]{0,20}$", head)
        if 0 < age < 110 and not child_after and not child_before:
            out["age"] = age

    # gender
    if re.search(r"साल की|वर्ष की|\bfemale\b|\bwoman\b|\bgirl\b|\blady\b|महिला|औरत|लड़की|विधवा|\bwidow\b|\bwife\b|पत्नी|\bmother\b|गर्भवती|\bpregnant\b", text, re.I):
        out["gender"] = "female"
    elif re.search(r"साल का|वर्ष का|\bmale\b|\bman\b|\bboy\b|पुरुष|लड़का|आदमी|\bhusband\b|\bfather\b", text, re.I):
        out["gender"] = "male"

    # state
    for canon, aliases in STATES.items():
        if any(re.search(a, low) if a.startswith("\\") else a in low for a in aliases):
            out["state"] = canon
            break

    # occupation (skip when it is about a parent)
    parent_farmer = re.search(r"(father|mother|parents?|dad|mom|son of|daughter of|पिता|माता|माँ|पापा)[^.,\n]{0,30}(farmer|किसान)", text, re.I)
    if re.search(r"street vendor|vendor|hawker|thela|रेहड़ी|फेरी|ठेला|विक्रेता|पटरी", text, re.I):
        out["occupation"] = "vendor"
    elif re.search(r"\bstudent\b|\bstudying\b|\bcollege\b|b\.?tech|\bbe\b student|छात्र|विद्यार्थी|पढ़ाई|पढ़ रहा|पढ़ रही|इंजीनियरिंग|engineering", text, re.I):
        out["occupation"] = "student"
    elif re.search(r"farmer|farming|kisan|agricultur|किसान|खेती", text, re.I) and not parent_farmer:
        out["occupation"] = "farmer"
    elif re.search(r"worker|labou?r|mazdoor|migrant|मजदूर|मज़दूर|श्रमिक|कामगार|दिहाड़ी|construction", text, re.I):
        out["occupation"] = "worker"
    elif re.search(r"housewife|homemaker|गृहिणी|house wife", text, re.I):
        out["occupation"] = "homemaker"

    # education level
    if re.search(r"m\.?tech|mba|\bm\.?sc\b|\bm\.?a\b|post ?graduate|स्नातकोत्तर|\bpg\b", text, re.I):
        out["education_level"] = "pg"
    elif re.search(r"b\.?tech|\bb\.?e\b|\bb\.?sc\b|b\.?com|\bb\.?a\b|bca|engineering|undergrad|degree|स्नातक|इंजीनियरिंग|\bug\b|college|कॉलेज", text, re.I):
        out["education_level"] = "ug"
    elif re.search(r"class\s*(?:9|10|11|12)\b|\b1[0-2]th\b|school|स्कूल", text, re.I) and "occupation" in out:
        out["education_level"] = "school"

    # income
    for kw in re.finditer(r"income|salary|earn|आय|कमाई|कमाते|वेतन|सैलरी|तनख्वाह", text, re.I):
        v = _money_near(text, kw.start(), kw.end())
        if v is not None and v > 0:
            out["income_annual"] = int(v)
            break

    # category
    if re.search(r"\bSC\b|scheduled caste|अनुसूचित जाति", text):
        out["category"] = "SC"
    elif re.search(r"\bST\b|scheduled tribe|अनुसूचित जनजाति|आदिवासी", text):
        out["category"] = "ST"
    elif re.search(r"\bOBC\b|other backward|पिछड़ा|ओबीसी", text, re.I):
        out["category"] = "OBC"
    elif re.search(r"\bEWS\b|ईडब्ल्यूएस", text, re.I):
        out["category"] = "EWS"
    elif re.search(r"general category|\bgeneral\b|सामान्य वर्ग|सामान्य श्रेणी", text, re.I):
        out["category"] = "General"

    # land
    if re.search(r"no land|landless|don'?t (?:own|have) (?:any )?land|भूमिहीन|जमीन नहीं|ज़मीन नहीं|खेत नहीं", text, re.I):
        out["owns_land"] = False
    elif re.search(r"(\d+(?:\.\d+)?)\s*(acre|acres|hectare|hectares|bigha|बीघा|एकड़|हेक्टेयर)|\bown(?:s)? (?:\w+ ){0,2}land|\bmy land\b|अपनी जमीन|मेरी जमीन|मेरे पास.*(जमीन|खेत)|खेत है|जमीन है", text, re.I):
        out["owns_land"] = True

    # flags
    if re.search(r"widow|विधवा", text, re.I):
        out["is_widow"] = True
    if re.search(r"\b(?:not|non)[- ]?bpl\b|\bapl\b|above poverty|बीपीएल नहीं|BPL कार्ड नहीं", text, re.I):
        out["is_bpl"] = False
    elif re.search(r"\bbpl\b|below poverty|गरीबी रेखा|बीपीएल", text, re.I):
        out["is_bpl"] = True
    if re.search(r"pregnan|expecting a baby|गर्भवती|गर्भ", text, re.I):
        out["is_pregnant"] = True
    if re.search(r"(?:do not|don'?t|doesn'?t|no|never)\s+(?:pay|file)\s+(?:any\s+)?income[- ]tax|not an? income[- ]tax payer|आयकर नहीं|टैक्स नहीं", text, re.I):
        out["income_tax_payer"] = False
    elif re.search(r"pay(?:s)? income[- ]tax|income[- ]tax payer|आयकर (?:देता|देती|दाता)", text, re.I):
        out["income_tax_payer"] = True
    if re.search(r"(?:not|no)\s+(?:a\s+)?(?:member of\s+)?(?:epfo|esi|esic|pf)\b|no pf", text, re.I):
        out["epfo_esi_member"] = False
    elif re.search(r"\b(?:epfo|esic|esi)\b member|member of (?:epfo|esi)|\bhave (?:a )?pf\b", text, re.I):
        out["epfo_esi_member"] = True
    if re.search(r"no bank account|don'?t have (?:a )?bank|बैंक खाता नहीं|खाता नहीं", text, re.I):
        out["has_bank_account"] = False
    elif re.search(r"bank account|बैंक खाता|जन धन|jan dhan", text, re.I):
        out["has_bank_account"] = True

    # class 12 marks
    m = re.search(r"(?:12th|class\s*(?:12|xii)|बारहवीं|12वीं|12 वीं|intermediate)[^\d\n]{0,35}(\d{2,3}(?:\.\d+)?)\s*(?:%|percent|प्रतिशत)?", text, re.I)
    if not m:
        m = re.search(r"(\d{2,3}(?:\.\d+)?)\s*(?:%|percent|प्रतिशत)[^\n.]{0,25}(?:in\s+)?(?:12th|class\s*(?:12|xii)|बारहवीं|12वीं)", text, re.I)
    if m:
        v = float(m.group(1))
        if 20 <= v <= 100:
            out["class12_percent"] = v

    # daughter under 10
    m = re.search(r"(?:daughter|बेटी)[^.\n]{0,20}?(\d{1,2})\s*(?:years?|yrs?|साल|वर्ष)", text, re.I) or \
        re.search(r"(\d{1,2})\s*(?:years?|yrs?|साल|वर्ष)[- ]*(?:old\s*)?(?:daughter|बेटी)", text, re.I)
    if m:
        out["has_girl_child_under10"] = int(m.group(1)) < 10

    return out


def _parse_bool(text: str):
    if YES_RE.search(text):
        return True
    if NO_RE.search(text):
        return False
    return None


def parse_pending(text: str, pending: list[str]) -> dict:
    """Interpret a short reply for the fields we just asked about."""
    out: dict = {}
    nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    num_iter = iter(nums)
    bool_val = _parse_bool(text)
    bool_used = False
    for f in pending:
        t = FIELDS[f]["type"]
        if t == "bool" and bool_val is not None and not bool_used:
            out[f] = bool_val
            bool_used = True
        elif t == "percent":
            for n in nums:
                if 20 <= n <= 100:
                    out[f] = n
                    break
        elif t == "int":
            for n in nums:
                if 0 < n < 110:
                    out[f] = int(n)
                    break
        elif t == "money":
            v = _money_near(text, 0, len(text)) if re.search(r"\d|लाख|ढाई|डेढ़", text) else None
            if v:
                out[f] = int(v)
        elif t == "category":
            e = extract_rules(text)
            if "category" in e:
                out[f] = e["category"]
            elif re.search(r"\bsc\b", text, re.I):
                out[f] = "SC"
            elif re.search(r"\bst\b", text, re.I):
                out[f] = "ST"
        elif t == "state":
            e = extract_rules(text)
            if "state" in e:
                out[f] = e["state"]
        elif t == "occupation":
            e = extract_rules(text)
            if "occupation" in e:
                out[f] = e["occupation"]
            elif re.search(r"\bother\b|कुछ और|अन्य", text, re.I):
                out[f] = "other"
        elif t == "gender":
            e = extract_rules(text)
            if "gender" in e:
                out[f] = e["gender"]
            elif re.search(r"\bf\b", text, re.I):
                out[f] = "female"
            elif re.search(r"\bm\b", text, re.I):
                out[f] = "male"
        elif t == "education":
            e = extract_rules(text)
            if "education_level" in e:
                out[f] = e["education_level"]
    return out


def sanitize(profile_update: dict) -> dict:
    """Keep only known fields with valid types (protects the rule engine from bad LLM output)."""
    clean: dict = {}
    for k, v in profile_update.items():
        if k not in FIELDS or v is None:
            continue
        t = FIELDS[k]["type"]
        try:
            if t == "int":
                v = int(v)
                if not 0 < v < 110:
                    continue
            elif t in ("money",):
                v = int(float(v))
                if v < 0:
                    continue
            elif t == "percent":
                v = float(v)
                if not 20 <= v <= 100:
                    continue
            elif t == "bool":
                if not isinstance(v, bool):
                    continue
            elif t == "state":
                if v not in STATES:
                    continue
            elif t == "occupation":
                if v not in ("student", "farmer", "worker", "vendor", "homemaker", "other"):
                    continue
            elif t == "category":
                if v not in ("General", "OBC", "SC", "ST", "EWS"):
                    continue
            elif t == "gender":
                if v not in ("male", "female", "other"):
                    continue
            elif t == "education":
                if v not in ("school", "ug", "pg"):
                    continue
        except (TypeError, ValueError):
            continue
        clean[k] = v
    return clean

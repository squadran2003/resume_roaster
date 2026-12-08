"""Deterministic ghost-job / scam signals, scoring and quote verification.

Everything here is cheap, explainable and runs before (and independently of)
the AI call. Flags are *signals*, never proof: wording shown to users must say
"risk signals", never "this job is fake".
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date

GHOST = "ghost"
SCAM = "scam"

# Points a flag adds to its verdict's 0-100 score.
AI_WEIGHT_POINTS = {1: 10, 2: 20, 3: 35}
GREEN_FLAG_POINTS = 5
MAX_GREEN_REDUCTION = 15
RISK_MEDIUM_AT = 25
RISK_HIGH_AT = 55

_I = re.IGNORECASE

# (type, signal shown to the user, pattern, points)
_RULES = [
    # --- Scam ---
    (SCAM, "Asks you to move the conversation to a messaging app (WhatsApp, Telegram, Signal…)",
     re.compile(r"\b(whats\s?app|telegram|signal\s+(?:app|messenger)|(?:via|on|through)\s+signal\b|wickr|google\s+hangouts)", _I), 30),
    (SCAM, "Interview is held over text or chat only",
     re.compile(r"\b(?:text|chat)[\s-]+(?:based\s+)?interview|\binterview\s+(?:via|over|by)\s+(?:text|chat|instant\s+messag\w*)", _I), 25),
    (SCAM, "Contact address uses a free personal email domain, not a company domain",
     re.compile(r"\b[A-Za-z0-9._%+-]+@(?:gmail|googlemail|yahoo|hotmail|outlook|live|aol|icloud|proton(?:mail)?|gmx|yandex|zoho|mail)\.[a-z.]{2,6}\b", _I), 25),
    (SCAM, "Says you must pay or buy something to get or start the job",
     re.compile(r"\byou(?:'ll|\s+will)?\s+(?:need\s+to|must|have\s+to|are\s+required\s+to)\s+(?:first\s+)?(?:pay|purchase|buy|cover\s+the\s+cost)\b", _I), 35),
    (SCAM, "Mentions a fee for applying, training or onboarding",
     re.compile(r"(?<!no\s)\b(?:application|registration|processing|training|onboarding|placement|enrollment|enrolment)\s+fee\b", _I), 35),
    (SCAM, "Mentions sending you a cheque or mobile deposit (a common fake-cheque pattern)",
     re.compile(r"\b(?:send|mail|deposit|issue)\s+(?:you\s+)?a\s+(?:check|cheque)\b|\bmobile\s+(?:check\s+|cheque\s+)?deposit\b|\b(?:check|cheque)\s+to\s+(?:purchase|buy)\b", _I), 35),
    (SCAM, "Mentions payment by gift card",
     re.compile(r"\bgift\s?cards?\b", _I), 30),
    (SCAM, "Mentions payment in cryptocurrency",
     re.compile(r"\b(?:pay|paid|payment|deposit|send|transfer)\w*\s+(?:\w+\s+){0,4}(?:in\s+|via\s+|with\s+)?(?:bitcoin|btc|crypto(?:currency)?|usdt|tether)\b", _I), 30),
    (SCAM, "Mentions wire transfers or money orders",
     re.compile(r"\bwire\s+transfers?\b|\bmoney\s+orders?\b|\bwestern\s+union\b|\bmoneygram\b", _I), 20),
    (SCAM, "Asks for sensitive personal or financial details up front",
     re.compile(r"\bsocial\s+security\s+(?:number|no\.?)|\bSSN\b|\bbank\s+(?:account|routing)\s+(?:details|number|info(?:rmation)?)\b|\brouting\s+number\b|\bnational\s+insurance\s+number\b|\bpassport\s+(?:copy|scan|number|details)\b|\bcredit\s+card\s+(?:number|details)\b", _I), 30),
    (SCAM, "Uses get-rich-quick language",
     re.compile(r"\b(?:easy|quick|fast)\s+(?:money|cash)\b|\bunlimited\s+earning\s+potential\b|\bbe\s+your\s+own\s+boss\b|\bget\s+paid\s+(?:daily|today|same[\s-]day)\b", _I), 15),
    # --- Ghost ---
    (GHOST, "Says there is no current opening",
     re.compile(r"\bno\s+(?:current|immediate)\s+(?:openings?|vacanc(?:y|ies)|positions?|roles?)\b", _I), 30),
    (GHOST, "Describes a talent pool / pipeline rather than a specific opening",
     re.compile(r"\btalent\s+(?:pool|pipeline|community|network)\b|\bpipeline\s+(?:role|requisition|position)\b|\bevergreen\s+(?:role|position|requisition|posting|req)\b", _I), 25),
    (GHOST, "Says it is always hiring or always accepting applications",
     re.compile(r"\balways\s+(?:accepting|hiring|looking\s+for|recruiting|on\s+the\s+lookout)\b", _I), 20),
    (GHOST, "Mentions future opportunities rather than a current role",
     re.compile(r"\b(?:future|upcoming\s+potential)\s+(?:opportunit(?:y|ies)|openings?|positions?|roles?|vacanc(?:y|ies))\b", _I), 20),
    (GHOST, "Invites a general application / expression of interest",
     re.compile(r"\b(?:general|speculative)\s+applications?\b|\bexpressions?\s+of\s+interest\b", _I), 15),
]

_PAY_CLAIM_RE = re.compile(
    r"\b(?:earn|make|paid|income\s+of)\s+(?:up\s+to\s+|over\s+|at\s+least\s+)?[$£€]\s?(\d[\d,]*)\s*\+?\s*(?:per|a|an|/|each)\s*(day|week)\b",
    _I,
)
_NO_EXPERIENCE_RE = re.compile(r"\bno\s+(?:prior\s+|previous\s+)?experience\s+(?:needed|required|necessary)\b", _I)
_IMPLAUSIBLE_PAY = {"day": 300, "week": 1500}

_SALARY_RE = re.compile(
    r"[$£€¥₹]\s?\d"
    r"|\b\d[\d,.]*\s?k?\s?(?:usd|eur|gbp|cad|aud|nzd|chf|sek|nok|dkk|pln|inr)\b"
    r"|\b\d[\d,.]*\s?k?\s*(?:per|an|a|/)\s*(?:hour|hr|year|yr|annum|month)\b"
    r"|\b(?:salary|pay|compensation|wage)\s+(?:range|band)\s*(?:is|of|:)?\s*\d",
    _I,
)

# Jurisdictions where most postings must include pay (EU Pay Transparency
# Directive, applicable from June 2026, plus US states/Canadian provinces with
# posting laws). Missing pay is a strong ghost signal here, weak elsewhere.
EU_COUNTRIES = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE",
    "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
}
PAY_TRANSPARENCY_SUBDIVISIONS = {
    "US-CA", "US-CO", "US-DC", "US-HI", "US-IL", "US-MA", "US-MD", "US-MN", "US-NJ",
    "US-NY", "US-VT", "US-WA",
    "CA-BC", "CA-ON", "CA-PE",
}
SALARY_POINTS_TRANSPARENCY = 20
SALARY_POINTS_UNKNOWN = 8
SALARY_POINTS_ELSEWHERE = 5

POSTED_OLD_DAYS = 30
POSTED_VERY_OLD_DAYS = 60

_SENTENCE_END = ".!?\n"
_MAX_QUOTE = 200


def _quote_around(text: str, start: int, end: int) -> str:
    """Return the sentence around text[start:end], verbatim, at most _MAX_QUOTE chars."""
    left = start
    while left > 0 and text[left - 1] not in _SENTENCE_END and start - left < _MAX_QUOTE // 2:
        left -= 1
    right = end
    while right < len(text) and text[right] not in _SENTENCE_END and right - end < _MAX_QUOTE // 2:
        right += 1
    if right < len(text) and text[right] in ".!?":
        right += 1
    return text[left:right].strip()


def _flag(kind, signal, quote, weight, origin="rule"):
    return {"type": kind, "signal": signal, "quote": quote, "weight": weight, "origin": origin}


def run_rules(text: str, posted_date: date | None = None, today: date | None = None) -> list:
    """Deterministic red flags for a job description (salary is handled separately)."""
    flags = []
    for kind, signal, pattern, points in _RULES:
        m = pattern.search(text)
        if m:
            flags.append(_flag(kind, signal, _quote_around(text, m.start(), m.end()), points))

    for m in _PAY_CLAIM_RE.finditer(text):
        try:
            amount = int(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if amount >= _IMPLAUSIBLE_PAY[m.group(2).lower()]:
            no_exp = bool(_NO_EXPERIENCE_RE.search(text))
            flags.append(_flag(
                SCAM,
                "Promises unusually high pay" + (" with no experience required" if no_exp else ""),
                _quote_around(text, m.start(), m.end()),
                30 if no_exp else 15,
            ))
            break

    if posted_date:
        age = ((today or date.today()) - posted_date).days
        if age > POSTED_VERY_OLD_DAYS:
            flags.append(_flag(GHOST, f"Posted {age} days ago — roles open this long are often not actively filled", "", 25))
        elif age > POSTED_OLD_DAYS:
            flags.append(_flag(GHOST, f"Posted {age} days ago", "", 12))
    return flags


def has_salary(text: str) -> bool:
    return bool(_SALARY_RE.search(text))


def salary_flag(region: str) -> dict:
    """Ghost flag for a missing pay range, weighted by the job's region."""
    country = region.split("-")[0] if region else ""
    if region in PAY_TRANSPARENCY_SUBDIVISIONS or country in EU_COUNTRIES:
        return _flag(GHOST, "No pay range given, although most postings in this location are expected to include one", "", SALARY_POINTS_TRANSPARENCY)
    if not region:
        return _flag(GHOST, "No pay range given", "", SALARY_POINTS_UNKNOWN)
    return _flag(GHOST, "No pay range given", "", SALARY_POINTS_ELSEWHERE)


_REGION_RE = re.compile(r"^[A-Z]{2}(?:-[A-Z0-9]{1,3})?$")


def normalize_region(country_code, subdivision_code) -> str:
    """Build "US-CO" / "DE" from AI output; return "" if malformed."""
    country = str(country_code or "").strip().upper()
    if country == "UK":
        country = "GB"
    sub = str(subdivision_code or "").strip().upper()
    if "-" in sub:  # model returned "US-CO" in the subdivision field
        sub = sub.split("-", 1)[1]
    region = f"{country}-{sub}" if sub else country
    return region if _REGION_RE.match(region) else ""


_PUNCT_MAP = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", " ": " ",
})


def normalize_for_match(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT_MAP).lower()
    return re.sub(r"\s+", " ", text).strip()


def quote_in_text(quote: str, *haystacks: str) -> bool:
    """True if `quote` appears verbatim (modulo case/whitespace/quotes) in any haystack."""
    q = normalize_for_match(quote or "").strip(" .\"'…")
    if len(q) < 4:
        return False
    return any(q in normalize_for_match(h) for h in haystacks)


def _overlaps(a: str, b: str) -> bool:
    a, b = normalize_for_match(a), normalize_for_match(b)
    return bool(a and b) and (a in b or b in a)


def merge_ai_flags(rule_flags: list, ai_flags, *haystacks: str) -> list:
    """Validate AI red flags and append them to the rule flags.

    AI flags whose quote isn't found verbatim in the job description are
    dropped (cuts hallucinated flags); ones duplicating a rule flag are skipped.
    """
    merged = list(rule_flags)
    if not isinstance(ai_flags, list):
        return merged
    for f in ai_flags[:15]:
        if not isinstance(f, dict):
            continue
        kind = f.get("type")
        signal = str(f.get("signal") or "").strip()[:300]
        quote = str(f.get("quote") or "").strip()[:_MAX_QUOTE * 2]
        if kind not in (GHOST, SCAM) or not signal or not quote_in_text(quote, *haystacks):
            continue
        if any(r["type"] == kind and r["quote"] and _overlaps(r["quote"], quote) for r in merged):
            continue
        try:
            weight = int(f.get("weight", 1))
        except (TypeError, ValueError):
            weight = 1
        merged.append(_flag(kind, signal, quote, AI_WEIGHT_POINTS.get(max(1, min(3, weight))), origin="ai"))
    return merged


def clean_green_flags(ai_flags, *haystacks: str) -> list:
    cleaned = []
    if not isinstance(ai_flags, list):
        return cleaned
    for f in ai_flags[:10]:
        if not isinstance(f, dict) or f.get("type") not in (GHOST, SCAM):
            continue
        signal = str(f.get("signal") or "").strip()[:300]
        quote = str(f.get("quote") or "").strip()[:_MAX_QUOTE * 2]
        if signal and quote_in_text(quote, *haystacks):
            cleaned.append({"type": f["type"], "signal": signal, "quote": quote})
    return cleaned


def clean_questions(questions) -> list:
    if not isinstance(questions, list):
        return []
    return [str(q).strip()[:300] for q in questions[:8] if isinstance(q, str) and q.strip()]


def score(red_flags: list, green_flags: list, kind: str) -> tuple[int, str]:
    """0-100 score and low/medium/high risk for one verdict."""
    points = sum(f["weight"] for f in red_flags if f["type"] == kind)
    greens = sum(1 for f in green_flags if f["type"] == kind)
    points -= min(MAX_GREEN_REDUCTION, greens * GREEN_FLAG_POINTS)
    value = max(0, min(100, points))
    if value >= RISK_HIGH_AT:
        risk = "high"
    elif value >= RISK_MEDIUM_AT:
        risk = "medium"
    else:
        risk = "low"
    return value, risk


# Where to report a suspected scam, by country (plus the job board itself).
_REPORT_LINKS = {
    "US": [
        {"label": "FTC — ReportFraud", "url": "https://reportfraud.ftc.gov/"},
        {"label": "FBI Internet Crime Complaint Center (IC3)", "url": "https://www.ic3.gov/"},
    ],
    "GB": [{"label": "Action Fraud", "url": "https://www.actionfraud.police.uk/"}],
    "CA": [{"label": "Canadian Anti-Fraud Centre", "url": "https://antifraudcentre-centreantifraude.ca/"}],
    "AU": [{"label": "Scamwatch", "url": "https://www.scamwatch.gov.au/"}],
}
_INTERNATIONAL_REPORT = {"label": "econsumer.gov (international)", "url": "https://econsumer.gov/"}


def report_links(region: str) -> list:
    country = region.split("-")[0] if region else ""
    return _REPORT_LINKS.get(country, []) + [_INTERNATIONAL_REPORT]

"""
Structured protest-event extraction (rules + Nepal gazetteer).

For an article classified Protest, pull out the fields the dashboard needs:
location (+ lat/lon for the map), event date, organizations, political parties,
participant count, protest type, main issue, and violence level. No API key -
everything is regex + the curated lexicons in ``gazetteer``.

The extraction is deliberately conservative: when a field can't be found it's
left null rather than guessed, so the map/timeline only ever show real signal.
Swap this for an LLM extractor later by matching the ``extract_event`` signature.
"""

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime

from ..gazetteer import (NEPAL_LOCATIONS, POLITICAL_PARTIES, PROTEST_TYPES,
                         VIOLENCE_TERMS)


@dataclass
class ProtestEvent:
    location: str = None
    latitude: float = None
    longitude: float = None
    event_date: str = None
    organizations: list = field(default_factory=list)
    parties: list = field(default_factory=list)
    participants: int = None
    protest_type: str = None
    main_issue: str = None
    violence_level: str = "unknown"

    def as_dict(self):
        return asdict(self)


# --- locations ----------------------------------------------------------------
# Match longest names first so "Kathmandu Valley" wins over "Kathmandu".
_LOCATION_ORDER = sorted(NEPAL_LOCATIONS, key=len, reverse=True)


def _find_location(text):
    for name in _LOCATION_ORDER:
        if name.lower() == "nepal":
            continue  # only use the country centroid as a last resort
        if re.search(r"\b" + re.escape(name.lower()) + r"\b", text.lower()):
            lat, lon = NEPAL_LOCATIONS[name]
            return name, lat, lon
    if "nepal" in text.lower():
        lat, lon = NEPAL_LOCATIONS["Nepal"]
        return "Nepal", lat, lon
    return None, None, None


# --- dates --------------------------------------------------------------------
_MONTHS = ("january february march april may june july august september "
           "october november december").split()
_MONTH_RE = "|".join(_MONTHS) + "|" + "|".join(m[:3] for m in _MONTHS)
_DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})\s+(" + _MONTH_RE + r")\s+(\d{4})\b", re.I),
    re.compile(r"\b(" + _MONTH_RE + r")\s+(\d{1,2}),?\s+(\d{4})\b", re.I),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
]


def _find_event_date(text, fallback_iso):
    """Try to read an explicit date from the text; else use the publish date."""
    for pat in _DATE_PATTERNS:
        m = pat.search(text)
        if m:
            for fmt_try in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y",
                            "%Y-%m-%d"):
                try:
                    cleaned = m.group(0).replace(",", "")
                    return datetime.strptime(cleaned, fmt_try).strftime("%Y-%m-%d")
                except ValueError:
                    continue
    if fallback_iso:
        return fallback_iso[:10]  # YYYY-MM-DD slice of the ISO publish time
    return None


# --- participants -------------------------------------------------------------
_MULT = {"hundred": 100, "hundreds": 100, "thousand": 1000, "thousands": 1000,
         "lakh": 100000, "lakhs": 100000, "dozens": 12}
_PARTICIPANT_RE = re.compile(
    r"\b(\d[\d,]*)\s*(?:\+)?\s*(hundred|thousand|lakh|people|protesters|"
    r"demonstrators|students|activists|participants)?", re.I)
# Allow a few adjectives between the crowd word and the noun, e.g.
# "thousands of Gen Z protesters", "hundreds of angry demonstrators".
_WORD_CROWD_RE = re.compile(
    r"\b(dozens|hundreds|thousands)\s+of\s+(?:[\w-]+\s+){0,3}?"
    r"(?:people|protesters|demonstrators|students|activists|youths?)", re.I)


def _find_participants(text):
    m = _WORD_CROWD_RE.search(text)
    if m:
        return _MULT.get(m.group(1).lower())
    best = None
    for m in _PARTICIPANT_RE.finditer(text):
        num = int(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").lower()
        if unit in _MULT:
            num *= _MULT[unit]
        elif unit not in ("people", "protesters", "demonstrators", "students",
                          "activists", "participants"):
            continue  # a bare number not tied to a crowd word -> ignore
        best = max(best or 0, num)
    return best


# --- organizations ------------------------------------------------------------
# Capitalized multi-word spans ending in an org-ish word - lightweight NER.
_ORG_RE = re.compile(
    r"\b([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,4}\s+"
    r"(?:Party|Union|Federation|Association|Committee|Front|Forum|"
    r"Organization|Organisation|Alliance|Council|Movement|Morcha|Manch))\b")


def _find_organizations(text, parties):
    party_lower = {p.lower() for p in parties}
    orgs = set()
    for m in _ORG_RE.finditer(text):
        org = re.sub(r"^(The|A|An)\s+", "", m.group(1).strip())
        # Don't double-list parties/unions already captured separately.
        if org.lower() in party_lower:
            continue
        if any(p in org.lower() or org.lower() in p for p in party_lower):
            continue
        orgs.add(org)
    return sorted(orgs)[:8]


def _find_parties(text_lower):
    found = []
    for canonical, aliases in POLITICAL_PARTIES.items():
        if any(a.strip() in text_lower for a in aliases):
            found.append(canonical)
    return found


# --- protest type & violence --------------------------------------------------
def _find_protest_type(text_lower):
    scores = {}
    for ptype, terms in PROTEST_TYPES.items():
        scores[ptype] = sum(1 for t in terms if t in text_lower)
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


def _find_violence(text_lower):
    if any(t in text_lower for t in VIOLENCE_TERMS["violent"]):
        return "violent"
    if any(t in text_lower for t in VIOLENCE_TERMS["minor"]):
        return "minor"
    if any(t in text_lower for t in VIOLENCE_TERMS["peaceful"]):
        return "peaceful"
    return "unknown"


# --- main issue ---------------------------------------------------------------
_ISSUE_HINTS = [
    ("corruption", ["corruption", "scam", "bribery", "embezzl"]),
    ("monarchy restoration", ["monarchy", "king", "hindu state", "royalist"]),
    ("federalism / governance", ["federalism", "constitution", "governance",
                                  "government resign", "prime minister resign"]),
    ("price / inflation", ["price hike", "inflation", "fuel price", "cost of living"]),
    ("jobs / migration", ["unemployment", "jobs", "migrant", "labour"]),
    ("students / education", ["exam", "university", "tuition", "college", "student"]),
    ("load-shedding / infrastructure", ["load-shedding", "electricity", "road",
                                         "water supply", "infrastructure"]),
    ("citizenship / identity", ["citizenship", "madhesi", "madhesh", "identity"]),
]


def _find_main_issue(text_lower):
    for label, hints in _ISSUE_HINTS:
        if any(h in text_lower for h in hints):
            return label
    return None


# --- public API ---------------------------------------------------------------
def extract_event(text, published_at=None):
    """Extract a ``ProtestEvent`` from cleaned article text."""
    text = text or ""
    tl = text.lower()

    location, lat, lon = _find_location(text)
    parties = _find_parties(tl)
    ev = ProtestEvent(
        location=location, latitude=lat, longitude=lon,
        event_date=_find_event_date(text, published_at),
        organizations=_find_organizations(text, set(parties)),
        parties=parties,
        participants=_find_participants(text),
        protest_type=_find_protest_type(tl),
        main_issue=_find_main_issue(tl),
        violence_level=_find_violence(tl),
    )
    return ev

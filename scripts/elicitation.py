"""Elicitation sub-agent.

Converts a structured buyer request (parsed from the free-form user message)
into a schema-valid ``buyer_profile``. In production an LLM performs the
synthesis; here we implement a deterministic, rule-based synthesizer seeded by
the persona taxonomy so the pipeline runs end-to-end without an LLM call while
remaining schema-valid and auditable.
"""
from __future__ import annotations

import logging
import re
import uuid
from typing import Any

from .config import Config
from .scoring import CRITERIA, derive_weights_from_top3

log = logging.getLogger("sba.elicitation")


_PERSONA_KEYWORDS: dict[str, list[str]] = {
    "P-GAMER": ["game", "gaming", "emulat", "fps", "frame", "pubg", "genshin"],
    "P-PHOTOGRAPHER": ["photo", "camera", "low light", "low-light", "video", "vlog", "shoot"],
    "P-BUDGET": ["cheap", "budget", "afford", "under $", "value", "inexpensive"],
    "P-BUSINESS": ["work", "business", "mdm", "enterprise", "email", "security", "it policy"],
    "P-MINIMALIST": ["keep", "years", "long lasting", "repair", "minimal", "no bloat", "durable"],
    "P-ECOSYSTEM-SWITCHER": ["switch", "ios to android", "android to ios", "leave apple", "leave android"],
}

_SIGNAL_TO_CRITERION: list[tuple[str, str]] = [
    (r"gaming|gamer|game|emulat|fps|frame", "performance"),
    (r"photo|camera|low.?light|video|vlog|shoot", "camera"),
    (r"commute|battery|charge|all.?day|endurance", "battery"),
    (r"keep.{0,15}year|no.?e-?waste|repair|longev|minimal", "software_longevity"),
    (r"icloud|android auto|apple watch|samsung watch|ecosystem|switch", "ecosystem_fit"),
    (r"cheap|budget|under|value|afford", "price_value"),
    (r"display|screen|bright|hz|oled|refresh", "display"),
]


def classify_persona(text: str) -> str | None:
    t = text.lower()
    best, best_hits = None, 0
    for persona, kws in _PERSONA_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in t)
        if hits > best_hits:
            best, best_hits = persona, hits
    return best if best_hits > 0 else None


def detect_adoption_profile(text: str) -> str:
    t = text.lower()
    if re.search(r"latest|cutting.?edge|day.?one|preorder|beta", t):
        return "early-adopter"
    if re.search(r"wait|proven|stable|mature|reviews", t):
        return "late-majority"
    return "pragmatist"


def detect_criteria_signals(text: str) -> list[str]:
    t = text.lower()
    found: list[str] = []
    for pattern, crit in _SIGNAL_TO_CRITERION:
        if re.search(pattern, t) and crit not in found:
            found.append(crit)
    return found


def detect_budget(text: str, request: dict) -> tuple[int, int, str, bool]:
    """Return (min, max, currency). Parses explicit numbers in the request or text."""
    budget = request.get("budget") or {}
    if isinstance(budget, dict) and budget.get("max"):
        return int(budget.get("min", 0)), int(budget["max"]), str(budget.get("currency", "USD")), True
    m = re.findall(r"(?:usd|\$)\s?(\d{3,4})|(\d{3,4})\s?(?:usd|dollars|\$)", text.lower())
    nums = [int(x) for pair in m for x in pair if x]
    if nums:
        return 0, max(nums), "USD", True
    return 0, 1300, "USD", False


def detect_ecosystem(text: str, request: dict) -> tuple[str, str]:
    t = text.lower()
    current = request.get("current_ecosystem", "unknown")
    pref = request.get("ecosystem", "any")
    if "iphone" in t or "ios" in t or "apple" in t:
        if current in ("unknown", None):
            current = "ios"
        if pref in ("any", None, "unknown"):
            pref = "ios"
    if "android" in t or "samsung" in t or "pixel" in t:
        if current in ("unknown", None):
            current = "android"
        if pref in ("any", None, "unknown"):
            pref = "android"
    return pref, current


def synthesize_profile(request: dict, cfg: Config) -> dict:
    """Build a schema-valid buyer_profile from a structured request dict.

    ``request`` keys (all optional):
      text (str), jobs (list[str]), budget ({max,currency,min}),
      current_ecosystem, ecosystem, must_haves (list[str]), nice_to_haves,
      horizon_years, plans_trade_in, top3 (list[str]), persona_override
    """
    text = str(request.get("text", ""))
    persona = request.get("persona_override") or classify_persona(text) or None
    adoption = detect_adoption_profile(text)
    signals = detect_criteria_signals(text)

    budget_min, budget_max, currency, budget_found = detect_budget(text, request)
    ecosystem, current_ecosystem = detect_ecosystem(text, request)

    raw_jobs = request.get("jobs") or []
    if not raw_jobs and text:
        # synthesize a single functional job from the request text
        raw_jobs = [text.strip()[:200] or "Use a reliable daily smartphone"]
    jobs = []
    for j in raw_jobs[:5]:
        kind = "functional"
        if any(w in j.lower() for w in ["feel", "enjoy", "love", "happy"]):
            kind = "emotional"
        elif any(w in j.lower() for w in ["impress", "status", "others see"]):
            kind = "social"
        weight_hint = signals[0] if signals else None
        jobs.append({"statement": j, "kind": kind, "weight_hint": weight_hint})

    must_haves = list(request.get("must_haves") or [])
    nice_to_haves = list(request.get("nice_to_haves") or [])
    horizon = int(request.get("horizon_years") or 3)
    plans_trade_in = bool(request.get("plans_trade_in", True))

    # weights
    top3 = list(request.get("top3") or signals[:3] or [])
    # ensure valid criterion names
    top3 = [c for c in top3 if c in CRITERIA][:3]
    defaults = cfg.get("default_weights", default={})
    weights, source = derive_weights_from_top3(top3, defaults)

    assumptions: dict[str, str] = {}
    if not request.get("jobs"):
        assumptions["jobs"] = f"inferred from request text: '{text[:60]}'"
    if not request.get("budget") and not budget_found:
        assumptions["constraints.budget.max"] = f"no explicit budget; assumed {budget_max} {currency}"
    elif not request.get("budget") and budget_found:
        assumptions["constraints.budget.max"] = f"parsed from text: {budget_max} {currency}"
    if not request.get("ecosystem"):
        assumptions["constraints.ecosystem"] = f"inferred from text: {ecosystem}"
    if not request.get("horizon_years"):
        assumptions["ownership.horizon_years"] = f"assumed {horizon} years"
    if not top3:
        assumptions["priorities.top3"] = "no priorities stated; used default weights"
    if not must_haves:
        assumptions["constraints.must_haves"] = "none stated; baseline must-bes only"

    # depth
    tension = len(signals) + (1 if current_ecosystem not in (None, "unknown", "none") and ecosystem != current_ecosystem else 0)
    if tension <= 1:
        depth = "low"
    elif tension <= 3:
        depth = "medium"
    else:
        depth = "high"

    profile = {
        "profile_id": f"bp-{uuid.uuid4().hex[:10]}",
        "prior_persona": persona,
        "jobs": jobs,
        "constraints": {
            "budget": {"min": budget_min, "max": budget_max},
            "currency": currency,
            "ecosystem": ecosystem,
            "current_ecosystem": current_ecosystem,
            "must_haves": must_haves,
            "nice_to_haves": nice_to_haves,
            "indifferent_to": [],
            "screen_size_band": None,
        },
        "priorities": {
            "top3": top3,
            "weights": weights,
            "source": source,
        },
        "ownership": {
            "horizon_years": horizon,
            "plans_trade_in": plans_trade_in,
            "carrier_bands": request.get("carrier_bands", []),
        },
        "adoption_profile": adoption,
        "assumptions": assumptions,
        "elicitation_depth": depth,
    }
    log.info("synthesized profile %s (persona=%s depth=%s weights_source=%s)",
             profile["profile_id"], persona, depth, source)
    return profile



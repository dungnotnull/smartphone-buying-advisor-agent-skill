"""Unit tests for elicitation + end-to-end orchestrator integration."""
import pytest

from scripts.config import Config
from scripts.elicitation import classify_persona, detect_criteria_signals, detect_budget, synthesize_profile
from scripts.orchestrator import advise


@pytest.fixture(scope="module")
def cfg():
    return Config()


def test_classify_persona_gamer():
    assert classify_persona("I want a phone for high-framerate gaming and emulation") == "P-GAMER"


def test_classify_persona_photographer():
    assert classify_persona("low-light photography and 4K video vlog") == "P-PHOTOGRAPHER"


def test_classify_persona_none_for_generic():
    assert classify_persona("hello there") is None


def test_detect_criteria_signals():
    sigs = detect_criteria_signals("I need great battery life and a bright OLED display for gaming")
    assert "battery" in sigs and "display" in sigs and "performance" in sigs


def test_detect_budget_from_text():
    mn, mx, cur, found = detect_budget("I have about 800 dollars to spend", {})
    assert found and mx == 800


def test_synthesize_profile_schema_valid(cfg):
    from scripts.schemas import validate
    profile = synthesize_profile({"text": "camera phone under 1000, keep 4 years"}, cfg)
    errs = validate(profile, "buyer_profile", strict=False)
    assert errs == []
    assert profile["priorities"]["source"] in ("elicited_top3", "default")


def test_advise_returns_valid_recommendation(cfg):
    from scripts.schemas import validate
    rec = advise({"text": "I shoot low-light photos, budget 1000, keep 4 years, camera matters most"}, cfg)
    errs = validate(rec, "scored_recommendation", strict=False)
    assert errs == [], errs
    assert rec["guardrail_report"]["passed"] is True
    assert rec["top_pick"] is not None
    # PR-13 robustness attached
    assert rec["methodology"].get("robustness") is not None


def test_advise_graceful_fallback_on_no_candidates(cfg):
    # absurdly low budget -> pre-filter removes all -> degraded path
    rec = advise({"text": "I want a phone", "budget": {"max": 1, "currency": "USD"}}, cfg)
    # either disqualified-only (guardrail pass) or degraded; both schema-valid
    from scripts.schemas import validate
    errs = validate(rec, "scored_recommendation", strict=False)
    assert errs == [], errs

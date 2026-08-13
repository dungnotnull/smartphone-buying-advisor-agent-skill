"""Tool registry: schemas + handler implementations for agent-invocable tools.

See references/hooks-and-tools.md. Each tool exposes a JSON-schema input/output
and a pure handler. The orchestrator resolves tools by name through
``ToolRegistry``.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Callable

from .config import Config
from .schemas import assert_valid

log = logging.getLogger("sba.tools")


class ToolError(Exception):
    """Raised on tool input/handler failure."""


ToolHandler = Callable[[dict, dict], Any]


class Tool:
    __slots__ = ("name", "description", "invoked_by", "input_schema_name",
                 "output_schema_name", "handler")

    def __init__(
        self,
        name: str,
        description: str,
        invoked_by: list[str],
        handler: ToolHandler,
        input_schema_name: str | None = None,
        output_schema_name: str | None = None,
    ) -> None:
        self.name = name
        self.description = description
        self.invoked_by = invoked_by
        self.handler = handler
        self.input_schema_name = input_schema_name
        self.output_schema_name = output_schema_name


class ToolRegistry:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self._tools: dict[str, Tool] = {}
        self._log: list[dict] = []

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ToolError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise ToolError(f"unknown tool: {name}")
        return self._tools[name]

    def names(self) -> list[str]:
        return sorted(self._tools.keys())

    def call(self, name: str, input_data: dict, ctx: dict) -> Any:
        tool = self.get(name)
        strict = bool(self.cfg.flag("enable_strict_schema_validation"))
        if strict and tool.input_schema_name:
            assert_valid(input_data, tool.input_schema_name, self.cfg)
        start = time.perf_counter()
        try:
            output = tool.handler(input_data, ctx)
        except Exception as exc:
            self._log.append({"tool": name, "latency_ms": round((time.perf_counter() - start) * 1000, 2), "valid": False, "error": str(exc)})
            raise ToolError(f"tool '{name}' failed: {exc}") from exc
        if strict and tool.output_schema_name and output is not None:
            assert_valid(output, tool.output_schema_name, self.cfg)
        self._log.append({"tool": name, "latency_ms": round((time.perf_counter() - start) * 1000, 2), "valid": True})
        return output

    def call_log(self) -> list[dict]:
        return list(self._log)


# --------------------------------------------------------------------------
# Tool handlers
# --------------------------------------------------------------------------

def lookup_phone_catalog(input_data: dict, ctx: dict) -> list[dict]:
    from .catalog import filter_candidates, load_catalog
    cfg: Config = ctx["config"]
    filters = input_data.get("filters", {})
    phones = load_catalog(cfg)
    return filter_candidates(
        phones,
        budget_max=filters.get("budget_max"),
        ecosystem=filters.get("ecosystem"),
        must_haves=filters.get("must_haves"),
    )


def validate_buyer_profile(input_data: dict, ctx: dict) -> dict:
    from .schemas import validate
    cfg: Config = ctx["config"]
    strict = bool(cfg.flag("enable_strict_schema_validation"))
    errors = validate(input_data, "buyer_profile", strict=False)
    return {"valid": len(errors) == 0, "errors": errors}


def compute_mcda_scores(input_data: dict, ctx: dict) -> list[dict]:
    from .scoring import score_candidates
    profile = input_data["buyer_profile"]
    candidates = input_data["candidates"]
    weights = profile.get("priorities", {}).get("weights", {})
    budget_max = profile.get("constraints", {}).get("budget", {}).get("max")
    switching_costs = ctx.get("switching_costs")
    cfg: Config = ctx["config"]
    precision = int(cfg.get("agents", "scoring", "score_precision", default=2) or 2)
    return score_candidates(
        candidates, weights, buyer_max_budget=budget_max,
        score_precision=precision, switching_costs=switching_costs,
    )


def compute_tco(input_data: dict, ctx: dict) -> dict:
    from .tco import compute_tco as _tco
    profile = input_data["buyer_profile"]
    candidate = input_data["candidate"]
    horizon = int(input_data.get("ownership_horizon_years",
                                 profile.get("ownership", {}).get("horizon_years", 3)))
    currency = input_data.get("currency", "USD")
    switching_kwargs = input_data.get("switching_kwargs", {})
    plans_trade_in = bool(profile.get("ownership", {}).get("plans_trade_in", True))
    return _tco(candidate, profile, ownership_horizon_years=horizon,
                currency=currency, switching_kwargs=switching_kwargs,
                plans_trade_in=plans_trade_in)


def render_recommendation(input_data: dict, ctx: dict) -> dict:
    """Compose the final scored-recommendation object."""
    from datetime import datetime, timezone
    import uuid

    profile = input_data["buyer_profile"]
    scored = input_data["scored_candidates"]
    trade_offs = input_data.get("trade_offs", [])
    disqualified = input_data.get("disqualified", [])
    spec_flag = input_data.get("spec_flag")
    top_k = int(ctx.get("top_k", 3))
    include_runner_up = bool(ctx.get("include_runner_up", True))

    scored = scored[:top_k]
    top_pick = scored[0]["phone_id"] if scored else None
    runner_up = scored[1]["phone_id"] if include_runner_up and len(scored) > 1 else None

    assumptions_list = []
    for field, value in profile.get("assumptions", {}).items():
        assumptions_list.append(f"{field} = {value}")
    assumptions_list.extend(input_data.get("extra_assumptions", []))

    rec = {
        "recommendation_id": f"rec-{uuid.uuid4().hex[:12]}",
        "buyer_profile_id": profile["profile_id"],
        "methodology": {
            "model": "Weighted MCDA (additive, PR-15) with Kano must-be gate; TOPSIS cross-validated (PR-13)",
            "principles": ["PR-01", "PR-02", "PR-04", "PR-08", "PR-10", "PR-12", "PR-13", "PR-15", "PR-20", "PR-26", "PR-27"],
            "weight_source": profile.get("priorities", {}).get("source", "default"),
            "notes": input_data.get("methodology_notes", []),
            "robustness": ctx.get("robustness"),
        },
        "scored_candidates": scored,
        "top_pick": top_pick,
        "runner_up": runner_up,
        "trade_offs": trade_offs,
        "spec_flag": spec_flag,
        "disqualified": disqualified,
        "assumptions": assumptions_list,
        "disclaimer": (
            "This recommendation applies a transparent weighted-scoring model using the "
            "specifications and benchmarks available at generation time. Prices, update "
            "commitments, and trade-in values are estimates - verify locally before purchase. "
            "It is general consumer guidance, not professional financial advice."
        ),
        "guardrail_report": {"passed": True, "violations": []},
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    return rec


def guardrail_check(rec: dict, cfg: Config) -> dict:
    """Validate a recommendation against references/guardrails.md."""
    violations: list[str] = []
    scored = rec.get("scored_candidates", [])
    if not scored:
        # disqualified-only path is allowed; otherwise an error
        if not rec.get("disqualified"):
            violations.append("empty recommendation with no disqualified list")
    else:
        top_k = int(cfg.get("agents", "recommendation", "top_k", default=3) or 3)
        if len(scored) > top_k:
            violations.append(f"more than top_k={top_k} finalists ({len(scored)})")
        if not rec.get("disclaimer") or len(rec["disclaimer"]) < 10:
            violations.append("missing or too-short disclaimer")
        if cfg.flag("enable_spec_flagging") and rec.get("spec_flag") is None and len(scored) >= 2:
            # spec_flag may legitimately be None; not a violation. Only flag
            # when the top-spec differs but no flag emitted -> handled by engine.
            pass
        if (cfg.get("agents", "recommendation", "require_trade_off_section", default=True)
                and len(scored) >= 2 and not rec.get("trade_offs")):
            violations.append("required trade_offs section is empty (>=2 finalists)")
        for sc in scored:
            if not sc.get("tco") and cfg.flag("enable_ecosystem_tco"):
                violations.append(f"candidate {sc.get('phone_id')} missing TCO block")
    if not rec.get("methodology", {}).get("principles"):
        violations.append("methodology missing principle citations")
    return {"passed": len(violations) == 0, "violations": violations}


# --------------------------------------------------------------------------
# Registry construction
# --------------------------------------------------------------------------

def build_registry(cfg: Config) -> ToolRegistry:
    reg = ToolRegistry(cfg)
    reg.register(Tool(
        name="lookup_phone_catalog",
        description="Filter the phone catalog by budget/ecosystem/must-haves.",
        invoked_by=["router", "scoring"],
        handler=lookup_phone_catalog,
        output_schema_name=None,
    ))
    reg.register(Tool(
        name="validate_buyer_profile",
        description="Validate a buyer_profile object against its JSON schema.",
        invoked_by=["elicitation"],
        handler=validate_buyer_profile,
        input_schema_name="buyer_profile",
    ))
    reg.register(Tool(
        name="compute_mcda_scores",
        description="Run weighted MCDA scoring over candidate phones.",
        invoked_by=["scoring"],
        handler=compute_mcda_scores,
    ))
    reg.register(Tool(
        name="compute_tco",
        description="Compute TCO + switching cost for one candidate.",
        invoked_by=["ecosystem_tco"],
        handler=compute_tco,
    ))
    reg.register(Tool(
        name="render_recommendation",
        description="Compose the final scored-recommendation object.",
        invoked_by=["recommendation"],
        handler=render_recommendation,
        output_schema_name="scored_recommendation",
    ))
    return reg


# Tool input schemas (inline for the non-file-backed tools).
TOOL_INPUT_SCHEMAS = {
    "lookup_phone_catalog": {
        "type": "object",
        "properties": {
            "filters": {
                "type": "object",
                "properties": {
                    "budget_max": {"type": "number"},
                    "ecosystem": {"enum": ["ios", "android", "harmonyos", "any"]},
                    "must_haves": {"type": "array", "items": {"type": "string"}},
                },
            }
        },
    },
    "compute_mcda_scores": {
        "type": "object",
        "required": ["buyer_profile", "candidates"],
        "properties": {
            "buyer_profile": {"type": "object"},
            "candidates": {"type": "array", "items": {"type": "object"}},
        },
    },
    "compute_tco": {
        "type": "object",
        "required": ["buyer_profile", "candidate"],
        "properties": {
            "buyer_profile": {"type": "object"},
            "candidate": {"type": "object"},
            "ownership_horizon_years": {"type": "integer", "minimum": 1, "maximum": 8},
            "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
            "switching_kwargs": {"type": "object"},
        },
    },
    "render_recommendation": {
        "type": "object",
        "required": ["buyer_profile", "scored_candidates"],
        "properties": {
            "buyer_profile": {"type": "object"},
            "scored_candidates": {"type": "array", "items": {"type": "object"}},
            "trade_offs": {"type": "array", "items": {"type": "object"}},
            "disqualified": {"type": "array", "items": {"type": "object"}},
            "spec_flag": {"type": ["object", "null"]},
            "extra_assumptions": {"type": "array", "items": {"type": "string"}},
            "methodology_notes": {"type": "array", "items": {"type": "string"}},
        },
    },
}


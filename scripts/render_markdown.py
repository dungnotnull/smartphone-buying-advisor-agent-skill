"""Markdown renderer for a scored-recommendation object.

Produces the human-readable output described in references/output-templates.md.
The agent renders this on top of the validated JSON returned by the orchestrator.
"""
from __future__ import annotations

from typing import Any

from .scoring import CRITERIA


def _fmt_money(v: float | int | None, currency: str = "USD") -> str:
    if v is None:
        return "n/a"
    sym = {"USD": "$", "EUR": "EUR ", "GBP": "GBP ", "VND": ""}.get(currency, f"{currency} ")
    return f"{sym}{v:,.0f}"


def render_markdown(rec: dict, raw_by_id: dict[str, dict] | None = None) -> str:
    """Render a validated recommendation dict as Markdown per output-templates.md."""
    raw_by_id = raw_by_id or {}
    lines: list[str] = []
    profile_id = rec.get("buyer_profile_id", "buyer")
    lines.append(f"# Smartphone Recommendation for {profile_id}\n")

    methodology = rec.get("methodology", {})
    lines.append("## Method")
    lines.append(methodology.get("model", "Weighted MCDA"))
    if methodology.get("weight_source"):
        lines.append(f"- Weight source: **{methodology['weight_source']}**")
    if methodology.get("principles"):
        lines.append(f"- Principles applied: {', '.join(methodology['principles'])}")
    for note in methodology.get("notes", []):
        lines.append(f"- {note}")
    rb = methodology.get("robustness") or {}
    if rb:
        t = rb.get("topsis", {}) or {}
        se = rb.get("sensitivity", {}) or {}
        agree_txt = (f" (TOPSIS prefers {t.get('topsis_winner')}; weighted winner ranks {t.get('topsis_rank_of_weighted_winner')} by TOPSIS)" if not t.get("agreement") else "")
        lines.append(f"- Robustness: TOPSIS agreement = {t.get('agreement')}{agree_txt}; weight-perturbation stability = {se.get('top_pick_stability')} ({'robust' if se.get('robust') else 'weight-sensitive'}) [PR-13/PR-15]")
    lines.append("")

    scored = rec.get("scored_candidates", [])
    if not scored:
        lines.append("## No phone passed your must-haves\n")
        for d in rec.get("disqualified", []):
            lines.append(f"- **{d.get('name') or d.get('phone_id')}** — failed: "
                         + ", ".join(d.get("failed_requirements", [])) + "  [PR-02]")
        lines.append("\nOptions: relax a must-have, raise your budget to the next tier, "
                     "or tell me which must-have is flexible.")
        lines.append("")
        lines.append("## Disclaimer")
        lines.append(rec.get("disclaimer", ""))
        return "\n".join(lines)

    top = scored[0]
    runner = scored[1] if len(scored) > 1 else None
    top_name = top.get("name") or top.get("phone_id")
    lines.append(f"## Top pick: {top_name}  (composite {top.get('composite_score')}/100)\n")
    top_phone = raw_by_id.get(top["phone_id"], {})
    if top_phone:
        lines.append(f"**Why it fits:** balanced against your weighted priorities "
                     f"(top criterion = "
                     f"{max(top['criterion_utilities'], key=top['criterion_utilities'].get)}).")
    if runner:
        lines.append(f"**Runner-up:** {runner.get('name')} ({runner.get('composite_score')}/100)\n")

    # Scores table
    lines.append("### Scores")
    lines.append("| criterion (weight) | top | runner-up |")
    lines.append("|---|---|---|")
    w = top.get("weights_used", {})
    for c in CRITERIA:
        tv = top["criterion_utilities"].get(c, 0)
        rv = runner["criterion_utilities"].get(c, "") if runner else ""
        lines.append(f"| {c} ({w.get(c, 0):.2f}) | {tv} | {rv} |")
    lines.append(f"| **composite** | **{top.get('composite_score')}** | "
                 f"**{runner.get('composite_score') if runner else ''}** |")
    lines.append("")

    # TCO
    tco = top.get("tco")
    if tco:
        lines.append(f"### Total cost of ownership ({rec.get('_horizon_years','?')} yrs)")
        lines.append(f"- Sticker: {_fmt_money(tco.get('sticker_price'), tco.get('currency'))}   "
                     f"Switching: {_fmt_money(tco.get('switching_cost'), tco.get('currency'))}   "
                     f"Subs: {_fmt_money(tco.get('subscriptions_total'), tco.get('currency'))}   "
                     f"Trade-in: -{_fmt_money(tco.get('expected_trade_in'), tco.get('currency'))}   "
                     f"Repairs: {_fmt_money(tco.get('expected_repair'), tco.get('currency'))}")
        lines.append(f"- **TCO: {_fmt_money(tco.get('tco'), tco.get('currency'))}** "
                     f"(~{_fmt_money(tco.get('annualized_tco'), tco.get('currency'))}/yr)  [PR-12]")
        lines.append("")

    # Trade-offs
    if rec.get("trade_offs"):
        lines.append("### Trade-offs")
        for t in rec["trade_offs"]:
            lines.append(f"- **{t.get('dimension')}** — {t.get('trade_off')}  [{t.get('principle')}]")
            lines.append(f"  - evidence: {t.get('evidence')}")
        lines.append("")

    # Spec flag
    sf = rec.get("spec_flag")
    if sf:
        lines.append("### Spec flag")
        lines.append(sf.get("message", "") + "  [PR-04/08]")
        lines.append("")

    # Disqualified
    if rec.get("disqualified"):
        lines.append("### Also considered but disqualified")
        for d in rec["disqualified"]:
            lines.append(f"- **{d.get('name') or d.get('phone_id')}** — failed must-be: "
                         + ", ".join(d.get("failed_requirements", [])) + "  [PR-02]")
        lines.append("")

    # Assumptions
    if rec.get("assumptions"):
        lines.append("## Assumptions made for you")
        for a in rec["assumptions"]:
            lines.append(f"- {a} — say \"actually, ...\" to override.")
        lines.append("")

    lines.append("## Disclaimer")
    lines.append(rec.get("disclaimer", ""))
    return "\n".join(lines)

"""Turn raw SEC XBRL concepts into a compact set of headline metrics.

Different filers tag the same line item differently, so each metric carries a
list of candidate us-gaap tags tried in priority order. For every metric we
pull the value for the filing's period and the same period one year earlier so
we can compute year-over-year growth.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.services.earnings import sec_client

# Candidate us-gaap tags per metric, most-common first.
METRIC_TAGS = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
    ],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "eps_diluted": ["EarningsPerShareDiluted"],
    "eps_basic": ["EarningsPerShareBasic"],
}

# Human labels + formatting hints for the frontend / narrative.
METRIC_LABELS = {
    "revenue": ("Revenue", "usd"),
    "gross_profit": ("Gross Profit", "usd"),
    "operating_income": ("Operating Income", "usd"),
    "net_income": ("Net Income", "usd"),
    "eps_diluted": ("Diluted EPS", "per_share"),
    "eps_basic": ("Basic EPS", "per_share"),
}


def _days(start: str, end: str) -> int:
    d0 = datetime.strptime(start, "%Y-%m-%d")
    d1 = datetime.strptime(end, "%Y-%m-%d")
    return (d1 - d0).days


def _bucket(kind: str) -> tuple[int, int]:
    # Quarterly filings report ~13 weeks; annual filings report the full year.
    return (60, 100) if kind == "quarter" else (330, 400)


def _duration_facts(units: dict) -> tuple[list[dict], str]:
    """Return (facts, unit_label) for the first populated unit in a concept."""
    for unit_label, facts in units.items():
        # Only keep facts that describe a period (have both start and end).
        flow = [f for f in facts if f.get("start") and f.get("end")]
        if flow:
            return flow, unit_label
    return [], ""


def _pick_current(facts: list[dict], period_end: str, kind: str) -> Optional[dict]:
    lo, hi = _bucket(kind)
    cands = [
        f
        for f in facts
        if f.get("end") == period_end and lo <= _days(f["start"], f["end"]) <= hi
    ]
    if not cands:
        return None
    # Prefer the value from the actual 10-Q/10-K, most recently filed last.
    cands.sort(key=lambda f: (f.get("form") in ("10-Q", "10-K"), f.get("filed", "")))
    return cands[-1]


def _pick_prior(facts: list[dict], period_end: str, kind: str) -> Optional[dict]:
    lo, hi = _bucket(kind)
    target = datetime.strptime(period_end, "%Y-%m-%d")
    best = None
    best_gap = None
    for f in facts:
        if not (lo <= _days(f["start"], f["end"]) <= hi):
            continue
        end = datetime.strptime(f["end"], "%Y-%m-%d")
        offset = (target - end).days
        if 330 <= offset <= 400:  # roughly one year earlier
            gap = abs(offset - 365)
            if best_gap is None or gap < best_gap:
                best, best_gap = f, gap
    return best


def _growth(current: Optional[float], prior: Optional[float]) -> Optional[float]:
    if current is None or prior is None or prior == 0:
        return None
    return (current - prior) / abs(prior)


def extract_metrics(cik: str, period_end: str, form: str) -> tuple[dict, Optional[str]]:
    """Build the metric block for a filing.

    Returns (metrics, fiscal_period_label). ``fiscal_period_label`` is inferred
    from the XBRL fiscal-period tag on the revenue fact when available.
    """
    kind = "quarter" if form.startswith("10-Q") else "year"
    metrics: dict[str, dict] = {}
    fiscal_period: Optional[str] = None

    for key, tags in METRIC_TAGS.items():
        current = prior = None
        current_fact = None
        for tag in tags:
            concept = sec_client.get_concept(cik, tag)
            if not concept:
                continue
            facts, _unit = _duration_facts(concept.get("units", {}))
            if not facts:
                continue
            cur = _pick_current(facts, period_end, kind)
            if cur is None:
                continue
            current = cur.get("val")
            current_fact = cur
            pri = _pick_prior(facts, period_end, kind)
            prior = pri.get("val") if pri else None
            break

        label, fmt = METRIC_LABELS[key]
        metrics[key] = {
            "label": label,
            "format": fmt,
            "current": current,
            "prior": prior,
            "yoy_growth": _growth(current, prior),
        }
        if key == "revenue" and current_fact:
            fy = current_fact.get("fy")
            fp = current_fact.get("fp")
            if fp and fy:
                label_fp = "FY" if fp == "FY" else fp
                fiscal_period = f"{label_fp} FY{fy}"

    # Derived margins (ratio of two headline metrics for the current period).
    rev = metrics.get("revenue", {}).get("current")
    metrics["margins"] = {
        "gross": _ratio(metrics.get("gross_profit", {}).get("current"), rev),
        "operating": _ratio(metrics.get("operating_income", {}).get("current"), rev),
        "net": _ratio(metrics.get("net_income", {}).get("current"), rev),
    }

    return metrics, fiscal_period


def _ratio(part: Optional[float], whole: Optional[float]) -> Optional[float]:
    if part is None or whole in (None, 0):
        return None
    return part / whole

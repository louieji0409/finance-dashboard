"""Generate a readable earnings narrative from the computed metrics.

Uses the Claude API when ANTHROPIC_API_KEY is configured; otherwise falls back
to a deterministic rules-only summary so the feature works without a key.
"""

from __future__ import annotations

import json
from typing import Optional

from app.config import (
    ANTHROPIC_API_KEY,
    EARNINGS_LLM_MODEL,
    EARNINGS_LLM_MAX_TOKENS,
)

SYSTEM_PROMPT = (
    "You are an equity research analyst. You are given the headline figures "
    "from a public company's latest SEC filing (10-Q or 10-K). Write a concise, "
    "neutral briefing for a busy investor. Do not invent numbers that are not in "
    "the data; if a figure is missing, say so plainly. Do not give buy/sell "
    "advice. Respond with a single JSON object and nothing else, matching:\n"
    '{"summary": "<2-4 sentence overview>", '
    '"highlights": ["<short bullet>", ...], '
    '"risks": ["<short bullet on a concern or watch-item>", ...]}'
)


def _fmt_usd(v: Optional[float]) -> str:
    if v is None:
        return "n/a"
    a = abs(v)
    if a >= 1e9:
        return f"${v / 1e9:.2f}B"
    if a >= 1e6:
        return f"${v / 1e6:.2f}M"
    return f"${v:,.0f}"


def _fmt_pct(v: Optional[float]) -> str:
    return "n/a" if v is None else f"{v * 100:+.1f}%"


def _facts_block(snapshot: dict) -> str:
    m = snapshot["metrics"]
    lines = [
        f"Company: {snapshot.get('name')} ({snapshot.get('ticker')})",
        f"Filing: {snapshot.get('form_type')} for {snapshot.get('fiscal_period') or snapshot.get('period_end')}",
        f"Period ended: {snapshot.get('period_end')}",
        "",
    ]
    for key in ("revenue", "gross_profit", "operating_income", "net_income"):
        d = m.get(key, {})
        lines.append(
            f"- {d.get('label', key)}: {_fmt_usd(d.get('current'))} "
            f"(YoY {_fmt_pct(d.get('yoy_growth'))}, prior {_fmt_usd(d.get('prior'))})"
        )
    eps = m.get("eps_diluted", {})
    lines.append(
        f"- {eps.get('label', 'Diluted EPS')}: "
        f"{eps.get('current') if eps.get('current') is not None else 'n/a'} "
        f"(YoY {_fmt_pct(eps.get('yoy_growth'))})"
    )
    margins = m.get("margins", {})
    lines.append(
        f"- Margins: gross {_fmt_pct(margins.get('gross'))}, "
        f"operating {_fmt_pct(margins.get('operating'))}, "
        f"net {_fmt_pct(margins.get('net'))}"
    )
    return "\n".join(lines)


def generate(snapshot: dict) -> dict:
    """Return {"summary", "highlights", "risks", "model"} for a snapshot."""
    if ANTHROPIC_API_KEY:
        try:
            return _generate_with_claude(snapshot)
        except Exception as exc:  # noqa: BLE001 - fall back rather than fail the request
            fallback = _rule_based(snapshot)
            fallback["summary"] = (
                f"[Claude unavailable, showing rules-only summary: {exc}] "
                + fallback["summary"]
            )
            return fallback
    return _rule_based(snapshot)


def _generate_with_claude(snapshot: dict) -> dict:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=EARNINGS_LLM_MODEL,
        max_tokens=EARNINGS_LLM_MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": "Here are the figures:\n\n" + _facts_block(snapshot),
            }
        ],
    )
    text = "".join(b.text for b in message.content if b.type == "text").strip()
    data = _parse_json(text)
    return {
        "summary": data.get("summary", "").strip(),
        "highlights": [str(h) for h in data.get("highlights", []) if h],
        "risks": [str(r) for r in data.get("risks", []) if r],
        "model": EARNINGS_LLM_MODEL,
    }


def _parse_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from the model response."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _rule_based(snapshot: dict) -> dict:
    """Deterministic summary used when no Claude API key is configured."""
    m = snapshot["metrics"]
    name = snapshot.get("name") or snapshot.get("ticker")
    period = snapshot.get("fiscal_period") or snapshot.get("period_end")
    rev = m.get("revenue", {})
    ni = m.get("net_income", {})

    summary = (
        f"{name} reported {rev.get('label', 'Revenue').lower()} of "
        f"{_fmt_usd(rev.get('current'))} for {period}"
    )
    if rev.get("yoy_growth") is not None:
        summary += f", {_fmt_pct(rev['yoy_growth'])} year over year"
    summary += (
        f". Net income was {_fmt_usd(ni.get('current'))}"
        + (
            f" ({_fmt_pct(ni['yoy_growth'])} YoY)."
            if ni.get("yoy_growth") is not None
            else "."
        )
    )

    highlights: list[str] = []
    for key in ("revenue", "operating_income", "net_income"):
        d = m.get(key, {})
        if d.get("yoy_growth") is not None:
            direction = "grew" if d["yoy_growth"] >= 0 else "declined"
            highlights.append(
                f"{d['label']} {direction} {_fmt_pct(d['yoy_growth'])} YoY to "
                f"{_fmt_usd(d.get('current'))}."
            )
    margins = m.get("margins", {})
    if margins.get("net") is not None:
        highlights.append(f"Net margin was {_fmt_pct(margins['net'])}.")

    risks: list[str] = []
    for key in ("revenue", "net_income", "operating_income"):
        d = m.get(key, {})
        if d.get("yoy_growth") is not None and d["yoy_growth"] < 0:
            risks.append(f"{d['label']} fell {_fmt_pct(d['yoy_growth'])} year over year.")
    if margins.get("net") is not None and margins["net"] < 0:
        risks.append("The company reported a net loss for the period.")
    if not risks:
        risks.append("No obvious red flags in the headline figures; review the full filing for detail.")

    return {
        "summary": summary,
        "highlights": highlights,
        "risks": risks,
        "model": "rules-only",
    }

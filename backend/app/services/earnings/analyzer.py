"""Orchestrates the earnings agent: fetch filing -> compute metrics ->
generate narrative -> persist an EarningsAnalysis row."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.schemas import WatchlistCompany, EarningsAnalysis
from app.services.earnings import sec_client, metrics as metrics_mod, llm


class AnalysisError(Exception):
    pass


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def ensure_cik(company: WatchlistCompany) -> WatchlistCompany:
    """Resolve and cache the company's CIK/name from its ticker if missing."""
    if not company.cik:
        info = sec_client.resolve_ticker(company.ticker)
        company.cik = info["cik"]
        if not company.name:
            company.name = info["name"]
    return company


def build_snapshot(ticker: str, cik: str, name: Optional[str]) -> dict:
    """Fetch the latest 10-Q/10-K and compute a metrics snapshot."""
    submissions = sec_client.get_submissions(cik)
    name = name or submissions.get("name")
    filing = sec_client.latest_periodic_filing(submissions)
    if not filing or not filing.get("report_date"):
        raise AnalysisError(
            f"No 10-Q or 10-K on file for {ticker} yet."
        )

    metrics, fiscal_period = metrics_mod.extract_metrics(
        cik, filing["report_date"], filing["form"]
    )
    if metrics.get("revenue", {}).get("current") is None:
        raise AnalysisError(
            f"Could not extract financial figures for {ticker}'s "
            f"{filing['form']} ({filing['report_date']})."
        )

    return {
        "ticker": ticker.upper(),
        "cik": cik,
        "name": name,
        "form_type": filing["form"],
        "filing_date": filing["filing_date"],
        "period_end": filing["report_date"],
        "accession_number": filing["accession_number"],
        "fiscal_period": fiscal_period,
        "metrics": metrics,
    }


def analyze_company(db: Session, company: WatchlistCompany) -> EarningsAnalysis:
    """Run the full pipeline for one watchlist company and upsert the result.

    Re-analysing the same filing period overwrites the prior row so the summary
    reflects the current model/data, but a new filing period creates a new row.
    """
    ensure_cik(company)
    snapshot = build_snapshot(company.ticker, company.cik, company.name)
    narrative = llm.generate(snapshot)

    period_end = _parse_date(snapshot["period_end"])
    existing = (
        db.query(EarningsAnalysis)
        .filter(
            EarningsAnalysis.company_id == company.id,
            EarningsAnalysis.period_end == period_end,
        )
        .first()
    )
    analysis = existing or EarningsAnalysis(company_id=company.id)

    analysis.ticker = snapshot["ticker"]
    analysis.cik = snapshot["cik"]
    analysis.form_type = snapshot["form_type"]
    analysis.fiscal_period = snapshot["fiscal_period"]
    analysis.filing_date = _parse_date(snapshot["filing_date"])
    analysis.period_end = period_end
    analysis.accession_number = snapshot["accession_number"]
    analysis.metrics_json = json.dumps(snapshot["metrics"])
    analysis.summary = narrative["summary"]
    analysis.highlights_json = json.dumps(narrative["highlights"])
    analysis.risks_json = json.dumps(narrative["risks"])
    analysis.llm_model = narrative["model"]

    # Keep the cached company metadata fresh.
    if snapshot.get("name") and not company.name:
        company.name = snapshot["name"]

    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


def to_out(analysis: EarningsAnalysis) -> dict:
    """Shape an EarningsAnalysis row for the API (decode the JSON columns)."""
    def _load(raw, default):
        if not raw:
            return default
        try:
            return json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            return default

    return {
        "id": analysis.id,
        "ticker": analysis.ticker,
        "cik": analysis.cik,
        "name": analysis.company.name if analysis.company else None,
        "form_type": analysis.form_type,
        "fiscal_period": analysis.fiscal_period,
        "filing_date": analysis.filing_date,
        "period_end": analysis.period_end,
        "accession_number": analysis.accession_number,
        "metrics": _load(analysis.metrics_json, None),
        "summary": analysis.summary,
        "highlights": _load(analysis.highlights_json, []),
        "risks": _load(analysis.risks_json, []),
        "llm_model": analysis.llm_model,
        "created_at": analysis.created_at,
    }

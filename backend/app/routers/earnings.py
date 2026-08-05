"""API for the earnings agent: manage a watchlist of public companies and
generate/read AI-assisted analyses of their latest SEC filings."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import WatchlistCompany, EarningsAnalysis
from app.models.pydantic_schemas import (
    WatchlistCompanyCreate,
    WatchlistCompanyOut,
    EarningsAnalysisOut,
)
from app.services.earnings import sec_client, analyzer
from app.services.earnings.analyzer import AnalysisError

router = APIRouter()


# ---------------------------------------------------------------------------
# Watchlist
# ---------------------------------------------------------------------------
@router.get("/watchlist", response_model=list[WatchlistCompanyOut])
def list_watchlist(active_only: bool = True, db: Session = Depends(get_db)):
    q = db.query(WatchlistCompany)
    if active_only:
        q = q.filter(WatchlistCompany.is_active.is_(True))
    return q.order_by(WatchlistCompany.ticker).all()


@router.post("/watchlist", response_model=WatchlistCompanyOut, status_code=201)
def add_to_watchlist(payload: WatchlistCompanyCreate, db: Session = Depends(get_db)):
    ticker = payload.ticker.strip().upper()
    if not ticker:
        raise HTTPException(400, "Ticker is required")

    existing = (
        db.query(WatchlistCompany).filter(WatchlistCompany.ticker == ticker).first()
    )
    if existing:
        if not existing.is_active:
            existing.is_active = True
            db.commit()
            db.refresh(existing)
        return existing

    # Resolve the ticker up front so we fail fast on typos / non-SEC filers.
    try:
        info = sec_client.resolve_ticker(ticker)
    except sec_client.SECError as exc:
        raise HTTPException(404, str(exc))

    company = WatchlistCompany(ticker=ticker, cik=info["cik"], name=info["name"])
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@router.delete("/watchlist/{ticker}", status_code=204)
def remove_from_watchlist(ticker: str, db: Session = Depends(get_db)):
    company = (
        db.query(WatchlistCompany)
        .filter(WatchlistCompany.ticker == ticker.strip().upper())
        .first()
    )
    if not company:
        raise HTTPException(404, "Company not on watchlist")
    company.is_active = False
    db.commit()


# ---------------------------------------------------------------------------
# Analyses
# ---------------------------------------------------------------------------
@router.post("/analyze/{ticker}", response_model=EarningsAnalysisOut)
def analyze_one(ticker: str, db: Session = Depends(get_db)):
    """Fetch the latest filing for one watchlist company and analyse it."""
    company = (
        db.query(WatchlistCompany)
        .filter(WatchlistCompany.ticker == ticker.strip().upper())
        .first()
    )
    if not company:
        raise HTTPException(404, "Company not on watchlist. Add it first.")
    try:
        analysis = analyzer.analyze_company(db, company)
    except (AnalysisError, sec_client.SECError) as exc:
        raise HTTPException(422, str(exc))
    return analyzer.to_out(analysis)


@router.post("/analyze-all", response_model=list[EarningsAnalysisOut])
def analyze_all(db: Session = Depends(get_db)):
    """Run the agent across the whole active watchlist (the earnings-season job).

    Individual failures are collected into each result's summary rather than
    aborting the whole batch.
    """
    companies = (
        db.query(WatchlistCompany)
        .filter(WatchlistCompany.is_active.is_(True))
        .order_by(WatchlistCompany.ticker)
        .all()
    )
    results = []
    for company in companies:
        try:
            analysis = analyzer.analyze_company(db, company)
            results.append(analyzer.to_out(analysis))
        except (AnalysisError, sec_client.SECError) as exc:
            results.append(
                {
                    "id": 0,
                    "ticker": company.ticker,
                    "cik": company.cik,
                    "name": company.name,
                    "form_type": None,
                    "fiscal_period": None,
                    "filing_date": None,
                    "period_end": None,
                    "accession_number": None,
                    "metrics": None,
                    "summary": f"Could not analyse: {exc}",
                    "highlights": [],
                    "risks": [],
                    "llm_model": None,
                    "created_at": None,
                }
            )
    return results


@router.get("/analyses", response_model=list[EarningsAnalysisOut])
def list_analyses(db: Session = Depends(get_db)):
    """Return the latest stored analysis for each active watchlist company."""
    companies = (
        db.query(WatchlistCompany)
        .filter(WatchlistCompany.is_active.is_(True))
        .all()
    )
    out = []
    for company in companies:
        latest = (
            db.query(EarningsAnalysis)
            .filter(EarningsAnalysis.company_id == company.id)
            .order_by(EarningsAnalysis.period_end.desc())
            .first()
        )
        if latest:
            out.append(analyzer.to_out(latest))
    return out


@router.get("/analyses/{ticker}", response_model=list[EarningsAnalysisOut])
def analyses_for_ticker(ticker: str, db: Session = Depends(get_db)):
    """Return all stored analyses for one company, newest period first."""
    company = (
        db.query(WatchlistCompany)
        .filter(WatchlistCompany.ticker == ticker.strip().upper())
        .first()
    )
    if not company:
        raise HTTPException(404, "Company not on watchlist")
    rows = (
        db.query(EarningsAnalysis)
        .filter(EarningsAnalysis.company_id == company.id)
        .order_by(EarningsAnalysis.period_end.desc())
        .all()
    )
    return [analyzer.to_out(r) for r in rows]

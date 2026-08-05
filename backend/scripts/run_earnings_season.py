#!/usr/bin/env python3
"""Run the earnings agent across the whole watchlist, once.

This is the piece you schedule (cron, systemd timer, CI job) so that every
earnings season each tracked company's latest 10-Q/10-K is fetched, analysed,
and stored automatically. It reuses the exact same pipeline as the API.

Usage (from the backend/ directory):

    python -m scripts.run_earnings_season

Configure via environment variables (see app/config.py):
    SEC_USER_AGENT       required-ish; a real contact string for SEC EDGAR
    ANTHROPIC_API_KEY    optional; enables Claude narratives (else rules-only)
    EARNINGS_LLM_MODEL   optional; defaults to claude-opus-5
    DATABASE_URL         optional; defaults to sqlite:///./finance.db

Example crontab entry (weekdays at 6am, quarter-aware cadence is fine too):
    0 6 * * 1-5  cd /path/to/backend && /path/to/venv/bin/python -m scripts.run_earnings_season >> earnings.log 2>&1
"""

from __future__ import annotations

import sys

from app.database import SessionLocal, engine, Base
from app.models.schemas import WatchlistCompany
from app.services.earnings import analyzer
from app.services.earnings.analyzer import AnalysisError
from app.services.earnings import sec_client


def main() -> int:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        companies = (
            db.query(WatchlistCompany)
            .filter(WatchlistCompany.is_active.is_(True))
            .order_by(WatchlistCompany.ticker)
            .all()
        )
        if not companies:
            print("Watchlist is empty. Add tickers via the UI or the API first.")
            return 0

        print(f"Analysing {len(companies)} companies...")
        failures = 0
        for company in companies:
            try:
                analysis = analyzer.analyze_company(db, company)
                print(
                    f"  ✓ {company.ticker}: {analysis.form_type} "
                    f"{analysis.fiscal_period or analysis.period_end} "
                    f"[{analysis.llm_model}]"
                )
            except (AnalysisError, sec_client.SECError) as exc:
                failures += 1
                print(f"  ✗ {company.ticker}: {exc}")

        print(f"Done. {len(companies) - failures} succeeded, {failures} failed.")
        return 1 if failures else 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())

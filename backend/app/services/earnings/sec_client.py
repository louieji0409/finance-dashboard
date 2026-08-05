"""Thin client over the free SEC EDGAR data APIs.

EDGAR exposes structured XBRL financials with no API key required, only a
descriptive ``User-Agent`` header. See https://www.sec.gov/os/webmaster-faq.

Endpoints used:
  * ticker -> CIK map:  https://www.sec.gov/files/company_tickers.json
  * filing history:     https://data.sec.gov/submissions/CIK##########.json
  * single XBRL concept: https://data.sec.gov/api/xbrl/companyconcept/CIK##########/us-gaap/<Tag>.json
"""

from __future__ import annotations

import threading
from typing import Optional

import httpx

from app.config import SEC_USER_AGENT, SEC_TIMEOUT_SECONDS

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
CONCEPT_URL = (
    "https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{tag}.json"
)


class SECError(Exception):
    """Raised when EDGAR cannot satisfy a request (unknown ticker, etc.)."""


# Cache the (large) ticker->CIK map process-wide; it changes rarely.
_ticker_map: Optional[dict[str, dict]] = None
_ticker_lock = threading.Lock()


def _client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"},
        timeout=SEC_TIMEOUT_SECONDS,
        follow_redirects=True,
    )


def _load_ticker_map() -> dict[str, dict]:
    global _ticker_map
    if _ticker_map is not None:
        return _ticker_map
    with _ticker_lock:
        if _ticker_map is not None:
            return _ticker_map
        with _client() as c:
            resp = c.get(TICKERS_URL)
            resp.raise_for_status()
            raw = resp.json()
        # raw is {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}
        mapping: dict[str, dict] = {}
        for entry in raw.values():
            mapping[entry["ticker"].upper()] = {
                "cik": str(entry["cik_str"]).zfill(10),
                "name": entry.get("title", ""),
            }
        _ticker_map = mapping
        return _ticker_map


def resolve_ticker(ticker: str) -> dict:
    """Return {"cik": "0000320193", "name": "Apple Inc."} for a ticker symbol."""
    info = _load_ticker_map().get(ticker.strip().upper())
    if not info:
        raise SECError(
            f"Ticker '{ticker}' not found in SEC EDGAR. "
            "Only US-listed companies that file with the SEC are supported."
        )
    return info


def get_submissions(cik: str) -> dict:
    """Return the EDGAR submissions document (company metadata + recent filings)."""
    cik = cik.zfill(10)
    with _client() as c:
        resp = c.get(SUBMISSIONS_URL.format(cik=cik))
        if resp.status_code == 404:
            raise SECError(f"No SEC submissions found for CIK {cik}")
        resp.raise_for_status()
        return resp.json()


def get_concept(cik: str, tag: str) -> Optional[dict]:
    """Return the XBRL company-concept document for one us-gaap tag.

    Returns ``None`` when the company never reported that particular tag
    (a 404 from EDGAR), which is normal — different filers use different tags.
    """
    cik = cik.zfill(10)
    with _client() as c:
        resp = c.get(CONCEPT_URL.format(cik=cik, tag=tag))
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


def latest_periodic_filing(submissions: dict) -> Optional[dict]:
    """Pick the most recent 10-Q or 10-K from a submissions document.

    Returns a dict with form/filing_date/report_date/accession_number, or None
    when the company has no periodic report on file.
    """
    recent = submissions.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    filing_dates = recent.get("filingDate", [])
    report_dates = recent.get("reportDate", [])
    accessions = recent.get("accessionNumber", [])

    for i, form in enumerate(forms):
        if form in ("10-Q", "10-K"):
            return {
                "form": form,
                "filing_date": filing_dates[i] if i < len(filing_dates) else None,
                "report_date": report_dates[i] if i < len(report_dates) else None,
                "accession_number": accessions[i] if i < len(accessions) else None,
            }
    return None

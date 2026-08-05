import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
EXPORT_DIR = BASE_DIR / "exports"
TEMPLATE_DIR = BASE_DIR / "app" / "templates"

UPLOAD_DIR.mkdir(exist_ok=True)
EXPORT_DIR.mkdir(exist_ok=True)
TEMPLATE_DIR.mkdir(exist_ok=True)

# TODO: Replace with your QuickBooks P&L template path once uploaded.
# Place your template file in backend/app/templates/quickbooks_pl_template.json
QUICKBOOKS_PL_TEMPLATE_PATH = TEMPLATE_DIR / "quickbooks_pl_template.json"


# ---------------------------------------------------------------------------
# Earnings agent – public-company financial report analysis
# ---------------------------------------------------------------------------

# SEC EDGAR requires a descriptive User-Agent on every request. Point it at a
# real contact so the SEC can reach you if your traffic misbehaves.
#   https://www.sec.gov/os/webmaster-faq#developers
SEC_USER_AGENT = os.getenv(
    "SEC_USER_AGENT",
    "finance-dashboard earnings agent (contact: set SEC_USER_AGENT env var)",
)
SEC_TIMEOUT_SECONDS = float(os.getenv("SEC_TIMEOUT_SECONDS", "30"))

# Claude API is used to turn the raw XBRL numbers into a readable narrative.
# When ANTHROPIC_API_KEY is unset the agent falls back to a deterministic,
# rules-only summary so the feature still works without a key.
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
EARNINGS_LLM_MODEL = os.getenv("EARNINGS_LLM_MODEL", "claude-opus-5")
EARNINGS_LLM_MAX_TOKENS = int(os.getenv("EARNINGS_LLM_MAX_TOKENS", "2000"))

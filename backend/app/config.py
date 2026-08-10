import os
import sys
from pathlib import Path

# Package layout: this file is backend/app/config.py
APP_DIR = Path(__file__).resolve().parent          # backend/app
BASE_DIR = APP_DIR.parent                           # backend/
REPO_DIR = BASE_DIR.parent                          # repo root

# Bundled, read-only resources live inside the package.
TEMPLATE_DIR = APP_DIR / "templates"


# ---------------------------------------------------------------------------
# Per-user data directory
# ---------------------------------------------------------------------------
# The desktop app writes its database, uploaded documents, exports, and
# settings to a per-user location so it works no matter where the .app lives.
# Override with FINANCE_DATA_DIR (e.g. for tests or portable installs).
def _default_data_dir() -> Path:
    env = os.getenv("FINANCE_DATA_DIR")
    if env:
        return Path(env)
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "FinanceCPAAgent"
    if os.name == "nt":
        return Path(os.getenv("APPDATA", str(home))) / "FinanceCPAAgent"
    return Path(os.getenv("XDG_DATA_HOME", str(home / ".local" / "share"))) / "FinanceCPAAgent"


DATA_DIR = _default_data_dir()
UPLOAD_DIR = DATA_DIR / "uploads"
EXPORT_DIR = DATA_DIR / "exports"
SETTINGS_PATH = DATA_DIR / "settings.json"
DB_PATH = DATA_DIR / "finance.db"

for _d in (DATA_DIR, UPLOAD_DIR, EXPORT_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def frontend_dist_dir() -> Path:
    """Locate the built React frontend (served by FastAPI in the desktop app)."""
    env = os.getenv("FRONTEND_DIST")
    if env and Path(env).exists():
        return Path(env)
    # PyInstaller bundle: frontend is copied in as 'frontend_dist'.
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        cand = base / "frontend_dist"
        if cand.exists():
            return cand
    # Running from source: repo/frontend/dist
    return REPO_DIR / "frontend" / "dist"


# TODO: Replace with your QuickBooks P&L template path once uploaded.
# Place your template file in backend/app/templates/quickbooks_pl_template.json
QUICKBOOKS_PL_TEMPLATE_PATH = TEMPLATE_DIR / "quickbooks_pl_template.json"

# ---------------------------------------------------------------------------
# CPA agent / AI settings (env-var fallbacks; the app's Settings page takes
# precedence — see services/settings_store.py)
# ---------------------------------------------------------------------------
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5")
COMPANY_NAME = os.getenv("COMPANY_NAME", "")
COMPANY_CONTEXT = os.getenv("COMPANY_CONTEXT", "")

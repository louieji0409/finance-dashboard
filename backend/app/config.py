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

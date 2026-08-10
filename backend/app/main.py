from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import frontend_dist_dir
from app.database import engine, Base
from app.routers import (
    accounts,
    uploads,
    transactions,
    mapping_rules,
    reports,
    documents,
    invoices,
    settings,
)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Dashboard – CPA Agent",
    version="0.2.0",
    description=(
        "AI-powered finance system: upload statements, invoices, and contracts; "
        "the CPA agent extracts, classifies, and generates monthly financial "
        "statements (P&L and Balance Sheet)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts.router, prefix="/api/accounts", tags=["accounts"])
app.include_router(uploads.router, prefix="/api/uploads", tags=["uploads"])
app.include_router(transactions.router, prefix="/api/transactions", tags=["transactions"])
app.include_router(mapping_rules.router, prefix="/api/rules", tags=["mapping-rules"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(documents.router, prefix="/api/documents", tags=["documents"])
app.include_router(invoices.router, prefix="/api/invoices", tags=["invoices"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Serve the built React frontend (desktop app runs the whole thing from here).
# In dev you can instead run the Vite dev server, which proxies /api to :8000.
# ---------------------------------------------------------------------------
_DIST = frontend_dist_dir()
if _DIST.exists():
    _assets = _DIST / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        # API paths are handled by the routers above; anything else is the SPA.
        if full_path.startswith("api/"):
            raise StarletteHTTPException(status_code=404)
        candidate = _DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_DIST / "index.html"))

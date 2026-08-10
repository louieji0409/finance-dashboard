from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import (
    accounts,
    uploads,
    transactions,
    mapping_rules,
    reports,
    documents,
    invoices,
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


@app.get("/api/health")
def health():
    return {"status": "ok"}

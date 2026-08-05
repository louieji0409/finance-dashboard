from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import (
    accounts,
    uploads,
    transactions,
    mapping_rules,
    reports,
    earnings,
)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Dashboard – P&L Reporting System",
    version="0.1.0",
    description="QuickBooks-style internal finance system for monthly P&L reports",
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
app.include_router(earnings.router, prefix="/api/earnings", tags=["earnings"])


@app.get("/api/health")
def health():
    return {"status": "ok"}

# Finance Dashboard · CPA Agent

An AI-powered bookkeeping system. Hand it your source documents — bank and
credit-card statements, invoices — and the built-in **CPA agent** reads them,
extracts the data, classifies transactions into your chart of accounts, and
generates monthly financial statements (Profit & Loss and Balance Sheet).

## How it works

```
PDF / image  ──▶  AI extraction  ──▶  transactions / invoices  ──▶  AI classification  ──▶  P&L + Balance Sheet
(statement,       (Claude reads      (stored in the ledger)        (accounts assigned      (view / export as a
 invoice)          the document)                                    with confidence)         monthly report pack)
```

The AI engine is powered by the Anthropic Claude API and lives in
`backend/app/services/ai_extraction.py` (extraction) and
`classification.py` (bookkeeping judgment). Everything else — the ledger,
mapping rules, and reports — works with or without AI.

## Setup

### Backend

```bash
cd backend
pip install -r requirements.txt

# Enable the AI engine (never commit this key):
export ANTHROPIC_API_KEY=sk-ant-...

# Optional: tune the model and give the agent business context for better
# classification.
export ANTHROPIC_MODEL=claude-opus-5          # default
export COMPANY_NAME="Acme LLC"
export COMPANY_CONTEXT="A coffee roastery. Revenue is wholesale bean sales."

uvicorn app.main:app --reload
```

Then seed a starter chart of accounts (P&L + balance-sheet accounts):

```bash
curl -X POST http://localhost:8000/api/accounts/seed-defaults
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Typical monthly workflow

1. **CPA Agent** tab → upload each bank/credit-card statement (PDF) and invoice.
   The agent extracts transactions and invoice details automatically.
2. Click **Classify with AI** on a document (or **AI Classify** on the
   Transactions tab) to assign accounts. Low-confidence items are left pending
   for your review.
3. **Accounts** tab → set opening balances on your asset/liability/equity
   accounts so the Balance Sheet ties out.
4. **Reports** tab → generate the P&L and Balance Sheet, and download the
   **Monthly Report Pack** (PDF or Excel) to send to your accountant or tax
   preparer.

## Notes

- The AI engine requires an `ANTHROPIC_API_KEY`. Without one, uploads and
  classification return a clear `503` and the rest of the app keeps working
  (CSV upload, manual assignment, mapping rules, reports).
- Statements are stored single-entry, so the Balance Sheet is an approximation:
  retained earnings is derived from cumulative P&L net income, and account
  opening balances seed the rest. The report flags when it does not balance.
- Every uploaded document is kept under `backend/uploads/` for auditing, and the
  raw model extraction is stored on the `Document` record.

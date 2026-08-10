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

## Run it as a desktop app (macOS)

The app runs as a native window — no terminal needed once built. The whole
thing (Python backend + React UI) runs from a single process; you enter your
API key on the in-app **Settings** page.

**Build the clickable `.app`** (run on a Mac — packaging can't be cross-built):

```bash
cd backend
./build_macos.sh
```

This builds the frontend, installs dependencies, and produces
`backend/dist/Finance CPA Agent.app`. Double-click to open. (First launch:
right-click → **Open** to get past Gatekeeper on an unsigned app.)

On first run, go to **Settings**, paste your Anthropic API key (from
console.anthropic.com), and click **Test Connection**. The key is stored only
on your computer, under `~/Library/Application Support/FinanceCPAAgent/`, which
also holds your database, uploaded documents, and exports.

**Run the desktop window from source** (for development, needs Python + the
native webview):

```bash
cd backend
pip install -r requirements.txt -r requirements-desktop.txt
python desktop.py
```

## Run it as a web app (development)

### Backend

```bash
cd backend
pip install -r requirements.txt

# Optional: the API key can also come from the environment instead of the
# in-app Settings page (never commit this key):
export ANTHROPIC_API_KEY=sk-ant-...

uvicorn app.main:app --reload
```

Seed a starter chart of accounts (P&L + balance-sheet accounts):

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

- The AI engine needs an Anthropic API key (set it on the **Settings** page, or
  via the `ANTHROPIC_API_KEY` environment variable). Without one, uploads and
  classification return a clear `503` and the rest of the app keeps working
  (CSV upload, manual assignment, mapping rules, reports).
- All data — database, uploaded documents, exports, and the saved API key —
  lives in a per-user folder (`~/Library/Application Support/FinanceCPAAgent/`
  on macOS). The settings file is written with `0600` permissions and the raw
  key is never returned by the API. Override the location with
  `FINANCE_DATA_DIR`.
- Statements are stored single-entry, so the Balance Sheet is an approximation:
  retained earnings is derived from cumulative P&L net income, and account
  opening balances seed the rest. The report flags when it does not balance.
- Every uploaded document is kept for auditing, and the raw model extraction is
  stored on the `Document` record.

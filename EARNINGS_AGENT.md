# Earnings Agent

An agent that, each earnings season, automatically fetches, summarizes, and
analyzes the latest financial reports of the public companies you care about.

It plugs into the existing finance dashboard as a new **Earnings** tab and a new
`/api/earnings/*` API surface. Nothing in the existing P&L system is changed.

## How it works

```
ticker ──► SEC EDGAR (10-Q / 10-K, XBRL)  ──► headline metrics + YoY growth
                                              │
                                              └─► Claude (narrative)  ──► stored analysis ──► dashboard
```

1. **Data source — SEC EDGAR** (free, no API key). Given a ticker, the agent
   resolves the SEC CIK, finds the most recent `10-Q`/`10-K`, and reads the
   structured XBRL financials.
2. **Metrics** — revenue, gross profit, operating income, net income, diluted
   EPS, plus gross/operating/net margins, each with year-over-year growth. The
   agent deliberately selects the *quarter* figure (not the year-to-date
   figure) for 10-Q filings.
3. **Narrative — Claude API.** The metrics are handed to Claude, which writes a
   short neutral briefing (overview, highlights, risks). **Without an
   `ANTHROPIC_API_KEY` the agent falls back to a deterministic, rules-only
   summary**, so the feature still works with no key.
4. **Delivery** — results are stored and rendered as cards on the Earnings tab.

Only US companies that file with the SEC are supported (SEC EDGAR coverage).

## Configuration

Set these as environment variables for the backend (all optional except a
real `SEC_USER_AGENT`, which SEC requires):

| Variable | Default | Purpose |
|---|---|---|
| `SEC_USER_AGENT` | placeholder | SEC requires a descriptive UA with a contact, e.g. `"acme earnings agent (you@example.com)"` |
| `ANTHROPIC_API_KEY` | _(unset)_ | Enables Claude narratives; falls back to rules-only if unset |
| `EARNINGS_LLM_MODEL` | `claude-opus-5` | Claude model id |
| `EARNINGS_LLM_MAX_TOKENS` | `2000` | Max output tokens for the narrative |
| `SEC_TIMEOUT_SECONDS` | `30` | HTTP timeout for SEC requests |
| `DATABASE_URL` | `sqlite:///./finance.db` | Shared with the rest of the app |

Install the new backend deps: `pip install -r backend/requirements.txt`
(adds `httpx` and `anthropic`).

## API

| Method & path | Description |
|---|---|
| `GET /api/earnings/watchlist` | List tracked companies |
| `POST /api/earnings/watchlist` `{ "ticker": "AAPL" }` | Add a company (validates the ticker against SEC) |
| `DELETE /api/earnings/watchlist/{ticker}` | Remove a company |
| `POST /api/earnings/analyze/{ticker}` | Analyse one company's latest filing |
| `POST /api/earnings/analyze-all` | Analyse the whole watchlist (the season job) |
| `GET /api/earnings/analyses` | Latest analysis per company |
| `GET /api/earnings/analyses/{ticker}` | All analyses for one company (history) |

## Automating it each earnings season

The whole watchlist can be refreshed with one command, which is the piece you
schedule:

```bash
cd backend
python -m scripts.run_earnings_season
```

Example cron entry (weekday mornings — filings post throughout the season, so a
daily cadence catches each company as it reports):

```
0 6 * * 1-5  cd /path/to/backend && /path/to/venv/bin/python -m scripts.run_earnings_season >> earnings.log 2>&1
```

Re-analysing an already-seen filing period overwrites that stored analysis;
a new filing period creates a new row, so history accumulates over time.

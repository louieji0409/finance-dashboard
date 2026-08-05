import { useEffect, useState } from 'react'
import {
  getWatchlist,
  addToWatchlist,
  removeFromWatchlist,
  getAnalyses,
  analyzeTicker,
  analyzeAll,
} from '../services/api'

const fmtUsd = (v) => {
  if (v === null || v === undefined) return 'n/a'
  const a = Math.abs(v)
  const sign = v < 0 ? '-' : ''
  if (a >= 1e9) return `${sign}$${(a / 1e9).toFixed(2)}B`
  if (a >= 1e6) return `${sign}$${(a / 1e6).toFixed(2)}M`
  return `${sign}$${a.toLocaleString()}`
}
const fmtPct = (v) => (v === null || v === undefined ? 'n/a' : `${(v * 100 >= 0 ? '+' : '')}${(v * 100).toFixed(1)}%`)
const fmtEps = (v) => (v === null || v === undefined ? 'n/a' : `$${v.toFixed(2)}`)
const growthColor = (v) => (v === null || v === undefined ? '#636e72' : v >= 0 ? '#00b894' : '#d63031')

function MetricCell({ label, value, growth }) {
  return (
    <div style={{ padding: '10px 14px', background: '#f8f9fa', borderRadius: 6 }}>
      <div style={{ fontSize: 12, color: '#636e72', fontWeight: 600 }}>{label}</div>
      <div style={{ fontSize: 18, fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{value}</div>
      {growth !== undefined && (
        <div style={{ fontSize: 12, fontWeight: 600, color: growthColor(growth) }}>{fmtPct(growth)} YoY</div>
      )}
    </div>
  )
}

function AnalysisCard({ a, onRefresh, busy }) {
  const m = a.metrics || {}
  const failed = !m.revenue
  return (
    <div className="card">
      <div className="flex-between" style={{ marginBottom: 12 }}>
        <div>
          <h2 style={{ marginBottom: 2 }}>
            {a.ticker}
            {a.name ? <span style={{ fontWeight: 400, color: '#636e72' }}> — {a.name}</span> : null}
          </h2>
          <div style={{ fontSize: 13, color: '#636e72' }}>
            {a.form_type ? `${a.form_type} · ` : ''}
            {a.fiscal_period || a.period_end || ''}
            {a.llm_model ? ` · ${a.llm_model}` : ''}
          </div>
        </div>
        <button className="btn btn-secondary" onClick={() => onRefresh(a.ticker)} disabled={busy}>
          {busy ? '…' : 'Refresh'}
        </button>
      </div>

      {failed ? (
        <p style={{ color: '#d63031' }}>{a.summary}</p>
      ) : (
        <>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
              gap: 10,
              marginBottom: 16,
            }}
          >
            <MetricCell label="Revenue" value={fmtUsd(m.revenue?.current)} growth={m.revenue?.yoy_growth} />
            <MetricCell label="Net Income" value={fmtUsd(m.net_income?.current)} growth={m.net_income?.yoy_growth} />
            <MetricCell
              label="Operating Income"
              value={fmtUsd(m.operating_income?.current)}
              growth={m.operating_income?.yoy_growth}
            />
            <MetricCell label="Diluted EPS" value={fmtEps(m.eps_diluted?.current)} growth={m.eps_diluted?.yoy_growth} />
            <MetricCell label="Net Margin" value={fmtPct(m.margins?.net)} />
          </div>

          {a.summary && <p style={{ marginBottom: 12 }}>{a.summary}</p>}

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
            {a.highlights?.length > 0 && (
              <div>
                <h3 style={{ fontSize: 14, marginBottom: 6 }}>Highlights</h3>
                <ul style={{ paddingLeft: 18, fontSize: 14 }}>
                  {a.highlights.map((h, i) => (
                    <li key={i} style={{ marginBottom: 4 }}>{h}</li>
                  ))}
                </ul>
              </div>
            )}
            {a.risks?.length > 0 && (
              <div>
                <h3 style={{ fontSize: 14, marginBottom: 6 }}>Risks &amp; watch-items</h3>
                <ul style={{ paddingLeft: 18, fontSize: 14 }}>
                  {a.risks.map((r, i) => (
                    <li key={i} style={{ marginBottom: 4 }}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}

export default function EarningsPage() {
  const [watchlist, setWatchlist] = useState([])
  const [analyses, setAnalyses] = useState([])
  const [ticker, setTicker] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')

  const load = async () => {
    try {
      const [wl, an] = await Promise.all([getWatchlist(), getAnalyses()])
      setWatchlist(wl)
      setAnalyses(an)
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    if (!ticker.trim()) return
    setError('')
    setBusy('add')
    try {
      await addToWatchlist(ticker.trim().toUpperCase())
      setTicker('')
      await load()
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  const handleRemove = async (t) => {
    setBusy(`rm-${t}`)
    try {
      await removeFromWatchlist(t)
      await load()
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  const handleAnalyzeOne = async (t) => {
    setError('')
    setBusy(`an-${t}`)
    try {
      await analyzeTicker(t)
      await load()
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  const handleAnalyzeAll = async () => {
    setError('')
    setBusy('all')
    try {
      const results = await analyzeAll()
      setAnalyses(results)
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  return (
    <>
      <div className="card">
        <div className="flex-between" style={{ marginBottom: 12 }}>
          <h2 style={{ marginBottom: 0 }}>Earnings Agent</h2>
          <button className="btn btn-primary" onClick={handleAnalyzeAll} disabled={busy === 'all' || watchlist.length === 0}>
            {busy === 'all' ? 'Analysing…' : 'Analyse all'}
          </button>
        </div>
        <p style={{ fontSize: 14, color: '#636e72', marginBottom: 16 }}>
          Track public companies by ticker. The agent pulls each company's latest 10-Q/10-K from SEC EDGAR,
          computes headline metrics with year-over-year growth, and writes a briefing.
        </p>

        <form onSubmit={handleAdd} className="flex" style={{ marginBottom: 16 }}>
          <input
            type="text"
            placeholder="Add ticker, e.g. AAPL"
            value={ticker}
            onChange={(e) => setTicker(e.target.value)}
            style={{ textTransform: 'uppercase', width: 200 }}
          />
          <button className="btn btn-primary" type="submit" disabled={busy === 'add'}>
            {busy === 'add' ? 'Adding…' : 'Add'}
          </button>
        </form>

        {error && <p style={{ color: '#d63031' }}>{error}</p>}

        {watchlist.length === 0 ? (
          <p style={{ fontSize: 14, color: '#636e72' }}>Your watchlist is empty. Add a ticker to get started.</p>
        ) : (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {watchlist.map((c) => (
              <span key={c.ticker} className="badge badge-mapped" style={{ display: 'inline-flex', alignItems: 'center', gap: 8, padding: '6px 10px' }}>
                <strong>{c.ticker}</strong>
                <button
                  className="btn"
                  style={{ padding: '2px 8px', fontSize: 12, background: '#fff' }}
                  onClick={() => handleAnalyzeOne(c.ticker)}
                  disabled={busy === `an-${c.ticker}`}
                >
                  {busy === `an-${c.ticker}` ? '…' : 'Analyse'}
                </button>
                <button
                  className="btn btn-danger"
                  style={{ padding: '2px 8px', fontSize: 12 }}
                  onClick={() => handleRemove(c.ticker)}
                  disabled={busy === `rm-${c.ticker}`}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}
      </div>

      {analyses.length === 0 ? (
        <div className="card">
          <p style={{ fontSize: 14, color: '#636e72' }}>
            No analyses yet. Add companies above, then click <strong>Analyse all</strong> (or Analyse on a single ticker).
          </p>
        </div>
      ) : (
        analyses.map((a) => (
          <AnalysisCard
            key={a.ticker}
            a={a}
            busy={busy === `an-${a.ticker}` || busy === 'all'}
            onRefresh={handleAnalyzeOne}
          />
        ))
      )}
    </>
  )
}

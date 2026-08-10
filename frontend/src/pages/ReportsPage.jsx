import { useState } from 'react'
import {
  getPLReport,
  getBalanceSheet,
  exportPLExcel,
  exportPLPdf,
  exportPackagePdf,
  exportPackageExcel,
} from '../services/api'

const fmt = (n) => {
  const sign = n < 0 ? '-' : ''
  return `${sign}$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export default function ReportsPage() {
  const [type, setType] = useState('pl') // 'pl' | 'bs'
  const [year, setYear] = useState(new Date().getFullYear())
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [pl, setPL] = useState(null)
  const [bs, setBS] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleGenerate = async () => {
    setLoading(true); setError('')
    try {
      if (type === 'pl') setPL(await getPLReport(year, month))
      else setBS(await getBalanceSheet(year, month))
    } catch (err) {
      setError(err.message)
    }
    setLoading(false)
  }

  const report = type === 'pl' ? pl : bs

  return (
    <>
      <div className="card">
        <h2>Financial Statements</h2>
        <div className="flex mb-2">
          <div className="form-group">
            <label>Statement</label>
            <select value={type} onChange={(e) => setType(e.target.value)}>
              <option value="pl">Profit &amp; Loss</option>
              <option value="bs">Balance Sheet</option>
            </select>
          </div>
          <div className="form-group">
            <label>Year</label>
            <input type="number" value={year} onChange={(e) => setYear(+e.target.value)} style={{ width: 90 }} />
          </div>
          <div className="form-group">
            <label>Month</label>
            <select value={month} onChange={(e) => setMonth(+e.target.value)}>
              {Array.from({ length: 12 }, (_, i) => (
                <option key={i + 1} value={i + 1}>
                  {new Date(2000, i).toLocaleString('default', { month: 'long' })}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ alignSelf: 'flex-end' }}>
            <button className="btn btn-primary" onClick={handleGenerate} disabled={loading}>
              {loading ? 'Generating…' : 'Generate'}
            </button>
          </div>
        </div>
        <div className="flex">
          {type === 'pl' && pl && (
            <>
              <a className="btn btn-secondary" href={exportPLExcel(year, month)}>P&amp;L Excel</a>
              <a className="btn btn-secondary" href={exportPLPdf(year, month)}>P&amp;L PDF</a>
            </>
          )}
          <a className="btn btn-secondary" href={exportPackagePdf(year, month)}>Monthly Report Pack (PDF)</a>
          <a className="btn btn-secondary" href={exportPackageExcel(year, month)}>Monthly Report Pack (Excel)</a>
        </div>
        {error && <p style={{ color: '#d63031', marginTop: 8 }}>{error}</p>}
      </div>

      {type === 'pl' && pl && <PLView report={pl} />}
      {type === 'bs' && bs && <BSView report={bs} />}
    </>
  )
}

function PLView({ report }) {
  return (
    <div className="card pl-report">
      <h2>{report.title}</h2>
      <table className="mt-2">
        <thead>
          <tr><th>Account</th><th>Description</th><th className="amount">Amount</th></tr>
        </thead>
        <tbody>
          {report.sections.map((section) => (
            <SectionRows key={section.section_name} section={section} />
          ))}
          <tr className="pl-net-income">
            <td></td>
            <td>NET INCOME</td>
            <td className="amount" style={{ color: report.net_income >= 0 ? '#00b894' : '#d63031' }}>
              {fmt(report.net_income)}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  )
}

function BSView({ report }) {
  return (
    <div className="card pl-report">
      <h2>{report.title}</h2>
      {!report.balanced && (
        <p style={{ color: '#d63031' }}>
          Note: assets do not equal liabilities + equity. Seed opening balances on your
          asset / liability / equity accounts for an accurate statement.
        </p>
      )}
      <table className="mt-2">
        <thead>
          <tr><th>Account</th><th>Description</th><th className="amount">Amount</th></tr>
        </thead>
        <tbody>
          <SectionRows section={report.assets} />
          <SectionRows section={report.liabilities} />
          <SectionRows section={report.equity} />
          <tr className="pl-net-income">
            <td></td>
            <td>TOTAL LIABILITIES &amp; EQUITY</td>
            <td className="amount">{fmt(report.total_liabilities_and_equity)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  )
}

function SectionRows({ section }) {
  return (
    <>
      <tr className="pl-section-header"><td colSpan={3}>{section.section_name}</td></tr>
      {section.line_items.map((item) => (
        <tr key={item.account_code}>
          <td style={{ paddingLeft: 24 }}>{item.account_code}</td>
          <td>{item.account_name}</td>
          <td className="amount">{fmt(item.amount)}</td>
        </tr>
      ))}
      <tr className="pl-total">
        <td></td>
        <td>Total {section.section_name}</td>
        <td className="amount">{fmt(section.total)}</td>
      </tr>
    </>
  )
}

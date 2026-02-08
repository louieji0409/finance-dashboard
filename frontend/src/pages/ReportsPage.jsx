import { useState } from 'react'
import { getPLReport, exportPLExcel, exportPLPdf } from '../services/api'

export default function ReportsPage() {
  const [year, setYear] = useState(new Date().getFullYear())
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleGenerate = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getPLReport(year, month)
      setReport(data)
    } catch (err) {
      setError(err.message)
    }
    setLoading(false)
  }

  const fmt = (n) => {
    const sign = n < 0 ? '-' : ''
    return `${sign}$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
  }

  return (
    <>
      <div className="card">
        <h2>P&amp;L Report</h2>
        <div className="flex mb-2">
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
              {loading ? 'Generating...' : 'Generate Report'}
            </button>
          </div>
          {report && (
            <div className="form-group" style={{ alignSelf: 'flex-end' }}>
              <a className="btn btn-secondary" href={exportPLExcel(year, month)} style={{ marginRight: 8 }}>
                Export Excel
              </a>
              <a className="btn btn-secondary" href={exportPLPdf(year, month)}>
                Export PDF
              </a>
            </div>
          )}
        </div>
        {error && <p style={{ color: '#d63031' }}>{error}</p>}
      </div>

      {report && (
        <div className="card pl-report">
          <h2>{report.title}</h2>
          <table className="mt-2">
            <thead>
              <tr>
                <th>Account</th>
                <th>Description</th>
                <th className="amount">Amount</th>
              </tr>
            </thead>
            <tbody>
              {report.sections.map((section) => (
                <>
                  <tr key={section.section_name} className="pl-section-header">
                    <td colSpan={3}>{section.section_name}</td>
                  </tr>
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
      )}
    </>
  )
}

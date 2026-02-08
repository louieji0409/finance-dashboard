import { useState } from 'react'
import { getExpenseReport, exportExcelUrl, exportPdfUrl } from '../services/api'

const fmt = (n) => `$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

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
      const data = await getExpenseReport(year, month)
      setReport(data)
    } catch (err) {
      setError(err.message)
    }
    setLoading(false)
  }

  return (
    <>
      <div className="card">
        <h2>Monthly Expense Report</h2>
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
              <a className="btn btn-secondary" href={exportExcelUrl(year, month)} style={{ marginRight: 8 }}>
                Export Excel
              </a>
              <a className="btn btn-secondary" href={exportPdfUrl(year, month)}>
                Export PDF
              </a>
            </div>
          )}
        </div>
        {error && <p className="error-msg">{error}</p>}
      </div>

      {report && (
        <>
          <div className="summary-cards">
            <div className="summary-card">
              <div className="summary-label">Total Spent</div>
              <div className="summary-value spent">{fmt(report.total_spend)}</div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Total Income</div>
              <div className="summary-value income">{fmt(report.total_income)}</div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Transactions</div>
              <div className="summary-value">{report.transaction_count}</div>
            </div>
          </div>

          <div className="card">
            <h2>Spending by Category</h2>
            <table className="mt-2">
              <thead>
                <tr>
                  <th>Category</th>
                  <th className="amount">Amount</th>
                  <th className="amount">%</th>
                  <th>Count</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {report.categories.map((cat) => (
                  <tr key={cat.category}>
                    <td><span className="category-badge">{cat.category}</span></td>
                    <td className="amount">{fmt(cat.total)}</td>
                    <td className="amount">{cat.percentage}%</td>
                    <td>{cat.count}</td>
                    <td>
                      <div className="bar-container">
                        <div className="bar-fill" style={{ width: `${cat.percentage}%` }}></div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h2>Top Transactions</h2>
            <table className="mt-2">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Description</th>
                  <th>Category</th>
                  <th className="amount">Amount</th>
                </tr>
              </thead>
              <tbody>
                {report.top_transactions.map((t, i) => (
                  <tr key={i}>
                    <td>{t.date}</td>
                    <td>{t.description}</td>
                    <td><span className="category-badge">{t.category || 'Other'}</span></td>
                    <td className="amount" style={{ color: t.amount >= 0 ? '#00b894' : '#d63031' }}>
                      {t.amount >= 0 ? '+' : '-'}{fmt(t.amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  )
}

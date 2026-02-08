import { useState, useEffect } from 'react'
import { getExpenseReport } from '../services/api'

const fmt = (n) => `$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export default function DashboardPage() {
  const [year] = useState(new Date().getFullYear())
  const [month] = useState(new Date().getMonth() + 1)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    getExpenseReport(year, month)
      .then(setReport)
      .catch(() => setReport(null))
      .finally(() => setLoading(false))
  }, [year, month])

  const monthName = new Date(2000, month - 1).toLocaleString('default', { month: 'long' })

  if (loading) {
    return <div className="card"><p style={{ color: '#636e72' }}>Loading...</p></div>
  }

  if (!report || report.transaction_count === 0) {
    return (
      <div className="card">
        <h2>Welcome to your Expense Dashboard</h2>
        <p style={{ color: '#636e72', marginTop: 12 }}>
          No transactions found for {monthName} {year}.
        </p>
        <p style={{ color: '#636e72', marginTop: 8 }}>
          Go to <a href="/upload">Upload</a> to import your bank statement and get started.
        </p>
      </div>
    )
  }

  const topCategory = report.categories.length > 0 ? report.categories[0] : null

  return (
    <>
      <div className="summary-cards">
        <div className="summary-card">
          <div className="summary-label">Total Spent</div>
          <div className="summary-value spent">{fmt(report.total_spend)}</div>
          <div className="summary-sub">{monthName} {year}</div>
        </div>
        <div className="summary-card">
          <div className="summary-label">Total Income</div>
          <div className="summary-value income">{fmt(report.total_income)}</div>
          <div className="summary-sub">{report.transaction_count} transactions</div>
        </div>
        <div className="summary-card">
          <div className="summary-label">Top Category</div>
          <div className="summary-value">{topCategory ? topCategory.category : '--'}</div>
          <div className="summary-sub">{topCategory ? `${fmt(topCategory.total)} (${topCategory.percentage}%)` : ''}</div>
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
            {report.categories.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: 'center', color: '#636e72' }}>No expenses</td></tr>
            )}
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
  )
}

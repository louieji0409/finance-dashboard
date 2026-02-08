import { useState, useEffect } from 'react'
import { getTransactions, updateTransaction, getCategories } from '../services/api'

const fmt = (n) => `$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export default function TransactionsPage() {
  const [txns, setTxns] = useState([])
  const [categories, setCategories] = useState([])
  const [filter, setFilter] = useState({ category: '', year: '', month: '' })

  const load = () => {
    const params = Object.entries(filter)
      .filter(([, v]) => v)
      .map(([k, v]) => `${k}=${v}`)
      .join('&')
    getTransactions(params).then(setTxns).catch(() => {})
  }

  useEffect(() => { getCategories().then(setCategories).catch(() => {}) }, [])
  useEffect(() => { load() }, [filter])

  const handleCategoryChange = async (id, category) => {
    await updateTransaction(id, { category })
    load()
  }

  return (
    <div className="card">
      <h2>Transactions</h2>
      <div className="flex mt-2 mb-2">
        <div>
          <label>Category</label>
          <select value={filter.category} onChange={(e) => setFilter({ ...filter, category: e.target.value })}>
            <option value="">All</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div>
          <label>Year</label>
          <input type="number" value={filter.year} onChange={(e) => setFilter({ ...filter, year: e.target.value })} style={{ width: 80 }} placeholder="All" />
        </div>
        <div>
          <label>Month</label>
          <input type="number" min="1" max="12" value={filter.month} onChange={(e) => setFilter({ ...filter, month: e.target.value })} style={{ width: 60 }} placeholder="All" />
        </div>
      </div>

      <table>
        <thead>
          <tr>
            <th>Date</th>
            <th>Description</th>
            <th className="amount">Amount</th>
            <th>Category</th>
          </tr>
        </thead>
        <tbody>
          {txns.map((t) => (
            <tr key={t.id}>
              <td>{t.date}</td>
              <td>{t.description}</td>
              <td className="amount" style={{ color: t.amount >= 0 ? '#00b894' : '#d63031' }}>
                {t.amount >= 0 ? '+' : '-'}{fmt(t.amount)}
              </td>
              <td>
                <select
                  value={t.category || ''}
                  onChange={(e) => handleCategoryChange(t.id, e.target.value)}
                  className="category-select"
                >
                  <option value="">-- none --</option>
                  {categories.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </td>
            </tr>
          ))}
          {txns.length === 0 && (
            <tr><td colSpan={4} style={{ textAlign: 'center', color: '#636e72' }}>No transactions found</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}

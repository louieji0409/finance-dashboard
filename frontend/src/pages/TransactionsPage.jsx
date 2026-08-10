import { useState, useEffect } from 'react'
import { getTransactions, updateTransaction, applyRules, aiClassify, getAccounts } from '../services/api'

const STATUS_BADGES = {
  pending: 'badge-pending',
  mapped: 'badge-mapped',
  manually_overridden: 'badge-override',
  excluded: 'badge-excluded',
}

export default function TransactionsPage() {
  const [txns, setTxns] = useState([])
  const [accounts, setAccounts] = useState([])
  const [filter, setFilter] = useState({ status: '', year: '', month: '' })

  const load = () => {
    const params = Object.entries(filter)
      .filter(([, v]) => v)
      .map(([k, v]) => `${k}=${v}`)
      .join('&')
    getTransactions(params).then(setTxns).catch(() => {})
  }

  useEffect(() => { getAccounts('active_only=true').then(setAccounts).catch(() => {}) }, [])
  useEffect(() => { load() }, [filter])

  const handleAssign = async (id, accountId) => {
    await updateTransaction(id, { account_id: accountId ? +accountId : null })
    load()
  }

  const handleApplyRules = async () => {
    const result = await applyRules()
    alert(`Mapped ${result.mapped} transactions`)
    load()
  }

  const [classifying, setClassifying] = useState(false)
  const handleAIClassify = async () => {
    setClassifying(true)
    try {
      const result = await aiClassify()
      alert(`AI classified ${result.classified} transactions (${result.unclassified} left for review)`)
      load()
    } catch (err) {
      let msg = err.message
      try { msg = JSON.parse(msg.replace(/^\d+:\s*/, '')).detail || msg } catch { /* keep */ }
      alert(msg)
    }
    setClassifying(false)
  }

  return (
    <>
      <div className="card">
        <div className="flex-between">
          <h2>Transactions</h2>
          <div className="flex">
            <button className="btn btn-secondary" onClick={handleApplyRules}>Apply Mapping Rules</button>
            <button className="btn btn-primary" onClick={handleAIClassify} disabled={classifying}>
              {classifying ? 'Classifying…' : 'AI Classify (CPA Agent)'}
            </button>
          </div>
        </div>
        <div className="flex mt-2 mb-2">
          <div>
            <label>Status</label>
            <select value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })}>
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="mapped">Mapped</option>
              <option value="manually_overridden">Overridden</option>
              <option value="excluded">Excluded</option>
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
              <th>Status</th>
              <th>Account</th>
            </tr>
          </thead>
          <tbody>
            {txns.map((t) => (
              <tr key={t.id}>
                <td>{t.date}</td>
                <td>{t.description}</td>
                <td className="amount" style={{ color: t.amount >= 0 ? '#00b894' : '#d63031' }}>
                  ${Math.abs(t.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                </td>
                <td><span className={`badge ${STATUS_BADGES[t.status]}`}>{t.status}</span></td>
                <td>
                  <select
                    value={t.account_id || ''}
                    onChange={(e) => handleAssign(t.id, e.target.value)}
                    style={{ fontSize: 12, padding: '4px 6px' }}
                  >
                    <option value="">-- assign --</option>
                    {accounts.map((a) => (
                      <option key={a.id} value={a.id}>{a.code} - {a.name}</option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
            {txns.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: 'center', color: '#636e72' }}>No transactions</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  )
}

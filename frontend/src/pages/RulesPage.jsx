import { useState, useEffect } from 'react'
import { getRules, createRule, deleteRule, getAccounts } from '../services/api'

export default function RulesPage() {
  const [rules, setRules] = useState([])
  const [accounts, setAccounts] = useState([])
  const [form, setForm] = useState({ pattern: '', match_type: 'contains', account_id: '', priority: 0 })

  const load = () => getRules().then(setRules).catch(() => {})
  useEffect(() => {
    load()
    getAccounts('active_only=true').then(setAccounts).catch(() => {})
  }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    await createRule({ ...form, account_id: +form.account_id })
    setForm({ pattern: '', match_type: 'contains', account_id: '', priority: 0 })
    load()
  }

  const handleDelete = async (id) => {
    await deleteRule(id)
    load()
  }

  const acctName = (id) => {
    const a = accounts.find((a) => a.id === id)
    return a ? `${a.code} - ${a.name}` : id
  }

  return (
    <>
      <div className="card">
        <h2>Mapping Rules</h2>
        <p style={{ fontSize: 13, color: '#636e72', marginBottom: 16 }}>
          Rules auto-assign transactions to accounts based on description matching.
          Higher priority rules are evaluated first.
        </p>
        <table>
          <thead>
            <tr>
              <th>Pattern</th>
              <th>Match Type</th>
              <th>Account</th>
              <th>Priority</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.id}>
                <td><code>{r.pattern}</code></td>
                <td>{r.match_type}</td>
                <td>{acctName(r.account_id)}</td>
                <td>{r.priority}</td>
                <td><button className="btn btn-danger" onClick={() => handleDelete(r.id)}>Delete</button></td>
              </tr>
            ))}
            {rules.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: 'center', color: '#636e72' }}>No rules yet</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2>Add Rule</h2>
        <form onSubmit={handleCreate}>
          <div className="flex">
            <div className="form-group">
              <label>Pattern</label>
              <input value={form.pattern} onChange={(e) => setForm({ ...form, pattern: e.target.value })} placeholder="e.g. Payroll" required style={{ width: 200 }} />
            </div>
            <div className="form-group">
              <label>Match Type</label>
              <select value={form.match_type} onChange={(e) => setForm({ ...form, match_type: e.target.value })}>
                <option value="contains">Contains</option>
                <option value="exact">Exact</option>
                <option value="regex">Regex</option>
              </select>
            </div>
            <div className="form-group">
              <label>Account</label>
              <select value={form.account_id} onChange={(e) => setForm({ ...form, account_id: e.target.value })} required>
                <option value="">-- select --</option>
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>{a.code} - {a.name}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Priority</label>
              <input type="number" value={form.priority} onChange={(e) => setForm({ ...form, priority: +e.target.value })} style={{ width: 60 }} />
            </div>
            <div className="form-group" style={{ alignSelf: 'flex-end' }}>
              <button className="btn btn-primary">Add Rule</button>
            </div>
          </div>
        </form>
      </div>
    </>
  )
}

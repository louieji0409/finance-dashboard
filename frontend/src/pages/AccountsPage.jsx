import { useState, useEffect } from 'react'
import { getAccounts, createAccount, seedAccounts } from '../services/api'

export default function AccountsPage() {
  const [accounts, setAccounts] = useState([])
  const [form, setForm] = useState({ code: '', name: '', account_type: 'expense' })
  const [error, setError] = useState('')

  const load = () => getAccounts('active_only=false').then(setAccounts).catch(() => {})
  useEffect(() => { load() }, [])

  const handleSeed = async () => {
    const res = await seedAccounts()
    alert(`Created ${res.created} default accounts`)
    load()
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await createAccount(form)
      setForm({ code: '', name: '', account_type: 'expense' })
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <div className="card">
        <div className="flex-between">
          <h2>Chart of Accounts</h2>
          <button className="btn btn-secondary" onClick={handleSeed}>Seed Defaults</button>
        </div>
        <table className="mt-2">
          <thead>
            <tr>
              <th>Code</th>
              <th>Name</th>
              <th>Type</th>
              <th>Active</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((a) => (
              <tr key={a.id} style={{ opacity: a.is_active ? 1 : 0.5 }}>
                <td>{a.code}</td>
                <td>{a.name}</td>
                <td>{a.account_type}</td>
                <td>{a.is_active ? 'Yes' : 'No'}</td>
              </tr>
            ))}
            {accounts.length === 0 && (
              <tr><td colSpan={4} style={{ textAlign: 'center', color: '#636e72' }}>
                No accounts — click "Seed Defaults" to create starter accounts
              </td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2>Add Account</h2>
        {error && <p style={{ color: '#d63031', marginBottom: 12 }}>{error}</p>}
        <form onSubmit={handleCreate}>
          <div className="flex">
            <div className="form-group">
              <label>Code</label>
              <input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="e.g. 6050" required style={{ width: 100 }} />
            </div>
            <div className="form-group">
              <label>Name</label>
              <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Account name" required style={{ width: 250 }} />
            </div>
            <div className="form-group">
              <label>Type</label>
              <select value={form.account_type} onChange={(e) => setForm({ ...form, account_type: e.target.value })}>
                <option value="income">Income</option>
                <option value="cost_of_goods_sold">COGS</option>
                <option value="expense">Expense</option>
                <option value="other_income">Other Income</option>
                <option value="other_expense">Other Expense</option>
              </select>
            </div>
            <div className="form-group" style={{ alignSelf: 'flex-end' }}>
              <button className="btn btn-primary">Add</button>
            </div>
          </div>
        </form>
      </div>
    </>
  )
}

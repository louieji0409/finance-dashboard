import { useState, useEffect } from 'react'
import {
  uploadDocument,
  getDocuments,
  getDocument,
  deleteDocument,
  classifyDocument,
} from '../services/api'

const DOC_TYPES = [
  { value: 'bank_statement', label: 'Bank statement' },
  { value: 'credit_card_statement', label: 'Credit card statement' },
  { value: 'invoice', label: 'Invoice' },
]

const fmt = (n) => {
  if (n == null) return ''
  const sign = n < 0 ? '-' : ''
  return `${sign}$${Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export default function DocumentsPage() {
  const [file, setFile] = useState(null)
  const [docType, setDocType] = useState('bank_statement')
  const [year, setYear] = useState(new Date().getFullYear())
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [docs, setDocs] = useState([])
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = () => getDocuments().then(setDocs).catch(() => {})
  useEffect(() => { load() }, [])

  const isStatement = docType !== 'invoice'

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setBusy(true); setError(''); setNotice('')
    try {
      const doc = await uploadDocument(file, docType, isStatement ? year : null, isStatement ? month : null)
      setFile(null)
      e.target.reset()
      setSelected(doc)
      const n = (doc.transactions || []).length
      setNotice(
        doc.doc_type === 'invoice'
          ? `Extracted invoice from ${doc.counterparty || 'document'}.`
          : `Extracted ${n} transaction${n === 1 ? '' : 's'}. Run classify to assign accounts.`,
      )
      load()
    } catch (err) {
      setError(prettyError(err.message))
    }
    setBusy(false)
  }

  const view = async (id) => {
    setError('')
    try { setSelected(await getDocument(id)) } catch (err) { setError(err.message) }
  }

  const classify = async (id) => {
    setBusy(true); setError(''); setNotice('')
    try {
      const doc = await classifyDocument(id)
      setSelected(doc)
      const mapped = (doc.transactions || []).filter((t) => t.account_id).length
      setNotice(`Classified ${mapped} of ${(doc.transactions || []).length} transactions.`)
    } catch (err) {
      setError(prettyError(err.message))
    }
    setBusy(false)
  }

  const remove = async (id) => {
    if (!confirm('Delete this document and everything extracted from it?')) return
    await deleteDocument(id)
    if (selected?.id === id) setSelected(null)
    load()
  }

  return (
    <>
      <div className="card">
        <h2>CPA Agent — Upload a Document</h2>
        <p style={{ fontSize: 13, color: '#636e72', marginBottom: 16 }}>
          Upload a bank / credit-card statement or an invoice (PDF or image). The AI engine reads it,
          extracts the data, and prepares it for your books. Statements become transactions you can
          classify into accounts; invoices become payable / receivable records.
        </p>
        {error && <p style={{ color: '#d63031', marginBottom: 12 }}>{error}</p>}
        {notice && <p style={{ color: '#00b894', marginBottom: 12 }}>{notice}</p>}
        <form onSubmit={handleUpload}>
          <div className="flex">
            <div className="form-group">
              <label>Document type</label>
              <select value={docType} onChange={(e) => setDocType(e.target.value)}>
                {DOC_TYPES.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>File (PDF / image)</label>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.gif,.webp"
                onChange={(e) => setFile(e.target.files[0])}
              />
            </div>
            {isStatement && (
              <>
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
              </>
            )}
            <div className="form-group" style={{ alignSelf: 'flex-end' }}>
              <button className="btn btn-primary" disabled={busy || !file}>
                {busy ? 'Processing…' : 'Upload & Extract'}
              </button>
            </div>
          </div>
        </form>
      </div>

      <div className="card">
        <h2>Processed Documents</h2>
        <table>
          <thead>
            <tr>
              <th>File</th><th>Type</th><th>Status</th><th>Uploaded</th><th></th>
            </tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id}>
                <td>{d.filename}</td>
                <td>{d.doc_type.replace(/_/g, ' ')}</td>
                <td>
                  <span className={`badge ${d.status === 'failed' ? 'badge-pending' : 'badge-mapped'}`}>
                    {d.status}
                  </span>
                </td>
                <td>{new Date(d.upload_date).toLocaleDateString()}</td>
                <td>
                  <button className="btn btn-secondary" onClick={() => view(d.id)} style={{ marginRight: 6 }}>View</button>
                  <button className="btn btn-danger" onClick={() => remove(d.id)}>Delete</button>
                </td>
              </tr>
            ))}
            {docs.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: 'center', color: '#636e72' }}>No documents yet</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {selected && <DocumentDetail doc={selected} busy={busy} onClassify={classify} />}
    </>
  )
}

function DocumentDetail({ doc, busy, onClassify }) {
  const txns = doc.transactions || []
  return (
    <div className="card">
      <div className="flex-between">
        <h2>{doc.filename}</h2>
        {txns.length > 0 && (
          <button className="btn btn-primary" onClick={() => onClassify(doc.id)} disabled={busy}>
            {busy ? 'Classifying…' : 'Classify with AI'}
          </button>
        )}
      </div>
      {doc.error && <p style={{ color: '#d63031' }}>{doc.error}</p>}

      {doc.invoice && (
        <div style={{ marginTop: 12 }}>
          <h3>Invoice ({doc.invoice.direction})</h3>
          <p><strong>{doc.invoice.counterparty}</strong>
            {doc.invoice.invoice_number ? ` · #${doc.invoice.invoice_number}` : ''}
            {doc.invoice.due_date ? ` · due ${doc.invoice.due_date}` : ''}</p>
          <table className="mt-2">
            <thead><tr><th>Description</th><th className="amount">Qty</th><th className="amount">Amount</th></tr></thead>
            <tbody>
              {doc.invoice.line_items.map((li) => (
                <tr key={li.id}>
                  <td>{li.description}</td>
                  <td className="amount">{li.quantity ?? ''}</td>
                  <td className="amount">{fmt(li.amount)}</td>
                </tr>
              ))}
              <tr className="pl-total">
                <td></td><td className="amount">Total</td><td className="amount">{fmt(doc.invoice.total)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      )}

      {txns.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <h3>Extracted Transactions ({txns.length})</h3>
          <table className="mt-2">
            <thead>
              <tr><th>Date</th><th>Description</th><th className="amount">Amount</th><th>Account</th><th className="amount">Confidence</th></tr>
            </thead>
            <tbody>
              {txns.map((t) => (
                <tr key={t.id}>
                  <td>{t.date}</td>
                  <td>{t.description}</td>
                  <td className="amount">{fmt(t.amount)}</td>
                  <td>{t.account_id ? <span className="badge badge-mapped">assigned</span> : <span className="badge badge-pending">pending</span>}</td>
                  <td className="amount">{t.ai_confidence != null ? `${Math.round(t.ai_confidence * 100)}%` : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function prettyError(msg) {
  // The API returns JSON like {"detail":"..."} — surface just the detail.
  try {
    const parsed = JSON.parse(msg.replace(/^\d+:\s*/, ''))
    if (parsed.detail) return parsed.detail
  } catch { /* not JSON */ }
  return msg
}

import { useState, useEffect } from 'react'
import { uploadFile, getUploads, deleteBatch } from '../services/api'

export default function UploadPage() {
  const [file, setFile] = useState(null)
  const [year, setYear] = useState(new Date().getFullYear())
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [batches, setBatches] = useState([])
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const load = () => getUploads().then(setBatches).catch(() => {})
  useEffect(() => { load() }, [])

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    setError('')
    setSuccess('')
    try {
      const result = await uploadFile(file, year, month)
      setFile(null)
      setSuccess(`Uploaded ${result.row_count} transactions -- all automatically categorized.`)
      e.target.reset()
      load()
    } catch (err) {
      setError(err.message)
    }
    setUploading(false)
  }

  const handleDelete = async (id) => {
    if (!confirm('Delete this upload and all its transactions?')) return
    await deleteBatch(id)
    load()
  }

  return (
    <>
      <div className="card">
        <h2>Upload Bank Statement</h2>
        <p style={{ fontSize: 13, color: '#636e72', marginBottom: 16 }}>
          Upload your bank statement as CSV or Excel. Transactions will be automatically categorized.
          <br />
          Expected columns: <code>date</code>, <code>description</code>, <code>amount</code> (or <code>debit</code>/<code>credit</code>)
        </p>
        {error && <p className="error-msg">{error}</p>}
        {success && <p className="success-msg">{success}</p>}
        <form onSubmit={handleUpload}>
          <div className="flex">
            <div className="form-group">
              <label>File</label>
              <input type="file" accept=".csv,.xlsx,.xls" onChange={(e) => setFile(e.target.files[0])} />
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
              <button className="btn btn-primary" disabled={uploading || !file}>
                {uploading ? 'Uploading & Categorizing...' : 'Upload'}
              </button>
            </div>
          </div>
        </form>
      </div>

      <div className="card">
        <h2>Upload History</h2>
        <table>
          <thead>
            <tr>
              <th>File</th>
              <th>Period</th>
              <th>Transactions</th>
              <th>Status</th>
              <th>Uploaded</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {batches.map((b) => (
              <tr key={b.id}>
                <td>{b.filename}</td>
                <td>{b.period_year}-{String(b.period_month).padStart(2, '0')}</td>
                <td>{b.row_count}</td>
                <td><span className="badge badge-mapped">{b.status}</span></td>
                <td>{new Date(b.upload_date).toLocaleDateString()}</td>
                <td><button className="btn btn-danger" onClick={() => handleDelete(b.id)}>Delete</button></td>
              </tr>
            ))}
            {batches.length === 0 && (
              <tr><td colSpan={6} style={{ textAlign: 'center', color: '#636e72' }}>No uploads yet</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  )
}

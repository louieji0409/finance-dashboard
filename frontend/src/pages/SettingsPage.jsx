import { useState, useEffect } from 'react'
import { getSettings, updateSettings, testSettings } from '../services/api'

export default function SettingsPage() {
  const [settings, setSettings] = useState(null)
  const [apiKey, setApiKey] = useState('')      // only sent if the user types a new one
  const [model, setModel] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [companyContext, setCompanyContext] = useState('')
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [msg, setMsg] = useState(null)          // {type, text}

  const load = () =>
    getSettings().then((s) => {
      setSettings(s)
      setModel(s.model || '')
      setCompanyName(s.company_name || '')
      setCompanyContext(s.company_context || '')
    })
  useEffect(() => { load().catch((e) => setMsg({ type: 'err', text: e.message })) }, [])

  const save = async (e) => {
    e.preventDefault()
    setSaving(true); setMsg(null)
    try {
      const patch = { model, company_name: companyName, company_context: companyContext }
      if (apiKey.trim()) patch.anthropic_api_key = apiKey.trim()
      await updateSettings(patch)
      setApiKey('')
      await load()
      setMsg({ type: 'ok', text: 'Settings saved.' })
    } catch (err) {
      setMsg({ type: 'err', text: err.message })
    }
    setSaving(false)
  }

  const test = async () => {
    setTesting(true); setMsg(null)
    try {
      const r = await testSettings()
      setMsg(r.ok
        ? { type: 'ok', text: `Connection OK — model replied "${r.reply}".` }
        : { type: 'err', text: r.error || 'Connection failed.' })
    } catch (err) {
      setMsg({ type: 'err', text: err.message })
    }
    setTesting(false)
  }

  return (
    <div className="card" style={{ maxWidth: 720 }}>
      <h2>Settings</h2>
      <p style={{ fontSize: 13, color: '#636e72', marginBottom: 16 }}>
        The CPA agent uses the Anthropic Claude API. Paste your API key below — it is
        stored only on this computer and never leaves it except to call the API.
      </p>

      {settings && (
        <p style={{ marginBottom: 12 }}>
          Status:{' '}
          {settings.api_key_set
            ? <span className="badge badge-mapped">AI enabled ({settings.api_key_masked})</span>
            : <span className="badge badge-pending">No API key set</span>}
        </p>
      )}

      {msg && (
        <p style={{ color: msg.type === 'ok' ? '#00b894' : '#d63031', marginBottom: 12 }}>{msg.text}</p>
      )}

      <form onSubmit={save}>
        <div className="form-group">
          <label>Anthropic API key</label>
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={settings?.api_key_set ? 'Key saved — type a new one to replace' : 'sk-ant-…'}
            autoComplete="off"
            style={{ width: '100%' }}
          />
          <small style={{ color: '#636e72' }}>
            Get a key at console.anthropic.com. Leave blank to keep the current key.
          </small>
        </div>

        <div className="form-group">
          <label>Model</label>
          <input
            type="text"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder="claude-opus-5"
            style={{ width: 260 }}
          />
        </div>

        <div className="form-group">
          <label>Company name (optional)</label>
          <input
            type="text"
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            style={{ width: '100%' }}
          />
        </div>

        <div className="form-group">
          <label>Business context (optional — helps classification)</label>
          <textarea
            value={companyContext}
            onChange={(e) => setCompanyContext(e.target.value)}
            rows={3}
            placeholder="e.g. A coffee roastery. Revenue is wholesale bean sales; main costs are green coffee and shipping."
            style={{ width: '100%' }}
          />
        </div>

        <div className="flex">
          <button className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving…' : 'Save Settings'}
          </button>
          <button type="button" className="btn btn-secondary" onClick={test} disabled={testing}>
            {testing ? 'Testing…' : 'Test Connection'}
          </button>
        </div>
      </form>
    </div>
  )
}

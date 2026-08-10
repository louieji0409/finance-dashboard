import { Routes, Route, Link } from 'react-router-dom'
import DocumentsPage from './pages/DocumentsPage'
import UploadPage from './pages/UploadPage'
import TransactionsPage from './pages/TransactionsPage'
import AccountsPage from './pages/AccountsPage'
import RulesPage from './pages/RulesPage'
import ReportsPage from './pages/ReportsPage'
import SettingsPage from './pages/SettingsPage'

export default function App() {
  return (
    <>
      <header className="app-header">
        <div className="container flex-between">
          <h1>Finance Dashboard · CPA Agent</h1>
          <nav>
            <Link to="/">CPA Agent</Link>
            <Link to="/upload">CSV Upload</Link>
            <Link to="/transactions">Transactions</Link>
            <Link to="/accounts">Accounts</Link>
            <Link to="/rules">Rules</Link>
            <Link to="/reports">Reports</Link>
            <Link to="/settings">Settings</Link>
          </nav>
        </div>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<DocumentsPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/transactions" element={<TransactionsPage />} />
          <Route path="/accounts" element={<AccountsPage />} />
          <Route path="/rules" element={<RulesPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </main>
    </>
  )
}

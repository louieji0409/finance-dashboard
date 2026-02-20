import { Routes, Route, Link } from 'react-router-dom'
import UploadPage from './pages/UploadPage'
import TransactionsPage from './pages/TransactionsPage'
import AccountsPage from './pages/AccountsPage'
import RulesPage from './pages/RulesPage'
import ReportsPage from './pages/ReportsPage'
import StockAnalysisPage from './pages/StockAnalysisPage'

export default function App() {
  return (
    <>
      <header className="app-header">
        <div className="container flex-between">
          <h1>Finance Dashboard</h1>
          <nav>
            <Link to="/">Upload</Link>
            <Link to="/transactions">Transactions</Link>
            <Link to="/accounts">Accounts</Link>
            <Link to="/rules">Rules</Link>
            <Link to="/reports">P&amp;L Reports</Link>
            <Link to="/stocks">Stock Analysis</Link>
          </nav>
        </div>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/transactions" element={<TransactionsPage />} />
          <Route path="/accounts" element={<AccountsPage />} />
          <Route path="/rules" element={<RulesPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/stocks" element={<StockAnalysisPage />} />
        </Routes>
      </main>
    </>
  )
}

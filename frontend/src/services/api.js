const BASE = '/api';

async function request(url, options = {}) {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

// Accounts
export const getAccounts = (params = '') => request(`/accounts/?${params}`);
export const createAccount = (data) => request('/accounts/', { method: 'POST', body: JSON.stringify(data) });
export const seedAccounts = () => request('/accounts/seed-defaults', { method: 'POST' });

// Uploads
export const getUploads = () => request('/uploads/');
export async function uploadFile(file, year, month) {
  const form = new FormData();
  form.append('file', file);
  form.append('period_year', year);
  form.append('period_month', month);
  const res = await fetch(`${BASE}/uploads/`, { method: 'POST', body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
export const deleteBatch = (id) => request(`/uploads/${id}`, { method: 'DELETE' });

// Transactions
export const getTransactions = (params = '') => request(`/transactions/?${params}`);
export const updateTransaction = (id, data) =>
  request(`/transactions/${id}`, { method: 'PUT', body: JSON.stringify(data) });
export const applyRules = (batchId) =>
  request(`/transactions/apply-rules${batchId ? `?batch_id=${batchId}` : ''}`, { method: 'POST' });

// Mapping Rules
export const getRules = () => request('/rules/');
export const createRule = (data) => request('/rules/', { method: 'POST', body: JSON.stringify(data) });
export const deleteRule = (id) => request(`/rules/${id}`, { method: 'DELETE' });

// Reports
export const getPLReport = (year, month) => request(`/reports/pl?year=${year}&month=${month}`);
export const getPLComparison = (year, months) =>
  request(`/reports/pl/compare?year=${year}&months=${months}`);
export const exportPLExcel = (year, month) =>
  `${BASE}/reports/pl/export/excel?year=${year}&month=${month}`;
export const exportPLPdf = (year, month) =>
  `${BASE}/reports/pl/export/pdf?year=${year}&month=${month}`;

// Earnings agent
export const getWatchlist = () => request('/earnings/watchlist');
export const addToWatchlist = (ticker) =>
  request('/earnings/watchlist', { method: 'POST', body: JSON.stringify({ ticker }) });
export const removeFromWatchlist = (ticker) =>
  request(`/earnings/watchlist/${ticker}`, { method: 'DELETE' });
export const getAnalyses = () => request('/earnings/analyses');
export const analyzeTicker = (ticker) =>
  request(`/earnings/analyze/${ticker}`, { method: 'POST' });
export const analyzeAll = () => request('/earnings/analyze-all', { method: 'POST' });

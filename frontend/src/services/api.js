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

export const aiClassify = (batchId, minConfidence = 0.5) =>
  request(
    `/transactions/ai-classify?min_confidence=${minConfidence}${batchId ? `&batch_id=${batchId}` : ''}`,
    { method: 'POST' },
  );

// Documents (AI-processed statements & invoices)
export const getDocuments = () => request('/documents/');
export const getDocument = (id) => request(`/documents/${id}`);
export const deleteDocument = (id) => request(`/documents/${id}`, { method: 'DELETE' });
export const classifyDocument = (id, minConfidence = 0.5) =>
  request(`/documents/${id}/classify?min_confidence=${minConfidence}`, { method: 'POST' });
export async function uploadDocument(file, docType, year, month) {
  const form = new FormData();
  form.append('file', file);
  form.append('doc_type', docType);
  if (year) form.append('period_year', year);
  if (month) form.append('period_month', month);
  const res = await fetch(`${BASE}/documents/`, { method: 'POST', body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

// Invoices
export const getInvoices = (params = '') => request(`/invoices/?${params}`);
export const updateInvoice = (id, data) =>
  request(`/invoices/${id}`, { method: 'PUT', body: JSON.stringify(data) });

// Settings
export const getSettings = () => request('/settings/');
export const updateSettings = (data) => request('/settings/', { method: 'PUT', body: JSON.stringify(data) });
export const testSettings = () => request('/settings/test', { method: 'POST' });

// Reports
export const getPLReport = (year, month) => request(`/reports/pl?year=${year}&month=${month}`);
export const getPLComparison = (year, months) =>
  request(`/reports/pl/compare?year=${year}&months=${months}`);
export const getBalanceSheet = (year, month) =>
  request(`/reports/balance-sheet?year=${year}&month=${month}`);
export const exportPLExcel = (year, month) =>
  `${BASE}/reports/pl/export/excel?year=${year}&month=${month}`;
export const exportPLPdf = (year, month) =>
  `${BASE}/reports/pl/export/pdf?year=${year}&month=${month}`;
export const exportPackagePdf = (year, month) =>
  `${BASE}/reports/package/export/pdf?year=${year}&month=${month}`;
export const exportPackageExcel = (year, month) =>
  `${BASE}/reports/package/export/excel?year=${year}&month=${month}`;

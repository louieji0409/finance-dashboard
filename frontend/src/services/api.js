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
export const getCategories = () => request('/transactions/categories');

// Reports
export const getExpenseReport = (year, month) =>
  request(`/reports/expenses?year=${year}&month=${month}`);
export const exportExcelUrl = (year, month) =>
  `${BASE}/reports/expenses/export/excel?year=${year}&month=${month}`;
export const exportPdfUrl = (year, month) =>
  `${BASE}/reports/expenses/export/pdf?year=${year}&month=${month}`;

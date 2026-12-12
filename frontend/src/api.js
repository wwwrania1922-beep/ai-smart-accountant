const BASE_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const COMPANY_ID = 1;

async function request(path, options) {
  const response = await fetch(`${BASE_URL}${path}`, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

function postJson(path, body) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function getAccounts() {
  return request(`/companies/${COMPANY_ID}/accounts`);
}

export function getInvoices() {
  return request(`/companies/${COMPANY_ID}/invoices`);
}

export function getInvoiceReview(invoiceId) {
  return request(`/companies/${COMPANY_ID}/invoices/${invoiceId}/review`);
}

export function approveInvoice(invoiceId, expenseAccountId, acknowledgeProblems) {
  return postJson(`/companies/${COMPANY_ID}/invoices/${invoiceId}/approve`, {
    expense_account_id: expenseAccountId,
    acknowledge_problems: acknowledgeProblems,
  });
}

export function rejectInvoice(invoiceId, reason) {
  return postJson(`/companies/${COMPANY_ID}/invoices/${invoiceId}/reject`, {
    reason,
  });
}

export function getTrialBalance() {
  return request(`/companies/${COMPANY_ID}/reports/trial-balance`);
}

export function getExpenses() {
  return request(`/companies/${COMPANY_ID}/reports/expenses`);
}

export function getCashflow(useAi = true) {
  return request(`/companies/${COMPANY_ID}/reports/cashflow?use_ai=${useAi}`);
}

export function getAdvisor(useAi = true) {
  return request(`/companies/${COMPANY_ID}/advisor?use_ai=${useAi}`);
}

export function scanInvoice(file) {
  const formData = new FormData();
  formData.append("file", file);
  return request(`/companies/${COMPANY_ID}/invoices/scan`, {
    method: "POST",
    body: formData,
  });
}
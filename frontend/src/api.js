const BASE_URL = "http://127.0.0.1:8000";
const COMPANY_ID = 1;

async function request(path, options) {
  const response = await fetch(`${BASE_URL}${path}`, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export function getInvoices() {
  return request(`/companies/${COMPANY_ID}/invoices`);
}

export function getInvoiceReview(invoiceId) {
  return request(`/companies/${COMPANY_ID}/invoices/${invoiceId}/review`);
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

export function scanInvoice(file) {
  const formData = new FormData();
  formData.append("file", file);
  return request(`/companies/${COMPANY_ID}/invoices/scan`, {
    method: "POST",
    body: formData,
  });
}
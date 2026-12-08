import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { getInvoiceReview } from "../api";

export default function InvoiceDetails({ invoice, onClose }) {
  const [problems, setProblems] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getInvoiceReview(invoice.id)
      .then((data) => setProblems(data.problems))
      .catch((err) => setError(err.message));
  }, [invoice.id]);

  return (
    <div className="panel">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <h3 style={{ margin: 0 }}>
          {invoice.invoice_number} - {invoice.supplier_name}
        </h3>
        <button className="secondary" onClick={onClose}>
          <X size={16} />
          إغلاق
        </button>
      </div>

      <p className="muted">
        الرقم الضريبي للمورد: {invoice.supplier_tax_id || "غير مذكور"} | التاريخ:{" "}
        {invoice.issue_date}
      </p>
      <p>
        قبل الضريبة: {invoice.subtotal} | الضريبة: {invoice.tax_amount} |
        الإجمالي: <strong>{invoice.total}</strong> {invoice.currency}
      </p>

      <table>
        <thead>
          <tr>
            <th>البند</th>
            <th>الكمية</th>
            <th>سعر الوحدة</th>
            <th>الضريبة %</th>
            <th>الإجمالي</th>
          </tr>
        </thead>
        <tbody>
          {invoice.items.map((item) => (
            <tr key={item.id}>
              <td>{item.description}</td>
              <td>{item.quantity}</td>
              <td>{item.unit_price}</td>
              <td>{item.tax_rate}</td>
              <td>{item.line_total}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h4 style={{ marginTop: 20 }}>نتيجة المراجعة الآلية</h4>
      {error && <p className="muted">حدث خطأ: {error}</p>}
      {!error && problems === null && <p className="muted">جاري التحميل...</p>}
      {problems && problems.length === 0 && (
        <p style={{ color: "var(--ok)", display: "flex", gap: 8 }}>
          <CheckCircle2 size={18} />
          لا توجد مشاكل.
        </p>
      )}
      {problems && problems.length > 0 && (
        <div style={{ display: "flex", gap: 8, color: "var(--warn)" }}>
          <AlertTriangle size={18} />
          <ul style={{ margin: 0, paddingRight: 18 }}>
            {problems.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
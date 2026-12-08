import { useEffect, useState } from "react";
import { FileText } from "lucide-react";
import { getInvoices } from "../api";
import InvoiceDetails from "./InvoiceDetails";

const STATUS_LABELS = {
  pending_review: "في انتظار المراجعة",
  needs_review: "تحتاج مراجعة بشرية",
  approved: "معتمدة",
};

export default function InvoicesPage() {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    getInvoices()
      .then(setInvoices)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="muted">جاري التحميل...</p>;
  if (error) return <p className="muted">حدث خطأ: {error}</p>;

  return (
    <div>
      <h2 className="page-title">
        <FileText size={26} />
        الفواتير
      </h2>

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>رقم الفاتورة</th>
              <th>المورد</th>
              <th>التاريخ</th>
              <th>الإجمالي</th>
              <th>الحالة</th>
            </tr>
          </thead>
          <tbody>
            {invoices.map((inv) => (
              <tr
                key={inv.id}
                className={`clickable ${selected?.id === inv.id ? "selected" : ""}`}
                onClick={() => setSelected(inv)}
              >
                <td>{inv.invoice_number}</td>
                <td>{inv.supplier_name}</td>
                <td>{inv.issue_date}</td>
                <td>
                  {Number(inv.total).toLocaleString("en-US", {
                    minimumFractionDigits: 2,
                  })}{" "}
                  {inv.currency}
                </td>
                <td>
                  <span className={`badge ${inv.status}`}>
                    {STATUS_LABELS[inv.status] ?? inv.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && (
        <InvoiceDetails
          key={selected.id}
          invoice={selected}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  );
}
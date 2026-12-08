import { useState } from "react";
import { AlertTriangle, CheckCircle2, UploadCloud } from "lucide-react";
import { getInvoiceReview, scanInvoice } from "../api";

const STATUS_LABELS = {
  pending_review: "في انتظار المراجعة",
  needs_review: "تحتاج مراجعة بشرية",
  approved: "معتمدة",
};

export default function UploadPage({ onUploaded }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [problems, setProblems] = useState([]);
  const [error, setError] = useState(null);

  function pick(selected) {
    if (!selected) return;
    setFile(selected);
    setResult(null);
    setProblems([]);
    setError(null);
    setPreview(
      selected.type.startsWith("image/") ? URL.createObjectURL(selected) : null
    );
  }

  async function handleSubmit() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const invoice = await scanInvoice(file);
      const review = await getInvoiceReview(invoice.id);
      setResult(invoice);
      setProblems(review.problems);
      if (onUploaded) onUploaded();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="panel">
      <h2>
        <UploadCloud size={20} />
        رفع فاتورة
      </h2>

      <label
        className="dropzone"
        style={dragging ? { borderColor: "var(--accent)" } : undefined}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          pick(e.dataTransfer.files[0]);
        }}
      >
        <UploadCloud size={36} />
        <span>
          {file ? file.name : "اسحبي صورة الفاتورة هنا أو اضغطي للاختيار"}
        </span>
        <span className="muted" style={{ fontSize: 13 }}>
          PNG أو JPG أو PDF
        </span>
        <input
          type="file"
          accept=".png,.jpg,.jpeg,.webp,.pdf"
          onChange={(e) => pick(e.target.files[0])}
        />
      </label>

      {preview && (
        <img
          src={preview}
          alt="معاينة الفاتورة"
          style={{
            display: "block",
            maxHeight: 220,
            margin: "16px auto 0",
            borderRadius: 10,
            border: "1px solid var(--border)",
          }}
        />
      )}

      <div style={{ marginTop: 16 }}>
        <button onClick={handleSubmit} disabled={!file || loading}>
          {loading
            ? "الـ Agent بيقرا الفاتورة ويتحقق من الأرقام..."
            : "قراءة الفاتورة"}
        </button>
      </div>

      {error && (
        <p style={{ color: "var(--warn)", marginTop: 16 }}>حدث خطأ: {error}</p>
      )}

      {result && (
        <div style={{ marginTop: 24 }}>
          <h3>
            {result.invoice_number} - {result.supplier_name}
          </h3>
          <p>
            <span className={`badge ${result.status}`}>
              {STATUS_LABELS[result.status] ?? result.status}
            </span>
          </p>

          {problems.length > 0 ? (
            <div
              style={{
                display: "flex",
                gap: 8,
                color: "var(--warn)",
                margin: "12px 0",
              }}
            >
              <AlertTriangle size={18} />
              <ul style={{ margin: 0, paddingRight: 18 }}>
                {problems.map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
            </div>
          ) : (
            <p style={{ color: "var(--ok)", display: "flex", gap: 8 }}>
              <CheckCircle2 size={18} />
              الأرقام سليمة ولا توجد مشاكل.
            </p>
          )}

          <p className="muted">
            التاريخ: {result.issue_date} | قبل الضريبة: {result.subtotal} |
            الضريبة: {result.tax_amount} | الإجمالي: {result.total}{" "}
            {result.currency}
          </p>

          <table>
            <thead>
              <tr>
                <th>البند</th>
                <th>الكمية</th>
                <th>سعر الوحدة</th>
                <th>الإجمالي</th>
              </tr>
            </thead>
            <tbody>
              {result.items.map((item) => (
                <tr key={item.id}>
                  <td>{item.description}</td>
                  <td>{item.quantity}</td>
                  <td>{item.unit_price}</td>
                  <td>{item.line_total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
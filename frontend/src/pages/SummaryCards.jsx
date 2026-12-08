import { useEffect, useState } from "react";
import { AlertTriangle, FileText, Wallet } from "lucide-react";
import { getExpenses, getInvoices } from "../api";

function Card({ title, value, icon: Icon, tone }) {
  return (
    <div className="card">
      <div className={`card-icon ${tone}`}>
        <Icon size={24} />
      </div>
      <div>
        <div className="label">{title}</div>
        <div className="value">{value}</div>
      </div>
    </div>
  );
}

export default function SummaryCards({ refreshKey }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getInvoices(), getExpenses()])
      .then(([invoices, expenses]) => {
        setStats({
          total: invoices.length,
          needsReview: invoices.filter((i) => i.status === "needs_review").length,
          expenses: expenses.total,
        });
      })
      .catch((err) => setError(err.message));
  }, [refreshKey]);

  if (error) return <p className="muted">حدث خطأ: {error}</p>;
  if (!stats) return <p className="muted">جاري التحميل...</p>;

  return (
    <>
      <h2 className="page-title">لوحة التحكم</h2>
      <div className="card-row">
        <Card title="عدد الفواتير" value={stats.total} icon={FileText} tone="" />
        <Card
          title="تحتاج مراجعة بشرية"
          value={stats.needsReview}
          icon={AlertTriangle}
          tone="warn"
        />
        <Card
          title="إجمالي المصروفات (جنيه)"
          value={Number(stats.expenses).toLocaleString("en-US")}
          icon={Wallet}
          tone="ok"
        />
      </div>
    </>
  );
}
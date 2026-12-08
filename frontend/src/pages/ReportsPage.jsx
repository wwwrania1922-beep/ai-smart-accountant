import { useEffect, useState } from "react";
import { BarChart3, CheckCircle2, AlertTriangle } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getExpenses, getTrialBalance } from "../api";

const TYPE_LABELS = {
  asset: "أصول",
  liability: "التزامات",
  equity: "حقوق ملكية",
  revenue: "إيرادات",
  expense: "مصروفات",
};

const COLORS = ["#5b8cff", "#2fbf71", "#f0a93b", "#e5604d", "#9b7bff"];

const money = (n) =>
  Number(n).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

export default function ReportsPage() {
  const [trial, setTrial] = useState(null);
  const [expenses, setExpenses] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getTrialBalance(), getExpenses()])
      .then(([t, e]) => {
        setTrial(t);
        setExpenses(e);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="muted">حدث خطأ: {error}</p>;
  if (!trial || !expenses) return <p className="muted">جاري التحميل...</p>;

  const chartData = expenses.items.map((i) => ({
    name: i.name,
    amount: i.amount,
  }));

  return (
    <div>
      <h2 className="page-title">
        <BarChart3 size={26} />
        التقارير
      </h2>

      <div className="panel">
        <h2>المصروفات حسب النوع</h2>
        {chartData.length === 0 ? (
          <p className="muted">لا توجد مصروفات مسجّلة.</p>
        ) : (
          <div dir="ltr" style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#262c3b" />
                <XAxis dataKey="name" stroke="#8a92a6" />
                <YAxis stroke="#8a92a6" />
                <Tooltip
                  contentStyle={{
                    background: "#151922",
                    border: "1px solid #262c3b",
                  }}
                  formatter={(v) => [money(v), "المبلغ"]}
                />
                <Bar dataKey="amount" radius={[8, 8, 0, 0]}>
                  {chartData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
        <p>
          إجمالي المصروفات: <strong>{money(expenses.total)}</strong> جنيه
        </p>
      </div>

      <div className="panel">
        <h2>ميزان المراجعة</h2>
        <p
          style={{
            display: "flex",
            gap: 8,
            color: trial.is_balanced ? "var(--ok)" : "var(--warn)",
          }}
        >
          {trial.is_balanced ? (
            <CheckCircle2 size={18} />
          ) : (
            <AlertTriangle size={18} />
          )}
          {trial.is_balanced
            ? "الميزان متوازن (المدين = الدائن)"
            : "الميزان غير متوازن!"}
        </p>
        <table>
          <thead>
            <tr>
              <th>الكود</th>
              <th>الحساب</th>
              <th>النوع</th>
              <th>مدين</th>
              <th>دائن</th>
            </tr>
          </thead>
          <tbody>
            {trial.rows
              .filter((r) => r.debit !== 0 || r.credit !== 0)
              .map((r) => (
                <tr key={r.code}>
                  <td>{r.code}</td>
                  <td>{r.name}</td>
                  <td>{TYPE_LABELS[r.type] ?? r.type}</td>
                  <td>{money(r.debit)}</td>
                  <td>{money(r.credit)}</td>
                </tr>
              ))}
            <tr>
              <td colSpan="3">
                <strong>الإجمالي</strong>
              </td>
              <td>
                <strong>{money(trial.total_debit)}</strong>
              </td>
              <td>
                <strong>{money(trial.total_credit)}</strong>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
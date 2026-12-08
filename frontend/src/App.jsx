import { useState } from "react";
import { BarChart3, Calculator, FileText, LayoutDashboard } from "lucide-react";
import InvoicesPage from "./pages/InvoicesPage";
import ReportsPage from "./pages/ReportsPage";
import SummaryCards from "./pages/SummaryCards";
import UploadPage from "./pages/UploadPage";

const NAV = [
  { id: "dashboard", label: "لوحة التحكم", icon: LayoutDashboard },
  { id: "invoices", label: "الفواتير", icon: FileText },
  { id: "reports", label: "التقارير", icon: BarChart3 },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [refreshKey, setRefreshKey] = useState(0);
  const refresh = () => setRefreshKey((k) => k + 1);

  return (
    <div dir="rtl" className="layout">
      <aside className="sidebar">
        <div className="brand" dir="ltr">
          <Calculator size={24} />
          <span>AI Smart Accountant</span>
        </div>
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            className={`nav-btn ${page === id ? "active" : ""}`}
            onClick={() => setPage(id)}
          >
            <Icon size={18} />
            <span>{label}</span>
          </button>
        ))}
      </aside>

      <main className="content">
        {page === "dashboard" && (
          <>
            <SummaryCards refreshKey={refreshKey} />
            <UploadPage onUploaded={refresh} />
          </>
        )}
        {page === "invoices" && <InvoicesPage key={refreshKey} />}
        {page === "reports" && <ReportsPage key={refreshKey} />}
      </main>
    </div>
  );
}
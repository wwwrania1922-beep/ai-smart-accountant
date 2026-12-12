import { useState } from "react";
import {
  BarChart3,
  Bot,
  Calculator,
  FileText,
  LayoutDashboard,
  Lightbulb,
  TrendingUp,
} from "lucide-react";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import AdvisorPage from "./pages/AdvisorPage";
import AgentsPage from "./pages/AgentsPage";
import CashflowPage from "./pages/CashflowPage";
import DashboardPage from "./pages/DashboardPage";
import InvoicesPage from "./pages/InvoicesPage";
import ReportsPage from "./pages/ReportsPage";

const NAV = [
  { id: "dashboard", label: "لوحة التحكم", icon: LayoutDashboard },
  { id: "invoices", label: "الفواتير", icon: FileText },
  { id: "reports", label: "التقارير", icon: BarChart3 },
  { id: "cashflow", label: "التدفق النقدي", icon: TrendingUp },
  { id: "advisor", label: "المستشار المالي", icon: Lightbulb },
  { id: "agents", label: "الوكلاء الأذكياء", icon: Bot },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [refreshKey, setRefreshKey] = useState(0);
  const refresh = () => setRefreshKey((k) => k + 1);

  return (
    <TooltipProvider>
      <div
        dir="rtl"
        className="flex min-h-screen bg-background text-foreground"
        style={{
          fontFamily:
            '"IBM Plex Sans Arabic", "Segoe UI", Tahoma, Arial, sans-serif',
        }}
      >
        <aside className="w-64 shrink-0 border-l bg-card/60 p-4">
          <div dir="ltr" className="mb-8 flex items-center gap-3 px-2">
            <div className="flex size-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/30">
              <Calculator className="size-5" />
            </div>
            <span className="text-base font-bold">AI Smart Accountant</span>
          </div>

          <nav className="space-y-1">
            {NAV.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setPage(id)}
                className={cn(
                  "flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                  page === id
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                )}
              >
                <Icon className="size-[18px]" />
                {label}
              </button>
            ))}
          </nav>
        </aside>

        <main className="min-w-0 flex-1 p-8">
          <div className="mb-8 flex items-center justify-between">
            <span className="text-sm text-muted-foreground">
              شركة النيل للتجارة (تجريبية)
            </span>
            <Badge variant="outline">نسخة تجريبية - بيانات وهمية</Badge>
          </div>

          <div className="mx-auto max-w-6xl">
            {page === "dashboard" && (
              <DashboardPage refreshKey={refreshKey} onUploaded={refresh} />
            )}
            {page === "invoices" && <InvoicesPage key={refreshKey} />}
            {page === "reports" && <ReportsPage key={refreshKey} />}
            {page === "cashflow" && <CashflowPage key={refreshKey} />}
            {page === "advisor" && <AdvisorPage key={refreshKey} />}
            {page === "agents" && <AgentsPage />}
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
}
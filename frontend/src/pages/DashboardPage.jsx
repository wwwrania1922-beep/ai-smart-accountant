import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, FileText, Wallet } from "lucide-react";
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { getExpenses, getInvoices } from "../api";
import StatusBadge from "../components/StatusBadge";
import { money } from "../lib/format";
import UploadPage from "./UploadPage";

const statusConfig = { count: { label: "عدد الفواتير", color: "var(--chart-1)" } };
const expenseConfig = { amount: { label: "المبلغ", color: "var(--chart-2)" } };

function Kpi({ title, value, icon: Icon, tone }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4">
        <div
          className={cn(
            "flex size-12 items-center justify-center rounded-xl",
            tone
          )}
        >
          <Icon className="size-6" />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{title}</p>
          <p className="text-3xl font-bold">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage({ refreshKey, onUploaded }) {
  const [invoices, setInvoices] = useState(null);
  const [expenses, setExpenses] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getInvoices(), getExpenses()])
      .then(([i, e]) => {
        setInvoices(i);
        setExpenses(e);
      })
      .catch((err) => setError(err.message));
  }, [refreshKey]);

  if (error)
    return <p className="text-muted-foreground">حدث خطأ: {error}</p>;

  if (!invoices || !expenses)
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <div className="grid grid-cols-3 gap-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );

  const count = (s) => invoices.filter((i) => i.status === s).length;
  const statusData = [
    { name: "معتمدة", count: count("approved") },
    { name: "في انتظار المراجعة", count: count("pending_review") },
    { name: "تحتاج مراجعة", count: count("needs_review") },
  ];
  const expenseData = expenses.items.map((i) => ({
    name: i.name,
    amount: i.amount,
  }));

  return (
    <div className="space-y-6">
      <h2 className="flex items-center gap-3 text-2xl font-bold">
        <LayoutIcon />
        لوحة التحكم
      </h2>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Kpi
          title="عدد الفواتير"
          value={invoices.length}
          icon={FileText}
          tone="bg-indigo-500/15 text-indigo-400"
        />
        <Kpi
          title="معتمدة"
          value={count("approved")}
          icon={CheckCircle2}
          tone="bg-emerald-500/15 text-emerald-400"
        />
        <Kpi
          title="تحتاج مراجعة بشرية"
          value={count("needs_review")}
          icon={AlertTriangle}
          tone="bg-amber-500/15 text-amber-400"
        />
        <Kpi
          title="إجمالي المصروفات (جنيه)"
          value={Number(expenses.total).toLocaleString("en-US")}
          icon={Wallet}
          tone="bg-sky-500/15 text-sky-400"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>حالات الفواتير</CardTitle>
            <CardDescription>توزيع الفواتير حسب نتيجة المراجعة</CardDescription>
          </CardHeader>
          <CardContent>
            <div dir="ltr">
              <ChartContainer config={statusConfig} className="h-[240px] w-full">
                <BarChart data={statusData}>
                  <CartesianGrid vertical={false} />
                  <XAxis dataKey="name" tickLine={false} axisLine={false} />
                  <YAxis
                    allowDecimals={false}
                    tickLine={false}
                    axisLine={false}
                    width={30}
                  />
                  <ChartTooltip content={<ChartTooltipContent />} />
                  <Bar dataKey="count" fill="var(--color-count)" radius={8} />
                </BarChart>
              </ChartContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>المصروفات حسب الحساب</CardTitle>
            <CardDescription>من القيود المحاسبية المعتمدة</CardDescription>
          </CardHeader>
          <CardContent>
            <div dir="ltr">
              <ChartContainer config={expenseConfig} className="h-[240px] w-full">
                <BarChart data={expenseData}>
                  <CartesianGrid vertical={false} />
                  <XAxis dataKey="name" tickLine={false} axisLine={false} />
                  <YAxis tickLine={false} axisLine={false} width={50} />
                  <ChartTooltip content={<ChartTooltipContent />} />
                  <Bar dataKey="amount" fill="var(--color-amount)" radius={8} />
                </BarChart>
              </ChartContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>أحدث الفواتير</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="text-start">رقم الفاتورة</TableHead>
                <TableHead className="text-start">المورد</TableHead>
                <TableHead className="text-start">الإجمالي</TableHead>
                <TableHead className="text-start">الحالة</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {invoices.slice(0, 5).map((inv) => (
                <TableRow key={inv.id}>
                  <TableCell>{inv.invoice_number}</TableCell>
                  <TableCell>{inv.supplier_name}</TableCell>
                  <TableCell>
                    {money(inv.total)} {inv.currency}
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={inv.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <UploadPage onUploaded={onUploaded} />
    </div>
  );
}

function LayoutIcon() {
  return null;
}
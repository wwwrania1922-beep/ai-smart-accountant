import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Info,
  Loader2,
  RefreshCw,
  Sparkles,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";
import { getCashflow } from "../api";
import { money } from "../lib/format";

const LEVELS = {
  critical: {
    icon: AlertTriangle,
    cls: "border-red-500/30 bg-red-500/10 text-red-400",
  },
  warning: {
    icon: AlertTriangle,
    cls: "border-amber-500/30 bg-amber-500/10 text-amber-400",
  },
  info: {
    icon: Info,
    cls: "border-sky-500/30 bg-sky-500/10 text-sky-400",
  },
  ok: {
    icon: CheckCircle2,
    cls: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
  },
};

const CATEGORY_LABELS = {
  operating: "تشغيلية",
  investing: "استثمارية",
  financing: "تمويلية",
};

const chartConfig = {
  cash: { label: "الرصيد المتوقع", color: "var(--chart-1)" },
};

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
          <p className="text-2xl font-bold">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}

function StatementSection({ title, items, total, totalLabel }) {
  return (
    <>
      <TableRow className="bg-muted/40">
        <TableCell colSpan={2} className="font-semibold">
          {title}
        </TableCell>
      </TableRow>
      {items.map((item) => (
        <TableRow key={`${title}-${item.code}-${item.name}`}>
          <TableCell>{item.name}</TableCell>
          <TableCell className="text-start">{money(item.amount)}</TableCell>
        </TableRow>
      ))}
      <TableRow>
        <TableCell className="font-bold">{totalLabel}</TableCell>
        <TableCell className="text-start font-bold">{money(total)}</TableCell>
      </TableRow>
    </>
  );
}

function SimpleRow({ label, value, bold }) {
  return (
    <TableRow>
      <TableCell className={bold ? "font-bold" : undefined}>{label}</TableCell>
      <TableCell className={cn("text-start", bold && "font-bold")}>
        {money(value)}
      </TableCell>
    </TableRow>
  );
}

export default function CashflowPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  function load() {
    setLoading(true);
    setError(null);
    getCashflow(true)
      .then(setReport)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  if (error)
    return <p className="text-muted-foreground">حدث خطأ: {error}</p>;

  if (loading || !report)
    return (
      <div className="space-y-6">
        <p className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          الـ Agent يحلل البيانات المالية ويكتب الملخص...
        </p>
        <Skeleton className="h-40" />
        <div className="grid grid-cols-4 gap-4">
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );

  const { kpis, forecast, income_statement: inc, balance_sheet: bs } = report;
  const cf = report.cash_flow;
  const narrative = report.narrative;
  const isAi = narrative.source === "ai";

  const chartData = [
    { month: "الحالي", cash: kpis.cash_balance },
    ...forecast.projection,
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-3 text-2xl font-bold">
          <TrendingUp className="size-7" />
          التدفق النقدي والتقارير المالية
        </h2>
        <Button variant="outline" size="sm" onClick={load}>
          <RefreshCw className="size-4" />
          تحديث
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            ملخص الـ Agent
            <Badge
              variant="outline"
              className={cn(
                isAi
                  ? "border-violet-500/30 bg-violet-500/10 text-violet-400"
                  : "border-sky-500/30 bg-sky-500/10 text-sky-400"
              )}
            >
              {isAi && <Sparkles className="size-3" />}
              {isAi ? "ملخّص بالذكاء الاصطناعي (Gemini)" : "ملخّص آلي بالكود"}
            </Badge>
          </CardTitle>
          <CardDescription>
            الأرقام محسوبة بالكود، والذكاء الاصطناعي يصيغ الملخص فقط، ويُرفض
            ملخصه لو ذكر رقماً غير موجود في التقرير.
            {report.period &&
              ` الفترة: من ${report.period.from} إلى ${report.period.to}.`}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p>{narrative.summary}</p>
          {narrative.highlights.length > 0 && (
            <ul className="list-disc space-y-1 ps-5 text-muted-foreground">
              {narrative.highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          )}
          {narrative.note && (
            <p className="text-sm text-amber-400">{narrative.note}</p>
          )}
        </CardContent>
      </Card>

      <div className="space-y-2">
        {report.alerts.map((alert, i) => {
          const level = LEVELS[alert.level] ?? LEVELS.info;
          const Icon = level.icon;
          return (
            <div
              key={i}
              className={cn(
                "flex items-start gap-3 rounded-xl border p-4",
                level.cls
              )}
            >
              <Icon className="mt-0.5 size-5 shrink-0" />
              <span>{alert.message}</span>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Kpi
          title="رصيد النقدية (جنيه)"
          value={money(kpis.cash_balance)}
          icon={Wallet}
          tone="bg-emerald-500/15 text-emerald-400"
        />
        <Kpi
          title="صافي الربح (جنيه)"
          value={money(kpis.net_profit)}
          icon={TrendingUp}
          tone="bg-indigo-500/15 text-indigo-400"
        />
        <Kpi
          title="التدفق التشغيلي (جنيه)"
          value={money(kpis.operating_cash_flow)}
          icon={RefreshCw}
          tone="bg-sky-500/15 text-sky-400"
        />
        <Kpi
          title="مدة كفاية النقدية"
          value={
            forecast.runway_months === null
              ? "لا عجز متوقع"
              : `${forecast.runway_months} شهر`
          }
          icon={Info}
          tone="bg-amber-500/15 text-amber-400"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>توقع رصيد النقدية</CardTitle>
          <CardDescription>
            تقدير خطي على متوسط صافي التدفق التشغيلي الشهري (
            {forecast.months_of_data} شهر بيانات). هذا تقدير وليس تنبؤاً مؤكداً.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div dir="ltr">
            <ChartContainer config={chartConfig} className="h-[260px] w-full">
              <BarChart data={chartData}>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="month" tickLine={false} axisLine={false} />
                <YAxis tickLine={false} axisLine={false} width={70} />
                <ChartTooltip content={<ChartTooltipContent />} />
                <Bar dataKey="cash" fill="var(--color-cash)" radius={8} />
              </BarChart>
            </ChartContainer>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <Tabs defaultValue="income">
            <TabsList>
              <TabsTrigger value="income">قائمة الدخل</TabsTrigger>
              <TabsTrigger value="balance">الميزانية العمومية</TabsTrigger>
              <TabsTrigger value="cashflow">التدفقات النقدية</TabsTrigger>
            </TabsList>

            <TabsContent value="income">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-start">البند</TableHead>
                    <TableHead className="text-start">المبلغ (جنيه)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <StatementSection
                    title="الإيرادات"
                    items={inc.revenue.items}
                    total={inc.revenue.total}
                    totalLabel="إجمالي الإيرادات"
                  />
                  <StatementSection
                    title="المصروفات"
                    items={inc.expenses.items}
                    total={inc.expenses.total}
                    totalLabel="إجمالي المصروفات"
                  />
                  <SimpleRow label="صافي الربح (الخسارة)" value={inc.net_profit} bold />
                </TableBody>
              </Table>
              {inc.profit_margin_pct !== null && (
                <p className="mt-3 text-sm text-muted-foreground">
                  هامش صافي الربح: {inc.profit_margin_pct}%
                </p>
              )}
            </TabsContent>

            <TabsContent value="balance">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-start">البند</TableHead>
                    <TableHead className="text-start">المبلغ (جنيه)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <StatementSection
                    title="الأصول"
                    items={bs.assets.items}
                    total={bs.assets.total}
                    totalLabel="إجمالي الأصول"
                  />
                  <StatementSection
                    title="الالتزامات"
                    items={bs.liabilities.items}
                    total={bs.liabilities.total}
                    totalLabel="إجمالي الالتزامات"
                  />
                  <StatementSection
                    title="حقوق الملكية"
                    items={bs.equity.items}
                    total={bs.equity.total}
                    totalLabel="إجمالي حقوق الملكية"
                  />
                </TableBody>
              </Table>
              <p
                className={cn(
                  "mt-3 flex items-center gap-2 text-sm",
                  bs.is_balanced ? "text-emerald-400" : "text-red-400"
                )}
              >
                {bs.is_balanced ? (
                  <CheckCircle2 className="size-4" />
                ) : (
                  <AlertTriangle className="size-4" />
                )}
                {bs.is_balanced
                  ? "الميزانية متوازنة: الأصول = الالتزامات + حقوق الملكية"
                  : "الميزانية غير متوازنة، راجعي القيود"}
              </p>
            </TabsContent>

            <TabsContent value="cashflow" className="space-y-6">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-start">النشاط</TableHead>
                    <TableHead className="text-start">المبلغ (جنيه)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <SimpleRow label="تدفقات تشغيلية داخلة" value={cf.operating.inflows} />
                  <SimpleRow label="تدفقات تشغيلية خارجة" value={cf.operating.outflows} />
                  <SimpleRow label="صافي التشغيل" value={cf.operating.net} bold />
                  <SimpleRow label="صافي الاستثمار" value={cf.investing.net} bold />
                  <SimpleRow label="صافي التمويل" value={cf.financing.net} bold />
                  <SimpleRow label="صافي التغير في النقدية" value={cf.net_change} bold />
                </TableBody>
              </Table>

              <div>
                <h4 className="mb-2 font-semibold">حركة النقدية</h4>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="text-start">التاريخ</TableHead>
                      <TableHead className="text-start">البيان</TableHead>
                      <TableHead className="text-start">النوع</TableHead>
                      <TableHead className="text-start">المبلغ</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {cf.movements.map((m, i) => (
                      <TableRow key={i}>
                        <TableCell>{m.date}</TableCell>
                        <TableCell>{m.description}</TableCell>
                        <TableCell>
                          <Badge variant="outline">
                            {CATEGORY_LABELS[m.category] ?? m.category}
                          </Badge>
                        </TableCell>
                        <TableCell
                          className={
                            m.amount >= 0 ? "text-emerald-400" : "text-red-400"
                          }
                        >
                          {money(m.amount)}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Info,
  Lightbulb,
  Loader2,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { getAdvisor } from "../api";

const PRIORITY = {
  high: {
    label: "أولوية عالية",
    icon: AlertTriangle,
    cls: "border-red-500/30 bg-red-500/10 text-red-400",
  },
  medium: {
    label: "أولوية متوسطة",
    icon: Info,
    cls: "border-amber-500/30 bg-amber-500/10 text-amber-400",
  },
  low: {
    label: "أولوية منخفضة",
    icon: Info,
    cls: "border-sky-500/30 bg-sky-500/10 text-sky-400",
  },
};

const CATEGORY = {
  cash: "السيولة",
  profitability: "الربحية",
  expenses: "المصروفات",
  payables: "الموردون",
  bookkeeping: "الدفاتر",
  data: "جودة البيانات",
};

export default function AdvisorPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  function load() {
    setLoading(true);
    setError(null);
    getAdvisor(true)
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  if (error) return <p className="text-muted-foreground">حدث خطأ: {error}</p>;

  if (loading || !data)
    return (
      <div className="space-y-6">
        <p className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          المستشار المالي يحلل الأرقام ويكتب الملخص...
        </p>
        <Skeleton className="h-40" />
        <Skeleton className="h-32" />
        <Skeleton className="h-32" />
      </div>
    );

  const { narrative, recommendations } = data;
  const isAi = narrative.source === "ai";

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-3 text-2xl font-bold">
          <Lightbulb className="size-7" />
          المستشار المالي
        </h2>
        <Button variant="outline" size="sm" onClick={load}>
          <RefreshCw className="size-4" />
          تحديث
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            ملخص المستشار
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
            التوصيات تُستخرج بقواعد بالكود من تقرير التدفق النقدي، والذكاء
            الاصطناعي يصيغ الملخص فقط ولا يضيف توصيات.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p>{narrative.summary}</p>
          {narrative.top_actions.length > 0 && (
            <ol className="list-decimal space-y-1 ps-5 text-muted-foreground">
              {narrative.top_actions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ol>
          )}
          {narrative.note && (
            <p className="text-sm text-amber-400">{narrative.note}</p>
          )}
        </CardContent>
      </Card>

      {recommendations.length === 0 ? (
        <Card>
          <CardContent className="flex items-center gap-3 text-emerald-400">
            <CheckCircle2 className="size-6" />
            لا توجد توصيات حالياً، المؤشرات المسجّلة لا تستدعي إجراءً عاجلاً.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {recommendations.map((r) => {
            const p = PRIORITY[r.priority] ?? PRIORITY.low;
            const Icon = p.icon;
            return (
              <Card key={r.id}>
                <CardContent className="flex items-start gap-4">
                  <div
                    className={cn(
                      "flex size-10 shrink-0 items-center justify-center rounded-xl border",
                      p.cls
                    )}
                  >
                    <Icon className="size-5" />
                  </div>
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-semibold">{r.title}</h3>
                      <Badge variant="outline" className={p.cls}>
                        {p.label}
                      </Badge>
                      <Badge variant="outline">
                        {CATEGORY[r.category] ?? r.category}
                      </Badge>
                    </div>
                    <p className="text-sm text-muted-foreground">{r.detail}</p>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <p className="flex items-start gap-2 text-sm text-muted-foreground">
        <Info className="mt-0.5 size-4 shrink-0" />
        {data.disclaimer}
      </p>
    </div>
  );
}
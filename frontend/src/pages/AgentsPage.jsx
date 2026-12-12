import { Bot, FileSearch, Lightbulb, ShieldCheck, TrendingUp } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const AGENTS = [
  {
    icon: FileSearch,
    name: "Invoice Parser Agent",
    title: "وكيل قراءة الفواتير",
    desc: "يقرأ صور الفواتير والـ PDF (عربي وإنجليزي) ويستخرج المورد والبنود والمبالغ والضريبة كبيانات منظمة.",
    tech: "Gemini Vision + Pydantic",
    active: true,
  },
  {
    icon: ShieldCheck,
    name: "Tax & Compliance Auditor",
    title: "وكيل التدقيق الضريبي",
    desc: "يراجع القيود والفواتير على نصوص القانون الضريبي المصري ويحذّر من المخالفات.",
    tech: "RAG على نصوص القانون",
    active: false,
  },
  {
    icon: TrendingUp,
    name: "Cash Flow & Reporting Agent",
    title: "وكيل التدفق النقدي والتقارير",
    desc: "يحسب قائمة الدخل والميزانية العمومية وقائمة التدفقات النقدية بالكود، ويتوقع رصيد النقدية، ويرفع تنبيهات مبكرة لأي عجز، ثم يصيغ ملخصاً بالعربية مع حارس يرفض أي رقم غير موجود في التقرير.",
    tech: "Python (Decimal) + Gemini + Grounding Check",
    active: true,
  },
  {
    icon: Lightbulb,
    name: "Financial Advisor Agent",
    title: "وكيل الاستشارات المالية",
    desc: "يحلّل مخرجات وكيل التدفق النقدي ويستخرج بقواعد بالكود توصيات مرتبة بالأولوية (تقليل مصروفات، وسيولة، وموردين، وفائض نقدي)، ثم يصيغ ملخصاً بالعربية بنفس حارس الأرقام. الاقتراحات إرشادية وليست استشارة مالية.",
    tech: "قواعد بالكود + Gemini + Grounding Check",
    active: true,
  },
];

export default function AgentsPage() {
  return (
    <div className="space-y-6">
      <h2 className="flex items-center gap-3 text-2xl font-bold">
        <Bot className="size-7" />
        الوكلاء الأذكياء
      </h2>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-3">
            محرك التحقق بالكود
            <Badge
              variant="outline"
              className="border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
            >
              نشط
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="text-muted-foreground">
          كل الحسابات تتم بكود عادي وليس بالذكاء الاصطناعي: مجموع البنود، وحساب
          الضريبة، وكشف الفواتير المكررة، وتوازن القيود (المدين = الدائن)،
          والقوائم المالية والتوقعات والتوصيات. أي رقم مشكوك فيه يتحوّل لمراجعة
          بشرية، والقرار النهائي بالاعتماد للإنسان.
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {AGENTS.map(({ icon: Icon, name, title, desc, tech, active }) => (
          <Card key={name}>
            <CardHeader>
              <CardTitle className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-3">
                  <span
                    className={cn(
                      "flex size-10 items-center justify-center rounded-xl",
                      active
                        ? "bg-emerald-500/15 text-emerald-400"
                        : "bg-muted text-muted-foreground"
                    )}
                  >
                    <Icon className="size-5" />
                  </span>
                  <span>
                    <span className="block" dir="ltr">
                      {name}
                    </span>
                    <span className="block text-sm font-normal text-muted-foreground">
                      {title}
                    </span>
                  </span>
                </span>
                <Badge
                  variant="outline"
                  className={cn(
                    active &&
                      "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                  )}
                >
                  {active ? "نشط" : "قيد التطوير"}
                </Badge>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">{desc}</p>
              <p className="text-xs text-muted-foreground" dir="ltr">
                {tech}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
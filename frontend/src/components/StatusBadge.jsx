import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const STATUS = {
  approved: {
    label: "معتمدة",
    cls: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
  },
  pending_review: {
    label: "في انتظار المراجعة",
    cls: "border-sky-500/30 bg-sky-500/10 text-sky-400",
  },
  needs_review: {
    label: "تحتاج مراجعة بشرية",
    cls: "border-amber-500/30 bg-amber-500/10 text-amber-400",
  },
  rejected: {
    label: "مرفوضة",
    cls: "border-red-500/30 bg-red-500/10 text-red-400",
  },
};

export default function StatusBadge({ status }) {
  const s = STATUS[status] ?? { label: status, cls: "" };
  return (
    <Badge variant="outline" className={cn("font-medium", s.cls)}>
      {s.label}
    </Badge>
  );
}
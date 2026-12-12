import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getInvoiceReview } from "../api";
import StatusBadge from "../components/StatusBadge";

export default function InvoiceDetails({ invoice, onClose }) {
  const [problems, setProblems] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getInvoiceReview(invoice.id)
      .then((data) => setProblems(data.problems))
      .catch((err) => setError(err.message));
  }, [invoice.id]);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-3">
          {invoice.invoice_number} - {invoice.supplier_name}
          <StatusBadge status={invoice.status} />
        </CardTitle>
        <Button variant="outline" size="sm" onClick={onClose}>
          <X className="size-4" />
          إغلاق
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">
          الرقم الضريبي للمورد: {invoice.supplier_tax_id || "غير مذكور"} |
          التاريخ: {invoice.issue_date}
        </p>
        <p>
          قبل الضريبة: {invoice.subtotal} | الضريبة: {invoice.tax_amount} |
          الإجمالي: <strong>{invoice.total}</strong> {invoice.currency}
        </p>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="text-start">البند</TableHead>
              <TableHead className="text-start">الكمية</TableHead>
              <TableHead className="text-start">سعر الوحدة</TableHead>
              <TableHead className="text-start">الضريبة %</TableHead>
              <TableHead className="text-start">الإجمالي</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {invoice.items.map((item) => (
              <TableRow key={item.id}>
                <TableCell>{item.description}</TableCell>
                <TableCell>{item.quantity}</TableCell>
                <TableCell>{item.unit_price}</TableCell>
                <TableCell>{item.tax_rate}</TableCell>
                <TableCell>{item.line_total}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        <h4 className="pt-2 font-semibold">نتيجة المراجعة الآلية</h4>
        {error && <p className="text-muted-foreground">حدث خطأ: {error}</p>}
        {!error && problems === null && (
          <p className="text-muted-foreground">جاري التحميل...</p>
        )}
        {problems && problems.length === 0 && (
          <p className="flex items-center gap-2 text-emerald-400">
            <CheckCircle2 className="size-5" />
            لا توجد مشاكل.
          </p>
        )}
        {problems && problems.length > 0 && (
          <div className="flex gap-2 text-amber-400">
            <AlertTriangle className="size-5 shrink-0" />
            <ul className="list-disc ps-5">
              {problems.map((p, i) => (
                <li key={i}>{p}</li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
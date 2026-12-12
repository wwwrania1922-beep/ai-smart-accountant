import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, X, XCircle } from "lucide-react";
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
import {
  approveInvoice,
  getAccounts,
  getInvoiceReview,
  rejectInvoice,
} from "../api";
import StatusBadge from "../components/StatusBadge";

export default function InvoiceDetails({ invoice, onClose, onChanged }) {
  const [problems, setProblems] = useState(null);
  const [error, setError] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [accountId, setAccountId] = useState("");
  const [acknowledged, setAcknowledged] = useState(false);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState(null);

  const canDecide =
    invoice.status === "pending_review" || invoice.status === "needs_review";
  const needsAck = invoice.status === "needs_review";

  useEffect(() => {
    getInvoiceReview(invoice.id)
      .then((data) => setProblems(data.problems))
      .catch((err) => setError(err.message));
  }, [invoice.id]);

  useEffect(() => {
    if (!canDecide) return;
    getAccounts()
      .then((list) =>
        setAccounts(
          list.filter((a) => a.type === "expense" || a.code.startsWith("15"))
        )
      )
      .catch((err) => setActionError(err.message));
  }, [canDecide]);

  async function handleApprove() {
    if (!accountId) {
      setActionError("اختاري حساب المصروف أولاً.");
      return;
    }
    setBusy(true);
    setActionError(null);
    try {
      await approveInvoice(invoice.id, Number(accountId), acknowledged);
      onChanged();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleReject() {
    setBusy(true);
    setActionError(null);
    try {
      await rejectInvoice(invoice.id, null);
      onChanged();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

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

        {canDecide && (
          <div className="space-y-3 rounded-xl border p-4">
            <h4 className="font-semibold">القرار البشري</h4>
            <p className="text-sm text-muted-foreground">
              عند الاعتماد يتولّد القيد المحاسبي بالكود: مدين (حساب المصروف +
              ضريبة المدخلات) ودائن (الموردون).
            </p>

            <select
              value={accountId}
              onChange={(e) => setAccountId(e.target.value)}
              className="h-9 w-full rounded-md border bg-background px-3 text-sm"
            >
              <option value="">اختاري حساب المصروف أو الأصل...</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.code} - {a.name}
                </option>
              ))}
            </select>

            {needsAck && (
              <label className="flex items-center gap-2 text-sm text-amber-400">
                <input
                  type="checkbox"
                  checked={acknowledged}
                  onChange={(e) => setAcknowledged(e.target.checked)}
                />
                اطّلعت على المشاكل أعلاه وأريد الاعتماد رغم ذلك
              </label>
            )}

            {actionError && (
              <p className="text-sm text-red-400">{actionError}</p>
            )}

            <div className="flex gap-3">
              <Button
                onClick={handleApprove}
                disabled={busy || (needsAck && !acknowledged)}
              >
                {busy ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="size-4" />
                )}
                اعتماد وتسجيل القيد
              </Button>
              <Button variant="destructive" onClick={handleReject} disabled={busy}>
                <XCircle className="size-4" />
                رفض
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
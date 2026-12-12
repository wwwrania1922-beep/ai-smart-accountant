import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  UploadCloud,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { getInvoiceReview, scanInvoice } from "../api";
import StatusBadge from "../components/StatusBadge";

export default function UploadPage({ onUploaded }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [problems, setProblems] = useState([]);
  const [error, setError] = useState(null);

  function pick(selected) {
    if (!selected) return;
    setFile(selected);
    setResult(null);
    setProblems([]);
    setError(null);
    setPreview(
      selected.type.startsWith("image/") ? URL.createObjectURL(selected) : null
    );
  }

  async function handleSubmit() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const invoice = await scanInvoice(file);
      const review = await getInvoiceReview(invoice.id);
      setResult(invoice);
      setProblems(review.problems);
      if (onUploaded) onUploaded();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <UploadCloud className="size-5" />
          رفع فاتورة
        </CardTitle>
        <CardDescription>
          الـ Agent يقرأ الفاتورة، والكود يتحقق من الأرقام قبل التسجيل
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <label
          className={cn(
            "flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed p-10 text-center text-muted-foreground transition hover:border-primary hover:text-foreground",
            dragging && "border-primary text-foreground"
          )}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            pick(e.dataTransfer.files[0]);
          }}
        >
          <UploadCloud className="size-9" />
          <span>
            {file ? file.name : "اسحبي صورة الفاتورة هنا أو اضغطي للاختيار"}
          </span>
          <span className="text-xs">PNG أو JPG أو PDF</span>
          <input
            type="file"
            className="hidden"
            accept=".png,.jpg,.jpeg,.webp,.pdf"
            onChange={(e) => pick(e.target.files[0])}
          />
        </label>

        {preview && (
          <img
            src={preview}
            alt="معاينة الفاتورة"
            className="mx-auto max-h-56 rounded-lg border"
          />
        )}

        <Button onClick={handleSubmit} disabled={!file || loading}>
          {loading && <Loader2 className="size-4 animate-spin" />}
          {loading
            ? "الـ Agent يقرأ الفاتورة ويتحقق من الأرقام..."
            : "قراءة الفاتورة"}
        </Button>

        {error && <p className="text-amber-400">حدث خطأ: {error}</p>}

        {result && (
          <div className="space-y-3 pt-2">
            <div className="flex items-center gap-3">
              <h3 className="text-lg font-semibold">
                {result.invoice_number} - {result.supplier_name}
              </h3>
              <StatusBadge status={result.status} />
            </div>

            {problems.length > 0 ? (
              <div className="flex gap-2 text-amber-400">
                <AlertTriangle className="size-5 shrink-0" />
                <ul className="list-disc ps-5">
                  {problems.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="flex items-center gap-2 text-emerald-400">
                <CheckCircle2 className="size-5" />
                الأرقام سليمة ولا توجد مشاكل.
              </p>
            )}

            <p className="text-sm text-muted-foreground">
              التاريخ: {result.issue_date} | قبل الضريبة: {result.subtotal} |
              الضريبة: {result.tax_amount} | الإجمالي: {result.total}{" "}
              {result.currency}
            </p>

            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="text-start">البند</TableHead>
                  <TableHead className="text-start">الكمية</TableHead>
                  <TableHead className="text-start">سعر الوحدة</TableHead>
                  <TableHead className="text-start">الإجمالي</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {result.items.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell>{item.description}</TableCell>
                    <TableCell>{item.quantity}</TableCell>
                    <TableCell>{item.unit_price}</TableCell>
                    <TableCell>{item.line_total}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
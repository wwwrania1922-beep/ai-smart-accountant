import { useEffect, useState } from "react";
import { FileText } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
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
import { getInvoices } from "../api";
import StatusBadge from "../components/StatusBadge";
import { money } from "../lib/format";
import InvoiceDetails from "./InvoiceDetails";

export default function InvoicesPage() {
  const [invoices, setInvoices] = useState(null);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(null);

  function load() {
    getInvoices()
      .then(setInvoices)
      .catch((err) => setError(err.message));
  }

  useEffect(() => {
    load();
  }, []);

  if (error) return <p className="text-muted-foreground">حدث خطأ: {error}</p>;
  if (!invoices) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-6">
      <h2 className="flex items-center gap-3 text-2xl font-bold">
        <FileText className="size-7" />
        الفواتير
      </h2>

      <Card>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="text-start">رقم الفاتورة</TableHead>
                <TableHead className="text-start">المورد</TableHead>
                <TableHead className="text-start">التاريخ</TableHead>
                <TableHead className="text-start">الإجمالي</TableHead>
                <TableHead className="text-start">الحالة</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {invoices.map((inv) => (
                <TableRow
                  key={inv.id}
                  onClick={() => setSelected(inv)}
                  className={cn(
                    "cursor-pointer",
                    selected?.id === inv.id && "bg-muted"
                  )}
                >
                  <TableCell>{inv.invoice_number}</TableCell>
                  <TableCell>{inv.supplier_name}</TableCell>
                  <TableCell>{inv.issue_date}</TableCell>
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

      {selected && (
        <InvoiceDetails
          key={selected.id}
          invoice={selected}
          onClose={() => setSelected(null)}
          onChanged={() => {
            setSelected(null);
            load();
          }}
        />
      )}
    </div>
  );
}
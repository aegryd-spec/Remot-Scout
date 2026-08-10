import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { CountMap } from "@/lib/types";
import { STATUS_ORDER } from "@/lib/types";

export function BreakdownTable({
  label,
  data,
}: {
  label: string;
  data: Record<string, CountMap>;
}) {
  const keys = Object.keys(data).sort(
    (a, b) =>
      Object.values(data[b]).reduce((x, y) => x + y, 0) -
      Object.values(data[a]).reduce((x, y) => x + y, 0)
  );

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="thin-scroll overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent border-border">
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                {label}
              </TableHead>
              {STATUS_ORDER.map((s) => (
                <TableHead
                  key={s}
                  className="text-center font-mono text-[11px] uppercase tracking-wide"
                >
                  {s}
                </TableHead>
              ))}
              <TableHead className="text-right font-mono text-[11px] uppercase tracking-wide border-l border-border">
                Total
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {keys.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={STATUS_ORDER.length + 2}
                  className="text-center text-muted-foreground font-mono text-xs py-6"
                >
                  no data yet
                </TableCell>
              </TableRow>
            ) : (
              keys.map((key) => {
                const row = data[key];
                const total = Object.values(row).reduce((a, b) => a + b, 0);
                return (
                  <TableRow key={key} className="border-border">
                    <TableCell className="font-medium border-r border-border/60">
                      {key}
                    </TableCell>
                    {STATUS_ORDER.map((s) => (
                      <TableCell key={s} className="text-center tabular-nums text-muted-foreground">
                        {row[s] || ""}
                      </TableCell>
                    ))}
                    <TableCell className="text-right font-semibold text-primary tabular-nums border-l border-border">
                      {total}
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

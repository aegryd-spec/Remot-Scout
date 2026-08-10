"use client";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { STATUS_BADGE, WORK_MODE_BADGE } from "@/lib/status";
import { STATUS_ORDER, type Application, type Status } from "@/lib/types";
import { ExternalLink, Info, Plane, PackageCheck } from "lucide-react";

export function PipelineTable({
  applications,
  onApply,
  onStatusChange,
  onViewDetail,
}: {
  applications: Application[];
  onApply: (jobId: string) => void;
  onStatusChange: (jobId: string, status: Status) => void;
  onViewDetail: (jobId: string) => void;
}) {
  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="thin-scroll overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent border-border">
              <TableHead className="w-14 text-center font-mono text-[11px] uppercase tracking-wide">
                Score
              </TableHead>
              <TableHead className="min-w-[260px] font-mono text-[11px] uppercase tracking-wide">
                Role
              </TableHead>
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                Country
              </TableHead>
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                Domain
              </TableHead>
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                Work
              </TableHead>
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                Status
              </TableHead>
              <TableHead className="font-mono text-[11px] uppercase tracking-wide">
                Applied
              </TableHead>
              <TableHead className="text-right font-mono text-[11px] uppercase tracking-wide">
                Actions
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {applications.length === 0 ? (
              <TableRow>
                <TableCell colSpan={8} className="text-center text-muted-foreground font-mono text-xs py-10">
                  No applications match this filter.
                </TableCell>
              </TableRow>
            ) : (
              applications.map((a) => {
                const domains = (a.domains || "").split("|").filter(Boolean);
                const canApply = a.status === "new" || a.status === "queued";
                return (
                  <TableRow key={a.job_id} className="border-border group">
                    <TableCell className="text-center font-mono font-semibold text-primary tabular-nums">
                      {a.best_score}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-start gap-1.5">
                        <a
                          href={a.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-medium text-sm hover:text-primary cursor-pointer leading-snug"
                        >
                          {a.title}
                        </a>
                        <ExternalLink className="h-3 w-3 mt-1 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity shrink-0" />
                      </div>
                      <div className="text-xs text-muted-foreground font-mono mt-0.5">
                        {a.company} · {a.source}
                      </div>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground whitespace-nowrap">
                      {a.country}
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {domains.map((d) => (
                          <Badge
                            key={d}
                            variant="outline"
                            className="border-border text-muted-foreground font-mono text-[10px] font-normal"
                          >
                            {d}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1.5">
                        <Badge
                          variant="outline"
                          className={`${WORK_MODE_BADGE[a.work_mode]} font-mono text-[10px] font-normal`}
                        >
                          {a.work_mode}
                        </Badge>
                        {!!a.visa_sponsorship && (
                          <Tooltip>
                            <TooltipTrigger
                              render={
                                <span className="text-blue-400">
                                  <Plane className="h-3.5 w-3.5" />
                                </span>
                              }
                            />
                            <TooltipContent>Visa sponsorship mentioned</TooltipContent>
                          </Tooltip>
                        )}
                        {!!a.relocation_bonus && (
                          <Tooltip>
                            <TooltipTrigger
                              render={
                                <span className="text-emerald-400">
                                  <PackageCheck className="h-3.5 w-3.5" />
                                </span>
                              }
                            />
                            <TooltipContent>Relocation support mentioned</TooltipContent>
                          </Tooltip>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Select
                        value={a.status}
                        onValueChange={(v) => onStatusChange(a.job_id, v as Status)}
                      >
                        <SelectTrigger size="sm" className="w-[122px] cursor-pointer">
                          <SelectValue>
                            <Badge
                              variant="outline"
                              className={`${STATUS_BADGE[a.status]} font-mono`}
                            >
                              {a.status}
                            </Badge>
                          </SelectValue>
                        </SelectTrigger>
                        <SelectContent>
                          {STATUS_ORDER.map((s) => (
                            <SelectItem key={s} value={s} className="cursor-pointer">
                              {s}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground font-mono whitespace-nowrap">
                      {a.applied_date || "—"}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center justify-end gap-1.5">
                        <Button
                          size="icon-sm"
                          variant="ghost"
                          className="cursor-pointer"
                          onClick={() => onViewDetail(a.job_id)}
                          aria-label="Why this matched"
                        >
                          <Info className="h-3.5 w-3.5" />
                        </Button>
                        {canApply && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="cursor-pointer border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10 hover:text-emerald-300"
                            onClick={() => onApply(a.job_id)}
                          >
                            apply
                          </Button>
                        )}
                      </div>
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

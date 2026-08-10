"use client";

import useSWR from "swr";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { getJob } from "@/lib/api";
import { STATUS_BADGE, WORK_MODE_BADGE } from "@/lib/status";
import type { Status } from "@/lib/types";
import { ExternalLink, Plane, PackageCheck } from "lucide-react";

export function JobDetailDialog({
  jobId,
  open,
  onOpenChange,
}: {
  jobId: string | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { data: job, isLoading } = useSWR(
    open && jobId ? `/api/jobs/${jobId}` : null,
    () => getJob(jobId as string)
  );

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[560px] max-h-[85vh] overflow-y-auto thin-scroll">
        {isLoading || !job ? (
          <div className="space-y-3 py-2">
            <Skeleton className="h-6 w-3/4" />
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-24 w-full" />
          </div>
        ) : (
          <>
            <DialogHeader>
              <DialogTitle className="font-heading text-base pr-6">{job.title}</DialogTitle>
              <div className="text-sm text-muted-foreground">
                {job.company} · {job.location || job.country} · {job.source}
              </div>
            </DialogHeader>

            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline" className={STATUS_BADGE[job.status as Status]}>
                {job.status}
              </Badge>
              <Badge variant="outline" className="border-border text-muted-foreground">
                {job.job_type || "unspecified type"}
              </Badge>
              <Badge variant="outline" className={`${WORK_MODE_BADGE[job.work_mode]} font-mono`}>
                {job.work_mode}
              </Badge>
              {!!job.visa_sponsorship && (
                <Badge variant="outline" className="border-blue-500/30 text-blue-400 gap-1">
                  <Plane className="h-3 w-3" /> visa sponsorship
                </Badge>
              )}
              {!!job.relocation_bonus && (
                <Badge variant="outline" className="border-emerald-500/30 text-emerald-400 gap-1">
                  <PackageCheck className="h-3 w-3" /> relocation support
                </Badge>
              )}
              <a
                href={job.url}
                target="_blank"
                rel="noopener noreferrer"
                className="ml-auto inline-flex items-center gap-1 text-xs text-primary hover:underline cursor-pointer"
              >
                view posting <ExternalLink className="h-3 w-3" />
              </a>
            </div>

            <div className="space-y-3 pt-1">
              <div className="text-xs font-mono uppercase tracking-wide text-muted-foreground">
                Why this matched
              </div>
              {Object.entries(job.scores)
                .filter(([, s]) => !s.disqualified && s.score > 0)
                .sort(([, a], [, b]) => b.score - a.score)
                .map(([profile, s]) => (
                  <div
                    key={profile}
                    className="rounded-lg border border-border bg-secondary/40 p-3 space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium">{s.label}</span>
                      <span className="font-mono text-sm font-semibold text-primary">
                        {s.score}
                      </span>
                    </div>
                    <ul className="space-y-0.5">
                      {s.reasons.map((r, i) => (
                        <li key={i} className="text-xs font-mono text-muted-foreground">
                          · {r}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
            </div>

            {job.notes && (
              <div className="pt-1">
                <div className="text-xs font-mono uppercase tracking-wide text-muted-foreground mb-1">
                  Notes
                </div>
                <p className="text-sm text-foreground/90 whitespace-pre-wrap">{job.notes}</p>
              </div>
            )}
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}

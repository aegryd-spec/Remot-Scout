"use client";

import { useMemo, useState } from "react";
import useSWR, { mutate as globalMutate } from "swr";
import { AppShell } from "@/components/layout/app-shell";
import { FilterChips } from "@/components/pipeline/filter-chips";
import { PipelineTable } from "@/components/pipeline/pipeline-table";
import { NotesDialog } from "@/components/pipeline/notes-dialog";
import { JobDetailDialog } from "@/components/pipeline/job-detail-dialog";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { getSummary, getApplications, applicationsKey, applyJob, setJobStatus } from "@/lib/api";
import type { Status } from "@/lib/types";
import { Search } from "lucide-react";
import { toast } from "sonner";

type PendingAction =
  | { type: "apply"; jobId: string; title: string }
  | { type: "status"; jobId: string; title: string; status: Status };

export default function PipelinePage() {
  const [status, setStatus] = useState("");
  const [domain, setDomain] = useState("");
  const [country, setCountry] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [visaOnly, setVisaOnly] = useState(false);
  const [relocationOnly, setRelocationOnly] = useState(false);
  const [q, setQ] = useState("");
  const [pending, setPending] = useState<PendingAction | null>(null);
  const [detailJobId, setDetailJobId] = useState<string | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);

  const { data: summary } = useSWR("/api/summary", getSummary);

  const filters = {
    status, domain, country, work_mode: workMode,
    visa_sponsorship: visaOnly, relocation_bonus: relocationOnly,
  };
  const key = applicationsKey(filters);
  const { data: applications, isLoading } = useSWR(key, () => getApplications(filters));

  const filtered = useMemo(() => {
    if (!applications) return [];
    if (!q.trim()) return applications;
    const needle = q.trim().toLowerCase();
    return applications.filter(
      (a) =>
        a.title.toLowerCase().includes(needle) || a.company.toLowerCase().includes(needle)
    );
  }, [applications, q]);

  function refreshAll() {
    globalMutate(key);
    globalMutate("/api/summary");
  }

  function openApply(jobId: string, title: string) {
    setPending({ type: "apply", jobId, title });
  }

  function openStatusChange(jobId: string, title: string, newStatus: Status) {
    setPending({ type: "status", jobId, title, status: newStatus });
  }

  async function handleConfirm(notes: string) {
    if (!pending) return;
    try {
      if (pending.type === "apply") {
        await applyJob(pending.jobId, notes);
        toast.success("Marked applied");
      } else {
        await setJobStatus(pending.jobId, pending.status, notes);
        toast.success(`Status → ${pending.status}`);
      }
      refreshAll();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Update failed");
      throw e;
    }
  }

  return (
    <AppShell
      title="Pipeline"
      subtitle={applications ? `${filtered.length} of ${applications.length} shown` : undefined}
    >
      <div className="space-y-5">
        <div className="relative max-w-sm">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
          <Input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search title or company…"
            className="pl-8 h-8 text-sm"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <FilterChips
            label="Status"
            values={summary?.statuses ?? []}
            current={status}
            onPick={setStatus}
          />
          <FilterChips
            label="Work mode"
            values={summary?.work_modes ?? []}
            current={workMode}
            onPick={setWorkMode}
          />
          <FilterChips
            label="Domain"
            values={summary?.domains ?? []}
            current={domain}
            onPick={setDomain}
          />
          <FilterChips
            label="Country"
            values={summary?.countries ?? []}
            current={country}
            onPick={setCountry}
          />
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setVisaOnly((v) => !v)}
            className={`rounded-full border px-3 py-1.5 text-xs font-mono cursor-pointer transition-colors ${
              visaOnly
                ? "bg-primary text-primary-foreground border-primary font-semibold"
                : "bg-secondary/50 text-muted-foreground border-border hover:text-foreground hover:border-foreground/30"
            }`}
          >
            visa sponsorship only
          </button>
          <button
            onClick={() => setRelocationOnly((v) => !v)}
            className={`rounded-full border px-3 py-1.5 text-xs font-mono cursor-pointer transition-colors ${
              relocationOnly
                ? "bg-primary text-primary-foreground border-primary font-semibold"
                : "bg-secondary/50 text-muted-foreground border-border hover:text-foreground hover:border-foreground/30"
            }`}
          >
            relocation bonus only
          </button>
        </div>

        {isLoading || !applications ? (
          <Skeleton className="h-96 w-full rounded-xl" />
        ) : (
          <PipelineTable
            applications={filtered}
            onApply={(jobId) => {
              const app = filtered.find((a) => a.job_id === jobId);
              openApply(jobId, app?.title ?? "");
            }}
            onStatusChange={(jobId, newStatus) => {
              const app = filtered.find((a) => a.job_id === jobId);
              openStatusChange(jobId, app?.title ?? "", newStatus);
            }}
            onViewDetail={(jobId) => {
              setDetailJobId(jobId);
              setDetailOpen(true);
            }}
          />
        )}
      </div>

      <NotesDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title={
          pending?.type === "apply"
            ? "Mark applied"
            : `Set status → ${pending?.type === "status" ? pending.status : ""}`
        }
        description={pending?.title}
        confirmLabel={pending?.type === "apply" ? "Mark applied" : "Confirm"}
        onConfirm={handleConfirm}
      />

      <JobDetailDialog jobId={detailJobId} open={detailOpen} onOpenChange={setDetailOpen} />
    </AppShell>
  );
}

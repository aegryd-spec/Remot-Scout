"use client";

import useSWR from "swr";
import { getSummary } from "@/lib/api";
import { AppShell } from "@/components/layout/app-shell";
import { StatCard } from "@/components/dashboard/stat-card";
import { StatusChart } from "@/components/dashboard/status-chart";
import { BreakdownTable } from "@/components/dashboard/breakdown-table";
import { Skeleton } from "@/components/ui/skeleton";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { STATUS_HEX } from "@/lib/status";
import { STATUS_ORDER, type Status } from "@/lib/types";

export default function DashboardPage() {
  const { data: summary, isLoading } = useSWR("/api/summary", getSummary);

  return (
    <AppShell
      title="Dashboard"
      subtitle={
        summary
          ? `${summary.profiles.length} personas · ${summary.countries.length} target countries`
          : undefined
      }
    >
      <div className="space-y-6">
        <div className="flex flex-wrap gap-3">
          {isLoading || !summary ? (
            Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-[68px] flex-1 min-w-[104px] rounded-xl" />
            ))
          ) : (
            <>
              <StatCard label="applied today" value={summary.applied_today} color="#22c55e" />
              {STATUS_ORDER.map((s) => (
                <StatCard
                  key={s}
                  label={s}
                  value={summary.totals[s] ?? 0}
                  color={STATUS_HEX[s as Status]}
                />
              ))}
            </>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 border-border bg-card">
            <CardHeader>
              <CardTitle className="font-mono text-xs uppercase tracking-wide text-muted-foreground">
                Pipeline distribution
              </CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading || !summary ? (
                <Skeleton className="h-[220px] w-full rounded-lg" />
              ) : (
                <StatusChart totals={summary.totals} />
              )}
            </CardContent>
          </Card>

          <div className="lg:col-span-2">
            <h2 className="font-mono text-xs uppercase tracking-wide text-muted-foreground mb-2">
              Applications by domain
            </h2>
            {isLoading || !summary ? (
              <Skeleton className="h-[180px] w-full rounded-xl" />
            ) : (
              <BreakdownTable label="Domain" data={summary.by_domain} />
            )}
          </div>
        </div>

        <div>
          <h2 className="font-mono text-xs uppercase tracking-wide text-muted-foreground mb-2">
            Applications by country
          </h2>
          {isLoading || !summary ? (
            <Skeleton className="h-[220px] w-full rounded-xl" />
          ) : (
            <BreakdownTable label="Country" data={summary.by_country} />
          )}
        </div>
      </div>
    </AppShell>
  );
}

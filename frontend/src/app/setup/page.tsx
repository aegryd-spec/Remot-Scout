"use client";

import useSWR from "swr";
import { AppShell } from "@/components/layout/app-shell";
import { PersonaCard } from "@/components/setup/persona-card";
import { getConfig } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { StatCard } from "@/components/dashboard/stat-card";
import { CheckCircle2, XCircle } from "lucide-react";
import { WORK_MODE_BADGE } from "@/lib/status";
import type { WorkMode } from "@/lib/types";

export default function SetupPage() {
  const { data: config, isLoading } = useSWR("/api/config", getConfig);

  return (
    <AppShell title="Setup" subtitle="read-only view of config.yaml — edit the file to change these">
      <div className="space-y-6">
        <div className="flex flex-wrap gap-3">
          {isLoading || !config ? (
            Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-[68px] flex-1 min-w-[140px] rounded-xl" />
            ))
          ) : (
            <>
              <StatCard
                label="daily target / persona"
                value={config.settings.daily_target_per_profile}
                color="#22c55e"
              />
              <StatCard label="min score to keep" value={config.settings.min_score} color="#3b82f6" />
              <StatCard
                label="target countries"
                value={config.geo.target_countries.length}
                color="#60a5fa"
              />
            </>
          )}
        </div>

        <Card className="border-border bg-card">
          <CardHeader>
            <CardTitle className="font-mono text-xs uppercase tracking-wide text-muted-foreground">
              Sources
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading || !config ? (
              <Skeleton className="h-20 w-full" />
            ) : (
              <div className="flex flex-wrap gap-2">
                {Object.entries(config.sources).map(([name, s]) => (
                  <Badge
                    key={name}
                    variant="outline"
                    className={
                      s.enabled
                        ? "border-emerald-500/30 text-emerald-400 bg-emerald-500/5 gap-1.5"
                        : "border-border text-muted-foreground gap-1.5"
                    }
                  >
                    {s.enabled ? (
                      <CheckCircle2 className="h-3 w-3" />
                    ) : (
                      <XCircle className="h-3 w-3" />
                    )}
                    <span className="font-mono">{name}</span>
                  </Badge>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="border-border bg-card">
          <CardHeader>
            <CardTitle className="font-mono text-xs uppercase tracking-wide text-muted-foreground">
              Target countries {config && !isLoading && `(+ worldwide/remote: ${config.geo.include_remote_worldwide ? "yes" : "no"})`}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading || !config ? (
              <Skeleton className="h-10 w-full" />
            ) : (
              <div className="flex flex-wrap gap-2">
                {config.geo.target_countries.map((c) => (
                  <Badge key={c} variant="outline" className="border-border font-mono uppercase">
                    {c}
                  </Badge>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="border-border bg-card">
          <CardHeader>
            <CardTitle className="font-mono text-xs uppercase tracking-wide text-muted-foreground">
              Work arrangements
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {isLoading || !config ? (
              <Skeleton className="h-10 w-full" />
            ) : (
              <>
                <div className="flex flex-wrap gap-2">
                  {config.work.modes.map((m) => (
                    <Badge key={m} variant="outline" className={`${WORK_MODE_BADGE[m as WorkMode]} font-mono`}>
                      {m}
                    </Badge>
                  ))}
                </div>
                <div className="flex flex-wrap gap-4 text-xs font-mono text-muted-foreground">
                  <span>
                    require visa sponsorship:{" "}
                    <span className={config.work.require_visa_sponsorship ? "text-emerald-400" : "text-foreground"}>
                      {config.work.require_visa_sponsorship ? "yes" : "no"}
                    </span>
                  </span>
                  <span>
                    require relocation bonus:{" "}
                    <span className={config.work.require_relocation_bonus ? "text-emerald-400" : "text-foreground"}>
                      {config.work.require_relocation_bonus ? "yes" : "no"}
                    </span>
                  </span>
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <div>
          <h2 className="font-mono text-xs uppercase tracking-wide text-muted-foreground mb-3">
            Personas
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {isLoading || !config ? (
              <>
                <Skeleton className="h-64 w-full rounded-xl" />
                <Skeleton className="h-64 w-full rounded-xl" />
              </>
            ) : (
              Object.entries(config.profiles).map(([name, profile]) => (
                <PersonaCard key={name} name={name} profile={profile} />
              ))
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

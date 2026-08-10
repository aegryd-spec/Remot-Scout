"use client";

import { useState } from "react";
import useSWR, { mutate as globalMutate } from "swr";
import { Button } from "@/components/ui/button";
import { getActionStatus, startAction } from "@/lib/api";
import { RefreshCw, Radar, ListPlus, PlayCircle, Loader2 } from "lucide-react";
import { toast } from "sonner";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

const ACTIONS = [
  { kind: "scrape" as const, label: "Scrape now", icon: Radar, variant: "outline" as const },
  { kind: "queue" as const, label: "Build queue", icon: ListPlus, variant: "outline" as const },
  { kind: "run" as const, label: "Scrape + queue", icon: PlayCircle, variant: "default" as const },
];

export function ActionBar() {
  const [starting, setStarting] = useState<string | null>(null);

  const { data: state } = useSWR("/api/actions/status", getActionStatus, {
    refreshInterval: (data) => (data?.running ? 1500 : 0),
    onSuccess: (data, _key, prev) => {
      const prevData = prev as unknown as { running?: boolean } | undefined;
      if (prevData?.running && !data.running) {
        if (data.error) {
          toast.error(`Action failed: ${data.error}`);
        } else {
          const r = data.result ?? {};
          const parts: string[] = [];
          if (typeof r.scraped === "number") parts.push(`${r.scraped} scraped (${r.new} new)`);
          if (typeof r.queued === "number") parts.push(`${r.queued} queued`);
          toast.success(parts.join(" · ") || "Done");
        }
        globalMutate(() => true, undefined, { revalidate: true });
      }
    },
  });

  const running = state?.running ?? false;

  async function trigger(kind: "scrape" | "run" | "queue") {
    setStarting(kind);
    try {
      const res = await startAction(kind);
      // Vercel's action endpoint runs synchronously and returns the
      // finished state directly (no background thread to poll for) — show
      // the result now instead of waiting on a poll tick that will never
      // observe a transition (see startAction's doc comment).
      if (res.finished_at) {
        if (res.error) {
          toast.error(`Action failed: ${res.error}`);
        } else {
          const r = res.result ?? {};
          const parts: string[] = [];
          if (typeof r.scraped === "number") parts.push(`${r.scraped} scraped (${r.new} new)`);
          if (typeof r.queued === "number") parts.push(`${r.queued} queued`);
          toast.success(parts.join(" · ") || "Done");
        }
      }
      globalMutate(() => true, undefined, { revalidate: true });
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not start action");
    } finally {
      setStarting(null);
    }
  }

  return (
    <div className="flex items-center gap-2">
      {ACTIONS.map(({ kind, label, icon: Icon, variant }) => {
        const isThis = running && state?.action === kind;
        return (
          <Tooltip key={kind}>
            <TooltipTrigger
              render={
                <Button
                  size="sm"
                  variant={variant}
                  disabled={running || starting === kind}
                  onClick={() => trigger(kind)}
                  className="cursor-pointer gap-1.5"
                >
                  {isThis || starting === kind ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Icon className="h-3.5 w-3.5" />
                  )}
                  <span className="hidden lg:inline">{label}</span>
                </Button>
              }
            />
            <TooltipContent>{label}</TooltipContent>
          </Tooltip>
        );
      })}
      <Tooltip>
        <TooltipTrigger
          render={
            <Button
              size="icon"
              variant="ghost"
              className="cursor-pointer"
              disabled={running}
              onClick={() => globalMutate(() => true, undefined, { revalidate: true })}
            >
              <RefreshCw className="h-4 w-4" />
            </Button>
          }
        />
        <TooltipContent>Refresh</TooltipContent>
      </Tooltip>
    </div>
  );
}

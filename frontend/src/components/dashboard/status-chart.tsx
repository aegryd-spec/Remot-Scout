"use client";

import { Doughnut } from "react-chartjs-2";
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js";
import { STATUS_HEX } from "@/lib/status";
import type { CountMap, Status } from "@/lib/types";
import { STATUS_ORDER } from "@/lib/types";

ChartJS.register(ArcElement, Tooltip, Legend);

export function StatusChart({ totals }: { totals: CountMap }) {
  const entries = STATUS_ORDER.filter((s) => (totals[s] ?? 0) > 0);
  const hasData = entries.length > 0;

  const data = {
    labels: entries,
    datasets: [
      {
        data: entries.map((s) => totals[s] ?? 0),
        backgroundColor: entries.map((s) => STATUS_HEX[s as Status]),
        borderColor: "#0f172a",
        borderWidth: 2,
        hoverOffset: 6,
      },
    ],
  };

  if (!hasData) {
    return (
      <div className="flex h-[220px] items-center justify-center text-sm text-muted-foreground font-mono">
        no data yet — run a scrape to populate the pipeline
      </div>
    );
  }

  return (
    <div className="h-[220px]">
      <Doughnut
        data={data}
        options={{
          maintainAspectRatio: false,
          cutout: "68%",
          plugins: {
            legend: {
              position: "right",
              labels: {
                color: "#94a3b8",
                font: { family: "var(--font-fira-code)", size: 11 },
                usePointStyle: true,
                pointStyle: "circle",
                boxWidth: 8,
                boxHeight: 8,
                padding: 12,
              },
            },
            tooltip: {
              backgroundColor: "#0f172a",
              borderColor: "#1e293b",
              borderWidth: 1,
              titleColor: "#f8fafc",
              bodyColor: "#94a3b8",
              padding: 10,
              titleFont: { family: "var(--font-fira-sans)" },
              bodyFont: { family: "var(--font-fira-code)" },
            },
          },
        }}
      />
    </div>
  );
}

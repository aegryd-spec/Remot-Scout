import type { Status, WorkMode } from "./types";

export const STATUS_HEX: Record<Status, string> = {
  new: "#94a3b8",
  queued: "#60a5fa",
  applied: "#34d399",
  interview: "#fbbf24",
  offer: "#22c55e",
  rejected: "#f87171",
  skipped: "#64748b",
};

export const STATUS_BADGE: Record<Status, string> = {
  new: "bg-slate-500/10 text-slate-300 border-slate-500/30",
  queued: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  applied: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  interview: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  offer: "bg-green-500/10 text-green-400 border-green-500/30",
  rejected: "bg-red-500/10 text-red-400 border-red-500/30",
  skipped: "bg-slate-600/10 text-slate-400 border-slate-600/30",
};

export const WORK_MODE_HEX: Record<WorkMode, string> = {
  remote: "#34d399",
  hybrid: "#fbbf24",
  onsite: "#60a5fa",
};

export const WORK_MODE_BADGE: Record<WorkMode, string> = {
  remote: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  hybrid: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  onsite: "bg-blue-500/10 text-blue-400 border-blue-500/30",
};

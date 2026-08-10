import type {
  Application,
  ActionState,
  ConfigInfo,
  JobDetail,
  Summary,
  Status,
} from "./types";

const API_PORT = process.env.NEXT_PUBLIC_API_PORT;

// Three ways the API can be reached, checked in order:
//  1. NEXT_PUBLIC_API_URL set explicitly     -> use it verbatim (self-hosted
//     production build, where frontend/API are separate services)
//  2. NEXT_PUBLIC_API_PORT set, no URL       -> same host as the page, that
//     port (local dev against the standalone Flask dev server)
//  3. Neither set                            -> same-origin relative path
//     ("/api/..."), correct for Vercel, where frontend/api/index.py serves
//     the API from the same domain as the Next.js app.
function resolveBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (API_PORT && typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:${API_PORT}`;
  }
  if (API_PORT) return `http://127.0.0.1:${API_PORT}`;
  return "";
}

const BASE = resolveBase();

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    /* empty body */
  }
  if (!res.ok) {
    const msg =
      data && typeof data === "object" && "error" in data
        ? String((data as { error: unknown }).error)
        : `HTTP ${res.status}`;
    throw new ApiError(msg, res.status);
  }
  return data as T;
}

export const fetcher = <T,>(path: string) => request<T>(path);

export function getSummary() {
  return request<Summary>("/api/summary");
}

export interface ApplicationFilters {
  status?: string;
  country?: string;
  domain?: string;
  profile?: string;
  work_mode?: string;
  visa_sponsorship?: boolean;
  relocation_bonus?: boolean;
}

export function applicationsKey(filters: ApplicationFilters): string {
  const params = new URLSearchParams();
  if (filters.status) params.set("status", filters.status);
  if (filters.country) params.set("country", filters.country);
  if (filters.domain) params.set("domain", filters.domain);
  if (filters.profile) params.set("profile", filters.profile);
  if (filters.work_mode) params.set("work_mode", filters.work_mode);
  if (filters.visa_sponsorship) params.set("visa_sponsorship", "1");
  if (filters.relocation_bonus) params.set("relocation_bonus", "1");
  const qs = params.toString();
  return `/api/applications${qs ? `?${qs}` : ""}`;
}

export function getApplications(filters: ApplicationFilters) {
  return request<Application[]>(applicationsKey(filters));
}

export function getJob(jobId: string) {
  return request<JobDetail>(`/api/jobs/${jobId}`);
}

export function getConfig() {
  return request<ConfigInfo>("/api/config");
}

export function applyJob(jobId: string, notes?: string) {
  return request<{ ok: true }>(`/api/applications/${jobId}/apply`, {
    method: "POST",
    body: JSON.stringify({ notes: notes || null }),
  });
}

export function setJobStatus(jobId: string, status: Status, notes?: string) {
  return request<{ ok: true }>(`/api/applications/${jobId}/status`, {
    method: "POST",
    body: JSON.stringify({ status, notes: notes || null }),
  });
}

export function getActionStatus() {
  return request<ActionState>("/api/actions/status");
}

export function startAction(
  kind: "scrape" | "run" | "queue",
  opts?: { country?: string; domain?: string; limit?: number }
) {
  // On the self-hosted deployment this resolves immediately with just
  // {started: true} (the scrape runs in a background thread). On Vercel
  // there's no background thread to hand off to, so the endpoint runs the
  // action to completion and the response includes the finished ActionState
  // fields too — action-bar.tsx uses that to show a toast right away
  // instead of relying solely on polling.
  return request<{ started: true } & Partial<ActionState>>(`/api/actions/${kind}`, {
    method: "POST",
    body: JSON.stringify(opts ?? {}),
  });
}

export { ApiError };

import type {
  Application,
  ActionState,
  ConfigInfo,
  JobDetail,
  Summary,
  Status,
} from "./types";

const API_PORT = process.env.NEXT_PUBLIC_API_PORT ?? "5000";

// If NEXT_PUBLIC_API_URL is set, use it verbatim. Otherwise, derive the API
// origin from whatever host the browser used to reach this page — so the
// same build works whether it's opened via localhost, a LAN IP, or a VPN
// interface, as long as the backend is bound to 0.0.0.0 on API_PORT.
function resolveBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:${API_PORT}`;
  }
  return `http://127.0.0.1:${API_PORT}`;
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
}

export function applicationsKey(filters: ApplicationFilters): string {
  const params = new URLSearchParams();
  if (filters.status) params.set("status", filters.status);
  if (filters.country) params.set("country", filters.country);
  if (filters.domain) params.set("domain", filters.domain);
  if (filters.profile) params.set("profile", filters.profile);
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
  return request<{ started: true }>(`/api/actions/${kind}`, {
    method: "POST",
    body: JSON.stringify(opts ?? {}),
  });
}

export { ApiError };

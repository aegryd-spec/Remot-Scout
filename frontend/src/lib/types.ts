export type Status =
  | "new"
  | "queued"
  | "applied"
  | "interview"
  | "offer"
  | "rejected"
  | "skipped";

export const STATUS_ORDER: Status[] = [
  "new",
  "queued",
  "applied",
  "interview",
  "offer",
  "rejected",
  "skipped",
];

export type WorkMode = "remote" | "hybrid" | "onsite";

export const WORK_MODE_ORDER: WorkMode[] = ["remote", "hybrid", "onsite"];

export type CountMap = Record<string, number>;

export interface Summary {
  totals: CountMap;
  by_country: Record<string, CountMap>;
  by_domain: Record<string, CountMap>;
  by_work_mode: Record<string, CountMap>;
  applied_today: number;
  statuses: Status[];
  work_modes: WorkMode[];
  domains: string[];
  countries: string[];
  profiles: string[];
}

export interface Application {
  job_id: string;
  status: Status;
  profile: string;
  country: string;
  domain: string;
  applied_date: string | null;
  queued_date: string | null;
  notes: string | null;
  title: string;
  company: string;
  url: string;
  best_score: number;
  source: string;
  domains: string;
  work_mode: WorkMode;
  visa_sponsorship: 0 | 1;
  relocation_bonus: 0 | 1;
}

export interface ProfileScore {
  score: number;
  label: string;
  reasons: string[];
  disqualified: boolean;
}

export interface JobDetail extends Application {
  location: string;
  job_type: string;
  date: string;
  best_profile: string;
  first_seen: string;
  scores: Record<string, ProfileScore>;
}

export interface ActionState {
  running: boolean;
  action: "scrape" | "run" | "queue" | null;
  started_at: string | null;
  finished_at: string | null;
  result: { scraped?: number; new?: number; queued?: number } | null;
  error: string | null;
}

export interface ConfigProfile {
  label: string;
  domain: string;
  experience_years: number;
  strong_keywords: string[];
  support_keywords: string[];
  exclude_keywords: string[];
}

export interface ConfigInfo {
  settings: {
    daily_target_per_profile: number;
    min_score: number;
    dedupe: boolean;
  };
  geo: {
    target_countries: string[];
    include_remote_worldwide: boolean;
  };
  work: {
    modes: WorkMode[];
    require_visa_sponsorship: boolean;
    require_relocation_bonus: boolean;
  };
  search: Record<string, string[]>;
  sources: Record<string, { enabled: boolean }>;
  profiles: Record<string, ConfigProfile>;
}

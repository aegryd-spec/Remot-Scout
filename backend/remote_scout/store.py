"""
SQLite store: persists scraped jobs and tracks applications across runs, with
country AND domain dimensions for country-wise / domain-wise tracking.

  jobs          — every scraped job (deduped), scored, country + domain tagged
  applications  — one row per job carrying its status:
                  new -> queued -> applied -> interview -> offer / rejected
                  (or 'skipped')

`domains` on a job is a delimited string "|Blockchain|Cyber Security|" holding
every domain the job qualified for, so a role can be filtered under more than
one domain. `domain` is the primary (best-match) domain, used for clean stats.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

STATUSES = ["new", "queued", "applied", "interview", "offer", "rejected", "skipped"]


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _domains_str(domains) -> str:
    if not domains:
        return "||"
    return "|" + "|".join(domains) + "|"


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    _init(conn)
    _migrate(conn)
    _init_indexes(conn)
    return conn


def _init(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            source TEXT, title TEXT, company TEXT, url TEXT,
            location TEXT, country TEXT, job_type TEXT, tags TEXT,
            description TEXT, date TEXT,
            best_profile TEXT, best_score INTEGER,
            domain TEXT, domains TEXT,
            scores_json TEXT, first_seen TEXT
        );
        CREATE TABLE IF NOT EXISTS applications (
            job_id TEXT PRIMARY KEY,
            status TEXT DEFAULT 'new',
            profile TEXT, country TEXT, domain TEXT,
            queued_date TEXT, applied_date TEXT,
            updated_at TEXT, notes TEXT,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        );
        """
    )
    conn.commit()


def _init_indexes(conn):
    # Run after _migrate() so domain columns exist on pre-existing DBs.
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_app_status ON applications(status);
        CREATE INDEX IF NOT EXISTS idx_app_country ON applications(country);
        CREATE INDEX IF NOT EXISTS idx_app_domain ON applications(domain);
        CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(best_score);
        """
    )
    conn.commit()


def _migrate(conn):
    """Add domain columns to DBs created before domain support existed."""
    def cols(table):
        return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
    jcols = cols("jobs")
    if "domain" not in jcols:
        conn.execute("ALTER TABLE jobs ADD COLUMN domain TEXT")
    if "domains" not in jcols:
        conn.execute("ALTER TABLE jobs ADD COLUMN domains TEXT")
    if "domain" not in cols("applications"):
        conn.execute("ALTER TABLE applications ADD COLUMN domain TEXT")
    conn.commit()


def upsert_jobs(conn, jobs) -> int:
    new = 0
    for j in jobs:
        doms = _domains_str(j.get("domains"))
        if conn.execute("SELECT 1 FROM jobs WHERE id=?", (j["id"],)).fetchone():
            conn.execute(
                "UPDATE jobs SET best_profile=?, best_score=?, scores_json=?, "
                "country=?, domain=?, domains=? WHERE id=?",
                (j.get("best_profile"), j.get("best_score"), json.dumps(j.get("scores", {})),
                 j.get("country"), j.get("domain"), doms, j["id"]),
            )
            continue
        conn.execute(
            """INSERT INTO jobs
               (id, source, title, company, url, location, country, job_type,
                tags, description, date, best_profile, best_score, domain, domains,
                scores_json, first_seen)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (j["id"], j.get("source"), j.get("title"), j.get("company"), j.get("url"),
             j.get("location"), j.get("country"), j.get("job_type"),
             json.dumps(j.get("tags", [])), j.get("description"), j.get("date"),
             j.get("best_profile"), j.get("best_score"), j.get("domain"), doms,
             json.dumps(j.get("scores", {})), _now()),
        )
        conn.execute(
            """INSERT OR IGNORE INTO applications
               (job_id, status, profile, country, domain, updated_at)
               VALUES (?, 'new', ?, ?, ?, ?)""",
            (j["id"], j.get("best_profile"), j.get("country"), j.get("domain"), _now()),
        )
        new += 1
    conn.commit()
    return new


def daily_queue(conn, per_profile_target, profiles, country=None, domain=None):
    """Top fresh jobs per profile, marked 'queued'. Optional country/domain filter."""
    out = []
    for prof in profiles:
        sql = ("""SELECT j.* FROM jobs j JOIN applications a ON a.job_id=j.id
                  WHERE a.status='new' AND j.best_profile=?""")
        params = [prof]
        if country:
            sql += " AND j.country=?"; params.append(country)
        if domain:
            sql += " AND j.domains LIKE ?"; params.append(f"%|{domain}|%")
        sql += " ORDER BY j.best_score DESC LIMIT ?"; params.append(per_profile_target)
        for r in conn.execute(sql, params).fetchall():
            conn.execute(
                "UPDATE applications SET status='queued', queued_date=?, updated_at=? WHERE job_id=?",
                (_today(), _now(), r["id"]),
            )
            out.append(dict(r))
    conn.commit()
    return out


def set_status(conn, job_id, status, notes=None) -> bool:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    if not conn.execute("SELECT 1 FROM applications WHERE job_id=?", (job_id,)).fetchone():
        return False
    applied = _today() if status == "applied" else None
    if applied:
        conn.execute("UPDATE applications SET status=?, applied_date=?, updated_at=?, "
                     "notes=COALESCE(?,notes) WHERE job_id=?",
                     (status, applied, _now(), notes, job_id))
    else:
        conn.execute("UPDATE applications SET status=?, updated_at=?, "
                     "notes=COALESCE(?,notes) WHERE job_id=?",
                     (status, _now(), notes, job_id))
    conn.commit()
    return True


def stats_by_country(conn):
    rows = conn.execute(
        "SELECT country, status, COUNT(*) c FROM applications GROUP BY country, status"
    ).fetchall()
    out = {}
    for r in rows:
        out.setdefault(r["country"] or "Unknown", {})[r["status"]] = r["c"]
    return out


def stats_by_domain(conn):
    rows = conn.execute(
        "SELECT domain, status, COUNT(*) c FROM applications GROUP BY domain, status"
    ).fetchall()
    out = {}
    for r in rows:
        out.setdefault(r["domain"] or "Unknown", {})[r["status"]] = r["c"]
    return out


def status_totals(conn):
    return {r["status"]: r["c"] for r in conn.execute(
        "SELECT status, COUNT(*) c FROM applications GROUP BY status")}


def applied_today(conn):
    return conn.execute("SELECT COUNT(*) c FROM applications WHERE applied_date=?",
                        (_today(),)).fetchone()["c"]


def get_job(conn, job_id):
    """Full detail for one job: application state + scoring breakdown per
    profile (the `reasons` list has always been stored in scores_json but
    was never surfaced in any UI)."""
    row = conn.execute(
        """SELECT a.job_id, a.status, a.profile, a.country, a.domain, a.applied_date,
                  a.queued_date, a.notes, j.title, j.company, j.url, j.location,
                  j.job_type, j.source, j.date, j.best_profile, j.best_score,
                  j.domains, j.scores_json, j.first_seen
           FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.job_id=?""",
        (job_id,),
    ).fetchone()
    if not row:
        return None
    out = dict(row)
    out["scores"] = json.loads(out.pop("scores_json") or "{}")
    return out


def list_applications(conn, status=None, country=None, profile=None, domain=None):
    sql = ("""SELECT a.job_id, a.status, a.profile, a.country, a.domain, a.applied_date,
                     a.queued_date, a.notes, j.title, j.company, j.url,
                     j.best_score, j.source, j.domains
              FROM applications a JOIN jobs j ON j.id=a.job_id WHERE 1=1""")
    params = []
    if status:
        sql += " AND a.status=?"; params.append(status)
    if country:
        sql += " AND a.country=?"; params.append(country)
    if profile:
        sql += " AND a.profile=?"; params.append(profile)
    if domain:
        sql += " AND j.domains LIKE ?"; params.append(f"%|{domain}|%")
    sql += " ORDER BY j.best_score DESC"
    return [dict(r) for r in conn.execute(sql, params).fetchall()]

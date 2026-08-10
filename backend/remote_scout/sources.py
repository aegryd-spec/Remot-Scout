"""
Source adapters.

Each fetcher hits one free public API / RSS feed and returns jobs normalized
to a common dict schema (see below). Fetchers receive a context object `ctx`
carrying the timeout, per-source limit, the search terms to push to
search-capable boards, and the target country codes for country-wise sources.

Common schema:
    id, source, title, company, url, location, job_type, tags[], description, date

Every fetcher is defensive: network/parse errors are caught upstream so one
dead source never kills the run.
"""
from __future__ import annotations

import hashlib
import html
import logging
import re
from dataclasses import dataclass, field
from typing import Any

import requests

try:
    import feedparser
except ImportError:
    feedparser = None

log = logging.getLogger("remote_scout.sources")

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


@dataclass
class Ctx:
    timeout: int = 20
    limit: int = 400
    searches: list = field(default_factory=list)   # flattened keyword list
    countries: list = field(default_factory=list)   # ISO codes e.g. ["in","gb"]


def _clean(text: Any) -> str:
    if not text:
        return ""
    text = _TAG_RE.sub(" ", str(text))
    text = html.unescape(text)
    return _WS_RE.sub(" ", text).strip()


def _mk_id(source: str, title: str, company: str) -> str:
    key = f"{source}|{title}|{company}".lower()
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def _get(url, session, timeout, **kw):
    r = session.get(url, timeout=timeout, **kw)
    r.raise_for_status()
    return r


# ---- no-key sources -------------------------------------------------------- #
def fetch_remotive(session, cfg, ctx) -> list[dict]:
    out, seen = [], set()
    # If we have search terms, query each; else pull the full board once.
    queries = ctx.searches[:6] or [None]
    for q in queries:
        url = "https://remotive.com/api/remote-jobs"
        if q:
            url += f"?search={requests.utils.quote(q)}"
        for j in _get(url, session, ctx.timeout).json().get("jobs", []):
            i = _mk_id("remotive", j.get("title", ""), j.get("company_name", ""))
            if i in seen:
                continue
            seen.add(i)
            out.append({
                "id": i, "source": "remotive", "title": _clean(j.get("title")),
                "company": _clean(j.get("company_name")), "url": j.get("url", ""),
                "location": _clean(j.get("candidate_required_location")),
                "job_type": _clean(j.get("job_type")),
                "tags": [_clean(t) for t in (j.get("tags") or [])],
                "description": _clean(j.get("description")),
                "date": j.get("publication_date", ""),
            })
            if len(out) >= ctx.limit:
                return out
    return out


def fetch_remoteok(session, cfg, ctx) -> list[dict]:
    data = _get("https://remoteok.com/api", session, ctx.timeout).json()
    out = []
    for j in data:
        if not isinstance(j, dict) or "position" not in j:
            continue
        out.append({
            "id": _mk_id("remoteok", j.get("position", ""), j.get("company", "")),
            "source": "remoteok", "title": _clean(j.get("position")),
            "company": _clean(j.get("company")), "url": j.get("url", ""),
            "location": _clean(j.get("location")) or "Remote", "job_type": "",
            "tags": [_clean(t) for t in (j.get("tags") or [])],
            "description": _clean(j.get("description")), "date": j.get("date", ""),
        })
        if len(out) >= ctx.limit:
            break
    return out


def fetch_arbeitnow(session, cfg, ctx) -> list[dict]:
    base = "https://www.arbeitnow.com/api/job-board-api"
    out = []
    for page in range(1, int(cfg.get("pages", 3)) + 1):
        rows = _get(f"{base}?page={page}", session, ctx.timeout).json().get("data", [])
        if not rows:
            break
        for j in rows:
            out.append({
                "id": _mk_id("arbeitnow", j.get("title", ""), j.get("company_name", "")),
                "source": "arbeitnow", "title": _clean(j.get("title")),
                "company": _clean(j.get("company_name")), "url": j.get("url", ""),
                "location": _clean(j.get("location")) or ("Remote" if j.get("remote") else ""),
                "job_type": ", ".join(j.get("job_types") or []),
                "tags": [_clean(t) for t in (j.get("tags") or [])],
                "description": _clean(j.get("description")),
                "date": str(j.get("created_at", "")),
            })
            if len(out) >= ctx.limit:
                return out
    return out


def fetch_jobicy(session, cfg, ctx) -> list[dict]:
    """
    Jobicy's `geo` filter takes a fixed slug (e.g. "japan", "usa", "uk"),
    NOT an ISO country code — passing raw ISO codes ("in", "de") 400s and
    silently drops the whole source. Map our target countries to the
    slugs Jobicy actually supports (GET ?get=locations confirms the set;
    ~40 countries incl. Japan) and always add one unfiltered call so
    Worldwide/remote-anywhere postings and unmapped countries still show up.
    """
    from .geo import JOBICY_SLUGS
    count = min(int(cfg.get("count", 100)), ctx.limit)
    slugs = sorted({JOBICY_SLUGS[c] for c in ctx.countries if c in JOBICY_SLUGS})
    geos = slugs + [None]  # None = no geo filter (worldwide + fallback)
    out, seen = [], set()
    for geo in geos:
        url = f"https://jobicy.com/api/v2/remote-jobs?count={count}"
        if geo:
            url += f"&geo={geo}"
        try:
            jobs = _get(url, session, ctx.timeout).json().get("jobs", [])
        except Exception as e:  # noqa: BLE001
            log.warning("jobicy geo=%s failed: %s", geo, e)
            continue
        for j in jobs:
            i = _mk_id("jobicy", j.get("jobTitle", ""), j.get("companyName", ""))
            if i in seen:
                continue
            seen.add(i)
            jt = j.get("jobType")
            out.append({
                "id": i, "source": "jobicy", "title": _clean(j.get("jobTitle")),
                "company": _clean(j.get("companyName")), "url": j.get("url", ""),
                "location": _clean(j.get("jobGeo")) or "Anywhere",
                "job_type": ", ".join(jt) if isinstance(jt, list) else _clean(jt),
                "tags": j.get("jobIndustry") if isinstance(j.get("jobIndustry"), list) else [],
                "description": _clean(j.get("jobExcerpt") or j.get("jobDescription")),
                "date": j.get("pubDate", ""),
            })
            if len(out) >= ctx.limit:
                return out
    return out


def fetch_himalayas(session, cfg, ctx) -> list[dict]:
    lim = min(int(cfg.get("limit", 200)), ctx.limit)
    url = f"https://himalayas.app/jobs/api?limit={lim}"
    data = _get(url, session, ctx.timeout).json()
    out = []
    for j in data.get("jobs", []):
        loc = j.get("locationRestrictions") or []
        out.append({
            "id": _mk_id("himalayas", j.get("title", ""), j.get("companyName", "")),
            "source": "himalayas", "title": _clean(j.get("title")),
            "company": _clean(j.get("companyName")),
            "url": j.get("applicationLink") or j.get("url", ""),
            "location": ", ".join(loc) if isinstance(loc, list) else _clean(loc) or "Remote",
            "job_type": _clean(j.get("employmentType")),
            "tags": j.get("categories") if isinstance(j.get("categories"), list) else [],
            "description": _clean(j.get("description") or j.get("excerpt")),
            "date": str(j.get("pubDate", "")),
        })
        if len(out) >= ctx.limit:
            break
    return out


def fetch_themuse(session, cfg, ctx) -> list[dict]:
    """The Muse: no key. `location` filter -> country-wise pulls."""
    from .geo import ISO
    locs = [ISO.get(c, c) for c in ctx.countries] or [None]
    out, seen = [], set()
    pages = int(cfg.get("pages", 3))
    for loc in locs:
        for page in range(pages):
            url = f"https://www.themuse.com/api/public/jobs?page={page}"
            if loc:
                url += f"&location={requests.utils.quote(loc)}"
            try:
                results = _get(url, session, ctx.timeout).json().get("results", [])
            except Exception:
                break
            if not results:
                break
            for j in results:
                comp = (j.get("company") or {}).get("name", "")
                i = _mk_id("themuse", j.get("name", ""), comp)
                if i in seen:
                    continue
                seen.add(i)
                jlocs = [l.get("name") for l in (j.get("locations") or [])]
                out.append({
                    "id": i, "source": "themuse", "title": _clean(j.get("name")),
                    "company": _clean(comp),
                    "url": (j.get("refs") or {}).get("landing_page", ""),
                    "location": ", ".join(jlocs) or "Flexible",
                    "job_type": _clean(j.get("type")),
                    "tags": [c.get("name") for c in (j.get("categories") or [])],
                    "description": _clean(j.get("contents")),
                    "date": j.get("publication_date", ""),
                })
                if len(out) >= ctx.limit:
                    return out
    return out


# ---- key-required sources (country-wise depth) ----------------------------- #
def fetch_adzuna(session, cfg, ctx) -> list[dict]:
    """
    Adzuna has explicit per-country endpoints -> the best country-wise source.
    Free keys: https://developer.adzuna.com  (set app_id/app_key in config).
    Supported countries include: in, gb, us, au, ca, de, sg, nl, fr, ...
    """
    app_id, app_key = cfg.get("app_id"), cfg.get("app_key")
    if not app_id or not app_key:
        log.warning("adzuna enabled but app_id/app_key missing; skipping")
        return []
    rpp = int(cfg.get("results_per_country", 50))
    terms = ctx.searches[:5] or [""]
    countries = ctx.countries or ["gb"]
    out, seen = [], set()
    for country in countries:
        for term in terms:
            url = (f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
                   f"?app_id={app_id}&app_key={app_key}&results_per_page={rpp}"
                   f"&what={requests.utils.quote(term)}&content-type=application/json")
            try:
                results = _get(url, session, ctx.timeout).json().get("results", [])
            except Exception as e:  # noqa: BLE001
                log.warning("adzuna %s/%s failed: %s", country, term, e)
                continue
            for j in results:
                comp = (j.get("company") or {}).get("display_name", "")
                i = _mk_id("adzuna", j.get("title", ""), comp)
                if i in seen:
                    continue
                seen.add(i)
                out.append({
                    "id": i, "source": "adzuna", "title": _clean(j.get("title")),
                    "company": _clean(comp), "url": j.get("redirect_url", ""),
                    "location": _clean((j.get("location") or {}).get("display_name"))
                                or country.upper(),
                    "job_type": _clean(j.get("contract_time")),
                    "tags": [(j.get("category") or {}).get("label", "")],
                    "description": _clean(j.get("description")),
                    "date": j.get("created", ""),
                })
                if len(out) >= ctx.limit:
                    return out
    return out


def fetch_jooble(session, cfg, ctx) -> list[dict]:
    """
    Jooble aggregates many countries (incl. UAE, Qatar, etc.).
    Free key: https://jooble.org/api/about  (POST to /api/{key}).
    """
    from .geo import ISO
    key = cfg.get("api_key")
    if not key:
        log.warning("jooble enabled but api_key missing; skipping")
        return []
    n = int(cfg.get("results", 50))
    terms = ctx.searches[:5] or [""]
    locs = [ISO.get(c, c) for c in ctx.countries] or [""]
    out, seen = [], set()
    for loc in locs:
        for term in terms:
            try:
                r = session.post(f"https://jooble.org/api/{key}",
                                 json={"keywords": term, "location": loc},
                                 timeout=ctx.timeout)
                r.raise_for_status()
                jobs = r.json().get("jobs", [])[:n]
            except Exception as e:  # noqa: BLE001
                log.warning("jooble %s/%s failed: %s", loc, term, e)
                continue
            for j in jobs:
                i = _mk_id("jooble", j.get("title", ""), j.get("company", ""))
                if i in seen:
                    continue
                seen.add(i)
                out.append({
                    "id": i, "source": "jooble", "title": _clean(j.get("title")),
                    "company": _clean(j.get("company")), "url": j.get("link", ""),
                    "location": _clean(j.get("location")) or loc,
                    "job_type": _clean(j.get("type")),
                    "tags": [], "description": _clean(j.get("snippet")),
                    "date": j.get("updated", ""),
                })
                if len(out) >= ctx.limit:
                    return out
    return out


def fetch_weworkremotely(session, cfg, ctx) -> list[dict]:
    if feedparser is None:
        log.warning("feedparser not installed; skipping weworkremotely")
        return []
    out = []
    for feed_url in cfg.get("feeds", []):
        try:
            raw = _get(feed_url, session, ctx.timeout).content
        except Exception as e:  # noqa: BLE001
            log.warning("wwr feed failed %s: %s", feed_url, e)
            continue
        for entry in feedparser.parse(raw).entries:
            title = _clean(entry.get("title"))
            company, _, jobtitle = title.partition(":")
            jobtitle = jobtitle.strip() or title
            out.append({
                "id": _mk_id("weworkremotely", jobtitle, company),
                "source": "weworkremotely", "title": jobtitle,
                "company": company.strip(), "url": entry.get("link", ""),
                "location": _clean(entry.get("region")) or "Remote",
                "job_type": _clean(entry.get("type")),
                "tags": [t.get("term") for t in entry.get("tags", []) if t.get("term")],
                "description": _clean(entry.get("summary")), "date": entry.get("published", ""),
            })
            if len(out) >= ctx.limit:
                break
    return out


def fetch_eures(session, cfg, ctx) -> list[dict]:
    """
    EURES (europa.eu) — the EU's official job mobility portal. No key
    needed. Unlike the remote-first boards above, EURES lists ordinary
    on-site/hybrid vacancies too, which is the only realistic way to get
    real country-wise depth for EU markets (incl. Luxembourg) instead of
    just the "remote" slice of them.
    """
    import uuid
    from .geo import EURES_COUNTRIES

    codes = sorted({c.upper() for c in ctx.countries if c in EURES_COUNTRIES})
    if not codes:
        return []
    rpp = min(int(cfg.get("results_per_country", 50)), ctx.limit)
    url = "https://europa.eu/eures/api/jv-searchengine/public/jv-search/search"
    out, seen = [], set()
    for code in codes:
        payload = {
            "resultsPerPage": rpp, "page": 1, "sortSearch": "MOST_RECENT",
            "keywords": [], "sessionId": str(uuid.uuid4()), "requestLanguage": "en",
            "locationCodes": [code],
        }
        try:
            r = session.post(url, json=payload, timeout=ctx.timeout,
                             headers={"Content-Type": "application/json"})
            r.raise_for_status()
            jvs = r.json().get("jvs", [])
        except Exception as e:  # noqa: BLE001
            log.warning("eures %s failed: %s", code, e)
            continue
        for j in jvs:
            comp = (j.get("employer") or {}).get("name", "")
            i = _mk_id("eures", j.get("title", ""), comp)
            if i in seen:
                continue
            seen.add(i)
            from .geo import country_code_name
            out.append({
                "id": i, "source": "eures", "title": _clean(j.get("title")),
                "company": _clean(comp),
                "url": f"https://europa.eu/eures/portal/jv-se/jv-details/{j.get('id','')}?lang=en",
                "location": country_code_name(code),
                "job_type": _clean(j.get("positionOfferingCode")),
                "tags": [], "description": _clean(j.get("description")),
                "date": str(j.get("creationDate", "")),
            })
            if len(out) >= ctx.limit:
                return out
    return out


def fetch_workingnomads(session, cfg, ctx) -> list[dict]:
    """WorkingNomads — no key, flat JSON list of remote jobs."""
    url = "https://www.workingnomads.com/api/exposed_jobs/"
    out = []
    try:
        data = _get(url, session, ctx.timeout).json()
    except Exception as e:  # noqa: BLE001
        log.warning("workingnomads failed: %s", e)
        return out
    for j in data:
        if not isinstance(j, dict):
            continue
        tags = j.get("tags")
        out.append({
            "id": _mk_id("workingnomads", j.get("title", ""), j.get("company_name", "")),
            "source": "workingnomads", "title": _clean(j.get("title")),
            "company": _clean(j.get("company_name")), "url": j.get("url", ""),
            "location": _clean(j.get("location")) or "Remote",
            "job_type": _clean(j.get("category_name")),
            "tags": [t.strip() for t in tags.split(",")] if isinstance(tags, str) else [],
            "description": _clean(j.get("description")),
            "date": j.get("pub_date", ""),
        })
        if len(out) >= ctx.limit:
            break
    return out


FETCHERS = {
    "remotive": fetch_remotive,
    "remoteok": fetch_remoteok,
    "arbeitnow": fetch_arbeitnow,
    "jobicy": fetch_jobicy,
    "himalayas": fetch_himalayas,
    "themuse": fetch_themuse,
    "adzuna": fetch_adzuna,
    "jooble": fetch_jooble,
    "weworkremotely": fetch_weworkremotely,
    "eures": fetch_eures,
    "workingnomads": fetch_workingnomads,
}

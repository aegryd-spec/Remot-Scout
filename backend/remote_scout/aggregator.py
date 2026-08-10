"""
Orchestration: fetch every enabled source (with search terms + target
countries), tag each job with a country, dedupe, score against all profiles,
filter by min_score, return ranked results.
"""
from __future__ import annotations

import logging

import requests

from . import sources
from .enrich import enrich
from .geo import normalize_country
from .matcher import score_job

log = logging.getLogger("remote_scout.aggregator")


def _norm_key(job: dict) -> str:
    return f"{job.get('title','').strip().lower()}::{job.get('company','').strip().lower()}"


def _build_ctx(config) -> sources.Ctx:
    s = config.get("settings", {})
    # flatten all profile search terms into one deduped list
    searches, seen = [], set()
    for terms in (config.get("search", {}) or {}).values():
        for t in terms:
            if t.lower() not in seen:
                seen.add(t.lower())
                searches.append(t)
    countries = (config.get("geo", {}) or {}).get("target_countries", [])
    return sources.Ctx(
        timeout=int(s.get("request_timeout", 20)),
        limit=int(s.get("per_source_limit", 400)),
        searches=searches,
        countries=countries,
    )


def fetch_all(config: dict) -> list[dict]:
    ctx = _build_ctx(config)
    session = requests.Session()
    session.headers.update({
        "User-Agent": config.get("settings", {}).get("user_agent", "RemoteScout/1.0"),
        "Accept": "application/json",
    })
    all_jobs = []
    for name, scfg in config.get("sources", {}).items():
        if not scfg.get("enabled", False):
            continue
        fetcher = sources.FETCHERS.get(name)
        if not fetcher:
            log.warning("no fetcher for source '%s'", name)
            continue
        try:
            jobs = fetcher(session, scfg, ctx)
            log.info("source %-15s -> %d jobs", name, len(jobs))
            all_jobs.extend(jobs)
        except Exception as e:  # noqa: BLE001
            log.warning("source %-15s FAILED: %s", name, e)
    return all_jobs


def dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        k = _norm_key(j)
        if k in seen:
            continue
        seen.add(k)
        out.append(j)
    return out


def run(config: dict) -> list[dict]:
    settings = config.get("settings", {})
    profiles = config.get("profiles", {})
    min_score = int(settings.get("min_score", 6))
    geo_cfg = config.get("geo", {}) or {}
    keep_worldwide = geo_cfg.get("include_remote_worldwide", True)
    target = set(_build_ctx(config).countries)

    work_cfg = config.get("work", {}) or {}
    allowed_modes = set(work_cfg.get("modes", ["remote", "hybrid", "onsite"]))
    require_visa = bool(work_cfg.get("require_visa_sponsorship", False))
    require_relocation = bool(work_cfg.get("require_relocation_bonus", False))

    jobs = fetch_all(config)
    if settings.get("dedupe", True):
        before = len(jobs)
        jobs = dedupe(jobs)
        log.info("dedupe: %d -> %d", before, len(jobs))

    from .geo import ISO
    target_names = {ISO.get(c, c) for c in target}

    kept = []
    for job in jobs:
        job["country"] = normalize_country(job.get("location", ""))

        # country filter: keep target countries (+ optionally worldwide/remote)
        if target_names:
            in_target = job["country"] in target_names
            is_ww = job["country"] in ("Worldwide", "Europe (region)", "Unknown")
            if not in_target and not (keep_worldwide and is_ww):
                continue

        enrich(job)
        if job["work_mode"] not in allowed_modes:
            continue
        if require_visa and not job["visa_sponsorship"]:
            continue
        if require_relocation and not job["relocation_bonus"]:
            continue

        scored = score_job(job, profiles)
        best_profile, best = None, -1
        matched_domains = []
        job["scores"] = {}
        for pname, ps in scored.items():
            job["scores"][pname] = {
                "score": ps.score, "label": ps.label,
                "reasons": ps.reasons, "disqualified": ps.disqualified,
            }
            if not ps.disqualified and ps.score > best:
                best, best_profile = ps.score, pname
            # a job belongs to every domain whose persona clears min_score
            if not ps.disqualified and ps.score >= min_score:
                dom = profiles[pname].get("domain", pname)
                if dom not in matched_domains:
                    matched_domains.append(dom)
        job["best_score"] = best
        job["best_profile"] = best_profile
        job["domain"] = profiles.get(best_profile, {}).get("domain", best_profile) if best_profile else "Unknown"
        job["domains"] = matched_domains or ([job["domain"]] if best >= min_score else [])
        if best >= min_score:
            kept.append(job)

    kept.sort(key=lambda j: j["best_score"], reverse=True)
    log.info("kept %d / %d jobs (min_score=%d)", len(kept), len(jobs), min_score)
    return kept

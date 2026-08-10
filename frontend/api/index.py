"""
Remote Scout API — Vercel serverless entrypoint.

Same routes as backend/app.py (the self-hosted deployment), adapted for a
stateless serverless runtime:

  - No in-process background thread for scrape/queue actions — Vercel
    functions don't keep running after they respond, and a fresh
    invocation shares no memory with the last one. Actions run
    synchronously instead (Vercel Functions get up to 300s on every plan
    via Fluid Compute, comfortably more than a full scrape takes), with
    progress persisted to the `meta` table (remote_scout/store.py) so
    /api/actions/status reflects reality regardless of which invocation
    answers the request.
  - Storage is Turso (remote libsql) via TURSO_DATABASE_URL, since Vercel
    has no persistent disk between invocations — see remote_scout/db.py.
  - A dedicated /api/cron/scrape endpoint, called on a schedule by Vercel
    Cron (see ../vercel.json), replaces the systemd cron used by the
    self-hosted deployment. It's the only way this deployment updates
    itself, since the manual "Scrape now" button here is a synchronous,
    user-initiated version of the exact same call.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

# Vercel's Python loader imports this file via importlib without adding its
# own directory to sys.path first (unlike `python index.py` run directly),
# so the sibling `remote_scout` package 404s with ModuleNotFoundError unless
# we add it here explicitly.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yaml
from flask import Flask, jsonify, request
from flask_cors import CORS

from remote_scout import aggregator, store

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")
ACTION_META_KEY = "action_state"


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


STALE_AFTER_SECONDS = 600  # generous: real runs finish in ~4-5 minutes


def _fresh_action_state(conn) -> dict:
    """
    Reads the persisted action state, but treats a "running" flag as stale
    (and clears it) if it's been running for implausibly long. Vercel kills
    a function at its maxDuration with no chance to run our except/finally
    cleanup, so a run that hits that ceiling would otherwise leave `meta`
    stuck at running=true forever — permanently blocking every future run
    (see api_action_start's already-running check).
    """
    state = store.get_meta(conn, ACTION_META_KEY, default={
        "running": False, "action": None, "started_at": None,
        "finished_at": None, "result": None, "error": None,
    })
    if state.get("running") and state.get("started_at"):
        started = datetime.strptime(state["started_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - started).total_seconds()
        if age > STALE_AFTER_SECONDS:
            state = {**state, "running": False, "finished_at": _now_iso(),
                     "error": f"timed out or crashed (no update in {int(age)}s)"}
            store.set_meta(conn, ACTION_META_KEY, state)
    return state


def _db(config):
    return store.connect(config.get("storage", {}).get("db_path", "remote_scout.db"))


def _run_action(config, kind: str, country=None, domain=None, limit=None, work_mode=None) -> dict:
    """
    Runs scrape/queue/run to completion in this same invocation (no
    background thread — see module docstring) and persists the outcome to
    the meta table before returning it.
    """
    conn = _db(config)
    started_at = _now_iso()
    store.set_meta(conn, ACTION_META_KEY, {
        "running": True, "action": kind, "started_at": started_at,
        "finished_at": None, "result": None, "error": None,
    })
    try:
        summary = {}
        if kind in ("scrape", "run"):
            jobs = aggregator.run(config)
            summary["scraped"] = len(jobs)
            summary["new"] = store.upsert_jobs(conn, jobs)
        if kind in ("run", "queue"):
            per = int(limit or config.get("settings", {}).get("daily_target_per_profile", 10))
            profiles = list(config.get("profiles", {}))
            queue = store.daily_queue(conn, per, profiles, country=country, domain=domain,
                                      work_mode=work_mode)
            summary["queued"] = len(queue)
        state = {"running": False, "action": kind, "started_at": started_at,
                 "finished_at": _now_iso(), "result": summary, "error": None}
    except Exception as e:  # noqa: BLE001
        state = {"running": False, "action": kind, "started_at": started_at,
                 "finished_at": _now_iso(), "result": None,
                 "error": f"{type(e).__name__}: {e}"}
    store.set_meta(conn, ACTION_META_KEY, state)
    conn.close()
    return state


def create_app() -> Flask:
    config = load_config()
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    @app.get("/api/summary")
    def api_summary():
        conn = _db(config)
        by_country = store.stats_by_country(conn)
        data = {
            "totals": store.status_totals(conn),
            "by_country": by_country,
            "by_domain": store.stats_by_domain(conn),
            "by_work_mode": store.stats_by_work_mode(conn),
            "applied_today": store.applied_today(conn),
            "statuses": store.STATUSES,
            "work_modes": ["remote", "hybrid", "onsite"],
            "domains": sorted({p.get("domain", pname) for pname, p in config.get("profiles", {}).items()}),
            "countries": sorted(by_country.keys()),
            "profiles": list(config.get("profiles", {})),
        }
        conn.close()
        return jsonify(data)

    @app.get("/api/applications")
    def api_applications():
        conn = _db(config)
        apps = store.list_applications(
            conn,
            status=request.args.get("status") or None,
            country=request.args.get("country") or None,
            profile=request.args.get("profile") or None,
            domain=request.args.get("domain") or None,
            work_mode=request.args.get("work_mode") or None,
            visa_sponsorship=request.args.get("visa_sponsorship") == "1",
            relocation_bonus=request.args.get("relocation_bonus") == "1",
        )
        conn.close()
        return jsonify(apps)

    @app.get("/api/jobs/<job_id>")
    def api_job_detail(job_id):
        conn = _db(config)
        job = store.get_job(conn, job_id)
        conn.close()
        if not job:
            return jsonify({"error": "job id not found"}), 404
        return jsonify(job)

    @app.post("/api/applications/<job_id>/apply")
    def api_apply(job_id):
        body = request.get_json(silent=True) or {}
        conn = _db(config)
        ok = store.set_status(conn, job_id, "applied", body.get("notes"))
        conn.close()
        if not ok:
            return jsonify({"error": "job id not found"}), 404
        return jsonify({"ok": True})

    @app.post("/api/applications/<job_id>/status")
    def api_status(job_id):
        body = request.get_json(silent=True) or {}
        new_status = body.get("status")
        if new_status not in store.STATUSES:
            return jsonify({"error": f"status must be one of {store.STATUSES}"}), 400
        conn = _db(config)
        ok = store.set_status(conn, job_id, new_status, body.get("notes"))
        conn.close()
        if not ok:
            return jsonify({"error": "job id not found"}), 404
        return jsonify({"ok": True})

    @app.get("/api/config")
    def api_config():
        profiles = {}
        for name, p in config.get("profiles", {}).items():
            profiles[name] = {
                "label": p.get("label"),
                "domain": p.get("domain", name),
                "experience_years": p.get("experience_years"),
                "strong_keywords": p.get("strong_keywords", []),
                "support_keywords": p.get("support_keywords", []),
                "exclude_keywords": p.get("exclude_keywords", []),
            }
        sources = {
            name: {"enabled": bool(s.get("enabled"))}
            for name, s in config.get("sources", {}).items()
        }
        return jsonify({
            "settings": {
                "daily_target_per_profile": config.get("settings", {}).get("daily_target_per_profile"),
                "min_score": config.get("settings", {}).get("min_score"),
                "dedupe": config.get("settings", {}).get("dedupe"),
            },
            "geo": config.get("geo", {}),
            "work": config.get("work", {
                "modes": ["remote", "hybrid", "onsite"],
                "require_visa_sponsorship": False,
                "require_relocation_bonus": False,
            }),
            "search": config.get("search", {}),
            "sources": sources,
            "profiles": profiles,
        })

    @app.get("/api/actions/status")
    def api_action_status():
        conn = _db(config)
        state = _fresh_action_state(conn)
        conn.close()
        return jsonify(state)

    @app.post("/api/actions/<kind>")
    def api_action_start(kind):
        if kind not in ("scrape", "run", "queue"):
            return jsonify({"error": "unknown action"}), 404
        conn = _db(config)
        already = _fresh_action_state(conn)
        conn.close()
        if already.get("running"):
            return jsonify({"error": "an action is already running"}), 409

        body = request.get_json(silent=True) or {}
        # Runs to completion before responding — see _run_action docstring.
        state = _run_action(
            config, kind,
            country=body.get("country") or None,
            domain=body.get("domain") or None,
            limit=body.get("limit") or None,
            work_mode=body.get("work_mode") or None,
        )
        return jsonify({"started": True, **state})

    @app.post("/api/cron/scrape")
    def api_cron_scrape():
        # Vercel signs cron-triggered requests with this header when
        # CRON_SECRET is set — reject anything else so the (fairly
        # expensive) scrape can't be triggered by random traffic.
        secret = os.environ.get("CRON_SECRET")
        if secret and request.headers.get("Authorization") != f"Bearer {secret}":
            return jsonify({"error": "unauthorized"}), 401
        state = _run_action(config, "run")
        return jsonify(state)

    return app


app = create_app()

"""
Remote Scout API — pure JSON backend for the Next.js frontend.

Owns the scraping/matching/storage engine (remote_scout/) and exposes it
over HTTP. No HTML is rendered here; the frontend (../frontend) is a
separate Next.js app that talks to this API over CORS.

    python app.py [--host 127.0.0.1] [--port 5000]
"""
from __future__ import annotations

import argparse
import os
import threading
from datetime import datetime, timezone

import yaml
from flask import Flask, jsonify, request
from flask_cors import CORS

from remote_scout import aggregator, store

CONFIG_PATH = os.environ.get("REMOTE_SCOUT_CONFIG", "config.yaml")

_LOCK = threading.Lock()
_ACTION_STATE = {
    "running": False,
    "action": None,
    "started_at": None,
    "finished_at": None,
    "result": None,
    "error": None,
}


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _db(config):
    path = config.get("storage", {}).get("db_path", "remote_scout.db")
    return store.connect(path)


def _start_action(config, kind: str, country=None, domain=None, limit=None, work_mode=None) -> bool:
    with _LOCK:
        if _ACTION_STATE["running"]:
            return False
        _ACTION_STATE.update(running=True, action=kind, started_at=_now_iso(),
                              finished_at=None, result=None, error=None)

    def work():
        try:
            conn = _db(config)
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
            conn.close()
            with _LOCK:
                _ACTION_STATE.update(running=False, finished_at=_now_iso(), result=summary)
        except Exception as e:  # noqa: BLE001
            with _LOCK:
                _ACTION_STATE.update(running=False, finished_at=_now_iso(),
                                      error=f"{type(e).__name__}: {e}")

    threading.Thread(target=work, daemon=True).start()
    return True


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
            # country values in the DB are normalized names ("India", "United
            # States", ...), not the ISO codes used in config.geo.target_countries
            # — derive filter options from actual data, not the config.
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
        with _LOCK:
            return jsonify(dict(_ACTION_STATE))

    @app.post("/api/actions/<kind>")
    def api_action_start(kind):
        if kind not in ("scrape", "run", "queue"):
            return jsonify({"error": "unknown action"}), 404
        body = request.get_json(silent=True) or {}
        started = _start_action(
            config, kind,
            country=body.get("country") or None,
            domain=body.get("domain") or None,
            limit=body.get("limit") or None,
            work_mode=body.get("work_mode") or None,
        )
        if not started:
            return jsonify({"error": "an action is already running"}), 409
        return jsonify({"started": True})

    return app


# Module-level WSGI target for gunicorn (`gunicorn app:app`). Safe to import
# without side effects beyond loading config.yaml.
app = create_app()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    args = ap.parse_args()
    print(f"Remote Scout API -> http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, threaded=True)

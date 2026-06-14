"""
JSON API routes consumed by the dashboard's JavaScript.

Owner: Hamiz Ahmed Khan (Backend Infrastructure / Flask routing).

Endpoints (all under ``/api``):
    GET  /api/stats                  -> dashboard counters
    GET  /api/companies              -> list tracked companies
    POST /api/companies              -> add a company {name, url, category?}
    POST /api/companies/<id>/audit   -> run a live scan now
    POST /api/companies/<id>/backfill-> import a Wayback snapshot {timestamp?}
    GET  /api/companies/<id>/changes -> change history for one company
    GET  /api/changes                -> recent changes across all companies
"""
from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from app.database import get_connection, models
from app.scraper import ScraperUnavailable, WaybackError
from app.services import backfill_from_wayback, run_audit

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.get("/stats")
def stats():
    return jsonify(models.dashboard_stats(get_connection()))


@bp.get("/companies")
def get_companies():
    return jsonify(models.list_companies(get_connection()))


@bp.post("/companies")
def create_company():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    url = (data.get("url") or "").strip()
    if not name or not url:
        return jsonify({"error": "Both 'name' and 'url' are required."}), 400
    if not url.startswith(("http://", "https://")):
        return jsonify({"error": "'url' must start with http:// or https://"}), 400

    conn = get_connection()
    company_id = models.add_company(conn, name, url, data.get("category", "SaaS"))
    return jsonify(models.get_company(conn, company_id)), 201


@bp.post("/companies/<int:company_id>/audit")
def audit_company(company_id: int):
    conn = get_connection()
    key = current_app.config.get("GROQ_API_KEY")
    try:
        outcome = run_audit(conn, company_id, trigger="manual", groq_api_key=key)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    except ScraperUnavailable as exc:
        return jsonify({"error": str(exc), "kind": "scraper_unavailable"}), 503
    return jsonify({
        "snapshot_id": outcome.snapshot_id,
        "change_id": outcome.change_id,
        "has_changes": outcome.has_changes,
        "summary": outcome.summary,
        "used_ai": outcome.used_ai,
    })


@bp.post("/companies/<int:company_id>/backfill")
def backfill_company(company_id: int):
    conn = get_connection()
    data = request.get_json(silent=True) or {}
    key = current_app.config.get("GROQ_API_KEY")
    try:
        outcome = backfill_from_wayback(
            conn, company_id, timestamp=data.get("timestamp", ""), groq_api_key=key
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    except WaybackError as exc:
        return jsonify({"error": str(exc), "kind": "wayback_error"}), 502
    return jsonify({
        "snapshot_id": outcome.snapshot_id,
        "change_id": outcome.change_id,
        "has_changes": outcome.has_changes,
        "summary": outcome.summary,
    })


@bp.get("/companies/<int:company_id>/changes")
def company_changes(company_id: int):
    return jsonify(models.list_changes(get_connection(), company_id, limit=100))


@bp.get("/changes")
def all_changes():
    return jsonify(models.list_changes(get_connection(), limit=50))


@bp.get("/analytics")
def analytics():
    """Aggregated change analytics across the whole database."""
    return jsonify(models.change_analytics(get_connection()))
"""
HTML page routes.

Owner: Hamiz Ahmed Khan (Backend Infrastructure / Flask routing).
Templates rendered here are owned by Haider Sohail (frontend).
"""
from __future__ import annotations

from flask import Blueprint, render_template

from app.database import get_connection, models

bp = Blueprint("main", __name__)


@bp.route("/")
def dashboard():
    conn = get_connection()
    return render_template(
        "dashboard.html",
        stats=models.dashboard_stats(conn),
        companies=models.list_companies(conn),
        changes=models.list_changes(conn, limit=15),
    )


@bp.route("/company/<int:company_id>")
def company_detail(company_id: int):
    conn = get_connection()
    company = models.get_company(conn, company_id)
    if company is None:
        return render_template("not_found.html"), 404
    return render_template(
        "company.html",
        company=company,
        snapshots=models.list_snapshots(conn, company_id),
        changes=models.list_changes(conn, company_id, limit=50),
    )


@bp.route("/audit")
def audit_console():
    conn = get_connection()
    return render_template(
        "audit.html",
        companies=models.list_companies(conn),
        audits=models.recent_audits(conn),
    )

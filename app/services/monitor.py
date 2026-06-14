"""
Monitoring pipeline orchestration.

Owner: Hamiz Ahmed Khan (Backend Infrastructure) with the scraping/API calls
provided by Mohammad Hamza Ahmed's :mod:`app.scraper` package.

This service is the glue between the modules described in the proposal:

    scrape (live)  ->  store snapshot  ->  diff vs previous  ->  AI summary  ->  store change

It is deliberately framework-agnostic: it takes a plain sqlite3 connection so it
can be driven from a Flask request, a CLI command, or a test.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.database import models
from app.scraper import (
    ScraperUnavailable,
    WaybackError,
    analyze_changes,
    fetch_archived_text,
    scrape_page,
)


@dataclass
class AuditOutcome:
    company_id: int
    snapshot_id: int
    change_id: int | None
    has_changes: bool
    summary: str
    used_ai: bool


def run_audit(conn, company_id: int, trigger: str = "manual",
              groq_api_key: str | None = None) -> AuditOutcome:
    """Scrape a company's page, store it, and summarise any change.

    The whole run is wrapped in an audit_runs row so the dashboard can show a
    history of scans and surface failures cleanly.
    """
    company = models.get_company(conn, company_id)
    if company is None:
        raise ValueError(f"Unknown company id {company_id}")

    audit_id = models.start_audit(conn, company_id, trigger)

    try:
        result = scrape_page(company["url"])
    except ScraperUnavailable as exc:
        models.finish_audit(conn, audit_id, "failed", str(exc))
        raise

    # Capture the previous snapshot id BEFORE inserting the new one.
    previous = models.latest_snapshot(conn, company_id)
    new_snapshot_id = models.add_snapshot(
        conn, company_id, result.text, source="live", source_url=result.url
    )

    if previous is None:
        # First ever capture -> nothing to diff against.
        change_id = models.add_change(
            conn, company_id, new_snapshot_id,
            summary="Baseline snapshot captured. Future scans will be compared against this.",
            old_snapshot_id=None, severity="info", has_changes=False,
        )
        models.finish_audit(conn, audit_id, "success", "Baseline captured.")
        return AuditOutcome(company_id, new_snapshot_id, change_id, False,
                            "Baseline snapshot captured.", used_ai=False)

    analysis = analyze_changes(previous["content"], result.text, api_key=groq_api_key)
    change_id = models.add_change(
        conn, company_id, new_snapshot_id, summary=analysis.summary,
        old_snapshot_id=previous["id"], severity=analysis.severity,
        has_changes=analysis.has_changes,
    )
    models.finish_audit(conn, audit_id, "success", analysis.summary[:200])
    return AuditOutcome(company_id, new_snapshot_id, change_id,
                        analysis.has_changes, analysis.summary, analysis.used_ai)


def backfill_from_wayback(conn, company_id: int, timestamp: str = "",
                          groq_api_key: str | None = None) -> AuditOutcome:
    """Pull an archived capture from the Wayback Machine and store it as a snapshot.

    Useful for establishing historical context before live monitoring begins.
    """
    company = models.get_company(conn, company_id)
    if company is None:
        raise ValueError(f"Unknown company id {company_id}")

    audit_id = models.start_audit(conn, company_id, "manual")
    try:
        text, archive_url = fetch_archived_text(company["url"], timestamp)
    except WaybackError as exc:
        models.finish_audit(conn, audit_id, "failed", str(exc))
        raise

    previous = models.latest_snapshot(conn, company_id)
    snapshot_id = models.add_snapshot(
        conn, company_id, text, source="wayback", source_url=archive_url
    )

    if previous is None:
        change_id = models.add_change(
            conn, company_id, snapshot_id,
            summary=f"Imported archived snapshot from {archive_url}.",
            old_snapshot_id=None, severity="info", has_changes=False,
        )
        models.finish_audit(conn, audit_id, "success", "Archived baseline imported.")
        return AuditOutcome(company_id, snapshot_id, change_id, False,
                            "Archived baseline imported.", used_ai=False)

    analysis = analyze_changes(previous["content"], text, api_key=groq_api_key)
    change_id = models.add_change(
        conn, company_id, snapshot_id, summary=analysis.summary,
        old_snapshot_id=previous["id"], severity=analysis.severity,
        has_changes=analysis.has_changes,
    )
    models.finish_audit(conn, audit_id, "success", analysis.summary[:200])
    return AuditOutcome(company_id, snapshot_id, change_id,
                        analysis.has_changes, analysis.summary, analysis.used_ai)

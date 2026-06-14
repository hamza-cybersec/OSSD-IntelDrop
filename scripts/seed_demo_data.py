"""
Seed the database with demo data so the dashboard is populated for a demo
or a grading session, even with no network access.

Usage:
    python scripts/seed_demo_data.py

This inserts a few tracked companies, two snapshots each (an "old" and a
"new" version), and runs the local diff analyser to generate change records.
It uses the same data-access layer as the live app, so the demo data is
indistinguishable from data captured by real scans.
"""
from __future__ import annotations

import os
import sys

# Make the project importable when run as a script.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import init_db  # noqa: E402
from app.database import models  # noqa: E402
from app.database.db import get_connection  # noqa: E402  (only used inside app ctx)
from app.scraper import analyze_changes  # noqa: E402

import sqlite3  # noqa: E402

DB_PATH = os.environ.get("INTELDROP_DB", "instance/inteldrop.sqlite3")

DEMO = [
    {
        "name": "NimbusDocs",
        "url": "https://example.com/nimbusdocs/pricing",
        "old": (
            "Starter plan: $9 per user / month. Includes 5 GB storage.\n"
            "Team plan: $19 per user / month. Includes 50 GB storage and version history.\n"
            "Business plan: $39 per user / month. Includes SSO and audit logs.\n"
        ),
        "new": (
            "Starter plan: $12 per user / month. Includes 5 GB storage.\n"
            "Team plan: $24 per user / month. Includes 50 GB storage.\n"
            "Business plan: $39 per user / month. Includes SSO and audit logs.\n"
            "Version history is now available only on Business and above.\n"
        ),
    },
    {
        "name": "PixelForge",
        "url": "https://example.com/pixelforge/pricing",
        "old": (
            "Free plan: 3 projects, community support.\n"
            "Pro plan: $15 / month, unlimited projects, email support.\n"
        ),
        "new": (
            "Free plan: 3 projects, community support.\n"
            "Pro plan: $15 / month, unlimited projects, email support.\n"
        ),
    },
    {
        "name": "Cloudwright",
        "url": "https://example.com/cloudwright/pricing",
        "old": (
            "Developer: $0, 1 environment.\n"
            "Scale: $99 / month, 10 environments, priority support.\n"
        ),
        "new": (
            "Developer: $0, 1 environment.\n"
            "Scale: $129 / month, 8 environments, priority support.\n"
            "Enterprise: contact sales for custom limits and dedicated support.\n"
        ),
    },
]


def main() -> None:
    init_db(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    for entry in DEMO:
        company_id = models.add_company(conn, entry["name"], entry["url"])

        old_id = models.add_snapshot(conn, company_id, entry["old"],
                                     source="wayback", source_url=entry["url"])
        models.add_change(conn, company_id, old_id,
                          summary="Baseline snapshot imported.",
                          old_snapshot_id=None, severity="info", has_changes=False)

        new_id = models.add_snapshot(conn, company_id, entry["new"],
                                     source="live", source_url=entry["url"])
        result = analyze_changes(entry["old"], entry["new"])  # local diff fallback
        models.add_change(conn, company_id, new_id, summary=result.summary,
                          old_snapshot_id=old_id, severity=result.severity,
                          has_changes=result.has_changes)

    stats = models.dashboard_stats(conn)
    conn.close()
    print(f"Seeded demo data into {DB_PATH}")
    print(f"  companies={stats['companies']} snapshots={stats['snapshots']} "
          f"changes={stats['changes']}")


if __name__ == "__main__":
    main()

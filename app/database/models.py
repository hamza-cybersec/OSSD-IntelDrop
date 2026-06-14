"""
Data access layer for IntelDrop.

Owner: Hamiz Ahmed Khan (Database Architect & Backend Infrastructure Engineer)

Every SQL statement the application runs lives here. Routes and services call
these functions rather than writing SQL inline, which keeps the data model in
one place and makes the rest of the codebase easy to test.

Functions accept an explicit ``conn`` (a sqlite3.Connection) so they can be
reused from request handlers, background services, and unit tests alike.
"""
from __future__ import annotations

import hashlib
import sqlite3
from typing import Any


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


# --------------------------------------------------------------------------- #
# companies
# --------------------------------------------------------------------------- #
def add_company(conn: sqlite3.Connection, name: str, url: str,
                category: str = "SaaS") -> int:
    """Insert a company (or return the existing id if the URL is already tracked)."""
    existing = conn.execute(
        "SELECT id FROM companies WHERE url = ?", (url,)
    ).fetchone()
    if existing:
        return int(existing["id"])

    cur = conn.execute(
        "INSERT INTO companies (name, url, category) VALUES (?, ?, ?)",
        (name, url, category),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_companies(conn: sqlite3.Connection, active_only: bool = False) -> list[dict]:
    sql = "SELECT * FROM companies"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY name COLLATE NOCASE"
    return _rows_to_dicts(conn.execute(sql).fetchall())


def get_company(conn: sqlite3.Connection, company_id: int) -> dict | None:
    row = conn.execute(
        "SELECT * FROM companies WHERE id = ?", (company_id,)
    ).fetchone()
    return dict(row) if row else None


def set_company_active(conn: sqlite3.Connection, company_id: int, active: bool) -> None:
    conn.execute(
        "UPDATE companies SET is_active = ? WHERE id = ?",
        (1 if active else 0, company_id),
    )
    conn.commit()


# --------------------------------------------------------------------------- #
# snapshots
# --------------------------------------------------------------------------- #
def add_snapshot(conn: sqlite3.Connection, company_id: int, content: str,
                 source: str = "live", source_url: str = "") -> int:
    content = content or ""
    cur = conn.execute(
        """INSERT INTO snapshots
               (company_id, source, source_url, content, content_hash, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (company_id, source, source_url, content,
         _hash(content), len(content.split())),
    )
    conn.commit()
    return int(cur.lastrowid)


def latest_snapshot(conn: sqlite3.Connection, company_id: int,
                    before_id: int | None = None) -> dict | None:
    """Return the most recent snapshot for a company.

    When ``before_id`` is supplied, returns the most recent snapshot whose id
    is *less* than it -- i.e. the previous version, used for diffing.
    """
    if before_id is None:
        row = conn.execute(
            """SELECT * FROM snapshots WHERE company_id = ?
               ORDER BY id DESC LIMIT 1""",
            (company_id,),
        ).fetchone()
    else:
        row = conn.execute(
            """SELECT * FROM snapshots WHERE company_id = ? AND id < ?
               ORDER BY id DESC LIMIT 1""",
            (company_id, before_id),
        ).fetchone()
    return dict(row) if row else None


def list_snapshots(conn: sqlite3.Connection, company_id: int) -> list[dict]:
    return _rows_to_dicts(conn.execute(
        """SELECT id, source, source_url, content_hash, word_count, captured_at
           FROM snapshots WHERE company_id = ? ORDER BY id DESC""",
        (company_id,),
    ).fetchall())


# --------------------------------------------------------------------------- #
# changes
# --------------------------------------------------------------------------- #
def add_change(conn: sqlite3.Connection, company_id: int, new_snapshot_id: int,
               summary: str, old_snapshot_id: int | None = None,
               severity: str = "info", has_changes: bool = False) -> int:
    cur = conn.execute(
        """INSERT INTO changes
               (company_id, old_snapshot_id, new_snapshot_id,
                summary, severity, has_changes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (company_id, old_snapshot_id, new_snapshot_id,
         summary, severity, 1 if has_changes else 0),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_changes(conn: sqlite3.Connection, company_id: int | None = None,
                 limit: int = 50) -> list[dict]:
    """Recent changes, optionally filtered to one company, with the company name joined in."""
    sql = """SELECT c.*, co.name AS company_name, co.url AS company_url
             FROM changes c JOIN companies co ON co.id = c.company_id"""
    params: tuple = ()
    if company_id is not None:
        sql += " WHERE c.company_id = ?"
        params = (company_id,)
    sql += " ORDER BY c.id DESC LIMIT ?"
    params = params + (limit,)
    return _rows_to_dicts(conn.execute(sql, params).fetchall())


# --------------------------------------------------------------------------- #
# audit_runs
# --------------------------------------------------------------------------- #
def start_audit(conn: sqlite3.Connection, company_id: int | None,
                trigger: str = "manual") -> int:
    cur = conn.execute(
        "INSERT INTO audit_runs (company_id, trigger) VALUES (?, ?)",
        (company_id, trigger),
    )
    conn.commit()
    return int(cur.lastrowid)


def finish_audit(conn: sqlite3.Connection, audit_id: int, status: str,
                 message: str = "") -> None:
    conn.execute(
        """UPDATE audit_runs
               SET status = ?, message = ?,
                   finished_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
           WHERE id = ?""",
        (status, message, audit_id),
    )
    conn.commit()


def recent_audits(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return _rows_to_dicts(conn.execute(
        """SELECT a.*, co.name AS company_name
           FROM audit_runs a LEFT JOIN companies co ON co.id = a.company_id
           ORDER BY a.id DESC LIMIT ?""",
        (limit,),
    ).fetchall())


# --------------------------------------------------------------------------- #
# dashboard aggregates
# --------------------------------------------------------------------------- #
def dashboard_stats(conn: sqlite3.Connection) -> dict[str, int]:
    def scalar(sql: str) -> int:
        return int(conn.execute(sql).fetchone()[0])

    return {
        "companies": scalar("SELECT COUNT(*) FROM companies"),
        "active_companies": scalar("SELECT COUNT(*) FROM companies WHERE is_active = 1"),
        "snapshots": scalar("SELECT COUNT(*) FROM snapshots"),
        "changes": scalar("SELECT COUNT(*) FROM changes WHERE has_changes = 1"),
    }


# --------------------------------------------------------------------------- #
# analytics (reporting aggregates)
# --------------------------------------------------------------------------- #
def change_analytics(conn: sqlite3.Connection) -> dict:
    """Aggregate change data for reporting.

    Computed entirely with SQL aggregation (GROUP BY / COUNT / SUM) rather than
    in Python, so the relational database does the heavy lifting. Returns:
      * per_company        -> change counts and last-change time per company
      * severity_breakdown -> how many detected changes fall in each severity
    """
    per_company = _rows_to_dicts(conn.execute(
        """SELECT co.id   AS company_id,
                  co.name AS company_name,
                  COUNT(c.id) AS total_changes,
                  SUM(CASE WHEN c.has_changes = 1 THEN 1 ELSE 0 END) AS meaningful_changes,
                  MAX(c.created_at) AS last_change_at
           FROM companies co
           LEFT JOIN changes c ON c.company_id = co.id
           GROUP BY co.id, co.name
           ORDER BY meaningful_changes DESC, co.name COLLATE NOCASE""",
    ).fetchall())

    severity_breakdown = _rows_to_dicts(conn.execute(
        """SELECT severity, COUNT(*) AS count
           FROM changes
           WHERE has_changes = 1
           GROUP BY severity
           ORDER BY count DESC""",
    ).fetchall())

    return {"per_company": per_company, "severity_breakdown": severity_breakdown}
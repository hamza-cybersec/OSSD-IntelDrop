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